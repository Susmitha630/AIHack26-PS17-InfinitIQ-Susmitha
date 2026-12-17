"""Free open-source weather (Open-Meteo) and geocoding (Nominatim) sync & SQLite storage."""
from __future__ import annotations

import json
import sqlite3
import time
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "JanaSeva-PS17-InfinitIQ/1.0 (civic-grievance-hackathon)"


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ensure_extended_schema(conn: sqlite3.Connection) -> None:
    """Create supplementary tables and indexes to store telemetry, geo lookups, sync logs, and SLA rules."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS weather_telemetry(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ward TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            rainfall_mm REAL DEFAULT 0.0,
            temperature_c REAL,
            humidity_pct REAL,
            wind_kmh REAL,
            source TEXT DEFAULT 'open-meteo-free',
            fetched_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS geo_cache(
            query_key TEXT PRIMARY KEY,
            display_name TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            source TEXT DEFAULT 'nominatim-osm',
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS api_sync_log(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            status TEXT NOT NULL,
            records_synced INTEGER DEFAULT 0,
            detail TEXT DEFAULT '',
            synced_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sla_policies(
            priority TEXT PRIMARY KEY,
            response_hours INT NOT NULL,
            resolution_hours INT NOT NULL,
            escalation_role TEXT NOT NULL,
            description TEXT DEFAULT ''
        );

        CREATE INDEX IF NOT EXISTS idx_complaints_dept_status ON complaints(dept, status);
        CREATE INDEX IF NOT EXISTS idx_complaints_priority_sla ON complaints(priority, sla_due);
        CREATE INDEX IF NOT EXISTS idx_complaints_area ON complaints(area);
        CREATE INDEX IF NOT EXISTS idx_history_cid ON history(cid);
        CREATE INDEX IF NOT EXISTS idx_weather_ward ON weather_telemetry(ward, fetched_at);
        """
    )

    default_policies = [
        ("CRITICAL", 1, 6, "District Nodal Officer & Emergency Cell", "Life, safety, live wire, fire, or severe outbreak hazard"),
        ("HIGH", 3, 12, "Departmental Executive Engineer / Ward Officer", "Major utility outage, sewage overflow, or high-impact road hazard"),
        ("MEDIUM", 8, 24, "Assistant Ward Engineer", "Standard civic service disruption requiring scheduled action"),
        ("LOW", 16, 48, "Junior Municipal Inspector", "Routine maintenance, minor civic requests, or informational items"),
    ]
    for pri, resp_h, res_h, role, desc in default_policies:
        conn.execute(
            """
            INSERT OR IGNORE INTO sla_policies(priority, response_hours, resolution_hours, escalation_role, description)
            VALUES(?,?,?,?,?)
            """,
            (pri, resp_h, res_h, role, desc),
        )
    conn.commit()


def fetch_open_meteo_ward_weather(ward: str, lat: float, lon: float, timeout: float = 4.0) -> dict[str, Any]:
    """Fetch free current & forecast rainfall/temperature from Open-Meteo (no API key required)."""
    params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m",
            "hourly": "precipitation",
            "forecast_days": 1,
            "timezone": "auto",
        }
    )
    url = f"{OPEN_METEO_URL}?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    cur = payload.get("current") or {}
    hourly_precip = (payload.get("hourly") or {}).get("precipitation") or []
    next_24h_rain = round(sum(float(x or 0.0) for x in hourly_precip[:24]), 2) if hourly_precip else float(cur.get("precipitation") or 0.0)
    cur_rain = float(cur.get("precipitation") if cur.get("precipitation") is not None else (cur.get("rain") or 0.0))
    rainfall_mm = max(cur_rain, next_24h_rain)

    return {
        "ward": ward,
        "lat": float(lat),
        "lon": float(lon),
        "rainfall_mm": round(rainfall_mm, 2),
        "temperature_c": cur.get("temperature_2m"),
        "humidity_pct": cur.get("relative_humidity_2m"),
        "wind_kmh": cur.get("wind_speed_10m"),
        "source": "open-meteo.com (CC BY 4.0, free no-key)",
        "fetched_at": _now_str(),
    }


def sync_wards_weather(conn: sqlite3.Connection, wards: list[tuple[str, float, float]], fallback_rain_mm: float = 35.0) -> dict[str, Any]:
    """Sync weather for all wards into weather_telemetry; falls back cleanly to baseline rain if offline."""
    ensure_extended_schema(conn)
    synced = 0
    errors: list[str] = []
    results: list[dict[str, Any]] = []

    for ward, lat, lon in wards:
        try:
            obs = fetch_open_meteo_ward_weather(ward, lat, lon, timeout=3.5)
            synced += 1
        except Exception as exc:
            errors.append(f"{ward}: {exc}")
            obs = {
                "ward": ward,
                "lat": float(lat),
                "lon": float(lon),
                "rainfall_mm": float(fallback_rain_mm),
                "temperature_c": 29.5,
                "humidity_pct": 68.0,
                "wind_kmh": 12.0,
                "source": "offline-baseline-fallback",
                "fetched_at": _now_str(),
            }
        results.append(obs)
        conn.execute(
            """
            INSERT INTO weather_telemetry(ward, lat, lon, rainfall_mm, temperature_c, humidity_pct, wind_kmh, source, fetched_at)
            VALUES(?,?,?,?,?,?,?,?,?)
            """,
            (
                obs["ward"],
                obs["lat"],
                obs["lon"],
                obs["rainfall_mm"],
                obs["temperature_c"],
                obs["humidity_pct"],
                obs["wind_kmh"],
                obs["source"],
                obs["fetched_at"],
            ),
        )

    status = "ok_live" if synced == len(wards) else ("partial_fallback" if synced > 0 else "offline_fallback")
    detail = f"Live Open-Meteo synced {synced}/{len(wards)} wards." + (f" Notes: {'; '.join(errors[:2])}" if errors else "")
    conn.execute(
        "INSERT INTO api_sync_log(provider, endpoint, status, records_synced, detail, synced_at) VALUES(?,?,?,?,?,?)",
        ("Open-Meteo", OPEN_METEO_URL, status, len(results), detail[:300], _now_str()),
    )
    conn.commit()
    return {
        "status": status,
        "live_count": synced,
        "total_wards": len(wards),
        "detail": detail,
        "observations": results,
    }


def geocode_place_cached(conn: sqlite3.Connection, place_query: str, default_lat: float = 15.8281, default_lon: float = 78.0373) -> dict[str, Any]:
    """Look up coordinates via cached SQLite geo_cache or free Nominatim OpenStreetMap API."""
    ensure_extended_schema(conn)
    clean_q = " ".join((place_query or "").strip().split())
    if not clean_q:
        clean_q = "Kurnool, Andhra Pradesh, India"
    key = clean_q.lower()

    row = conn.execute(
        "SELECT query_key, display_name, lat, lon, source, updated_at FROM geo_cache WHERE query_key=?",
        (key,),
    ).fetchone()
    if row:
        return {
            "query": clean_q,
            "display_name": row[1],
            "lat": row[2],
            "lon": row[3],
            "source": row[4],
            "cached": True,
            "updated_at": row[5],
        }

    time.sleep(1.05)
    params = urllib.parse.urlencode({"q": clean_q, "format": "json", "limit": 1})
    url = f"{NOMINATIM_SEARCH_URL}?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})

    try:
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data and isinstance(data, list):
            top = data[0]
            lat = float(top["lat"])
            lon = float(top["lon"])
            disp = str(top.get("display_name") or clean_q)
            src = "nominatim.openstreetmap.org (ODbL)"
        else:
            lat, lon, disp, src = default_lat, default_lon, f"{clean_q} (Default Ward Reference)", "local-ward-reference"
    except Exception:
        lat, lon, disp, src = default_lat, default_lon, f"{clean_q} (Offline Ward Reference)", "local-ward-reference"

    ts = _now_str()
    conn.execute(
        "INSERT OR REPLACE INTO geo_cache(query_key, display_name, lat, lon, source, updated_at) VALUES(?,?,?,?,?,?)",
        (key, disp, lat, lon, src, ts),
    )
    conn.execute(
        "INSERT INTO api_sync_log(provider, endpoint, status, records_synced, detail, synced_at) VALUES(?,?,?,?,?,?)",
        ("Nominatim OSM", NOMINATIM_SEARCH_URL, "cached", 1, f"Geocoded '{clean_q}' -> ({lat}, {lon})", ts),
    )
    conn.commit()
    return {
        "query": clean_q,
        "display_name": disp,
        "lat": lat,
        "lon": lon,
        "source": src,
        "cached": False,
        "updated_at": ts,
    }
