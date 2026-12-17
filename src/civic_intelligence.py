"""Nine Civic Intelligence Engines for JanaSeva:
1. RootCause AI
2. Community Problem Reporting
3. Smart Department Coordination
4. Citizen Impact Prioritisation
5. Accountability Timeline
6. Public Service Disruption Alerts
7. Smart Resource Planner
8. AI Resolution Knowledge Hub
9. Repeat-Issue Prevention Tracker
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.preprocess import mask_pii, normalize_text


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ensure_nine_features_schema(conn: sqlite3.Connection) -> None:
    """Create tables and columns backing all 9 civic intelligence features in SQLite."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS community_supporters(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cid TEXT NOT NULL,
            supporter_mobile TEXT NOT NULL,
            note TEXT DEFAULT '',
            created TEXT NOT NULL,
            UNIQUE(cid, supporter_mobile)
        );
        CREATE INDEX IF NOT EXISTS idx_community_supporters_cid ON community_supporters(cid);

        CREATE TABLE IF NOT EXISTS department_tasks(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cid TEXT NOT NULL,
            dept TEXT NOT NULL,
            role_type TEXT DEFAULT 'Secondary',
            responsibility TEXT NOT NULL,
            status TEXT DEFAULT 'Assigned',
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_dept_tasks_cid ON department_tasks(cid);

        CREATE TABLE IF NOT EXISTS accountability_logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cid TEXT NOT NULL,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            detail TEXT NOT NULL,
            evidence_ref TEXT DEFAULT '',
            created TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_accountability_cid ON accountability_logs(cid);

        CREATE TABLE IF NOT EXISTS disruption_alerts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area TEXT NOT NULL,
            service_domain TEXT NOT NULL,
            severity TEXT NOT NULL,
            cluster_count INT NOT NULL,
            alert_title TEXT NOT NULL,
            alert_message TEXT NOT NULL,
            status TEXT DEFAULT 'Active',
            created TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS preventive_inspections(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area TEXT NOT NULL,
            dept TEXT NOT NULL,
            source_cid TEXT DEFAULT '',
            repeat_count INT DEFAULT 1,
            prevention_plan TEXT NOT NULL,
            status TEXT DEFAULT 'Recommended',
            created TEXT NOT NULL
        );
        """
    )

    cols = [r[1] for r in conn.execute("PRAGMA table_info(complaints)")]
    for col, col_type in (
        ("supporter_count", "INT DEFAULT 0"),
        ("impact_score", "INT DEFAULT 50"),
        ("impact_reason", "TEXT DEFAULT ''"),
        ("secondary_depts", "TEXT DEFAULT ''"),
        ("root_cause", "TEXT DEFAULT ''"),
    ):
        if col not in cols:
            conn.execute(f"ALTER TABLE complaints ADD COLUMN {col} {col_type}")
    conn.commit()


def record_accountability_event(
    conn: sqlite3.Connection,
    cid: str,
    event_type: str,
    actor: str,
    detail: str,
    evidence_ref: str = "",
    created: str | None = None,
) -> None:
    """Append a timestamped accountability record to accountability_logs."""
    conn.execute(
        """INSERT INTO accountability_logs(cid, event_type, actor, detail, evidence_ref, created)
           VALUES(?,?,?,?,?,?)""",
        (cid, event_type, actor or "System", detail, evidence_ref or "", created or _now_str()),
    )


def infer_root_cause(text: str, dept: str, sub: str = "") -> tuple[str, str]:
    """Identify likely systemic/common root cause from complaint text, department, and sub-category."""
    low = f"{text} {dept} {sub}".lower()
    if any(k in low for k in ("silt", "desilt", "gutter", "drain", "overflow", "waterlogging", "నాలా", "డ్రైనేజీ")):
        return (
            "Un-desilted storm/sewage drains or narrow outlet conduits causing overflow",
            "Inspect upstream silt traps, clear blockage along the drain stretch, and verify roadside disposal.",
        )
    if any(k in low for k in ("pipe", "pipeline", "leak", "burst", "valve", "contaminated", "dirty", "నీటి పైపు", "లీకేజీ")):
        return (
            "Aging/corroded distribution pipeline joints or pressure surges in supply mains",
            "Isolate affected valve sector, pressure-test the line, repair joint/leak, and test water clarity.",
        )
    if any(k in low for k in ("pothole", "road", "manhole", "culvert", "surface", "గుంత", "రోడ్డు")):
        return (
            "Sub-base moisture weakening, heavy vehicle load, or unsealed utility trenches",
            "Excavate damaged sub-base, compact aggregate/bitumen or secure manhole cover, and restore surface.",
        )
    if any(k in low for k in ("live wire", "transformer", "voltage", "powercut", "outage", "streetlight", "కరెంట్", "తీగ")):
        return (
            "Overloaded feeder/transformer phase or loose overhead conductor / faulty relay",
            "De-energize safely, tighten/replace loose conductor or phase fuse, and verify feeder load balance.",
        )
    if any(k in low for k in ("garbage", "chetha", "waste", "dump", "mosquito", "dengue", "చెత్త", "దోమలు")):
        return (
            "Irregular waste pickup cycle or open dumping near stagnant water points",
            "Clear accumulated waste pile, sanitize/fog surrounding ward blocks, and enforce collection schedule.",
        )
    return (
        f"Localized {dept} infrastructure wear or service demand surge",
        f"Conduct targeted field inspection for {dept} and log root cause findings before closing.",
    )


def detect_secondary_departments(text: str, primary_dept: str, all_depts: list[str]) -> list[tuple[str, str]]:
    """Identify supporting departments needed when a problem spans multiple civic responsibilities."""
    low = (text or "").lower()
    pairs: list[tuple[str, str]] = []

    rules = [
        (("drain", "gutter", "silt", "waterlogging", "flood"), "Roads & Infrastructure", "Inspect road drainage slope, culverts, and surface waterlogging"),
        (("drain", "gutter", "silt", "garbage", "overflow"), "Sanitation & Waste", "Lift removed drain silt/garbage and prevent roadside dumping"),
        (("pipe", "burst", "leak", "water"), "Roads & Infrastructure", "Restore road/pavement cut or trench after water line repair"),
        (("pipe", "contaminated", "dirty", "sewage"), "Public Health", "Check water contamination risk and prevent waterborne illness"),
        (("live wire", "wire", "spark", "pole", "tree", "fallen"), "Sanitation & Waste", "Clear fallen branches/debris obstructing road or drain after line safe-off"),
        (("manhole", "open manhole", "pothole", "accident"), "Police and Public Safety", "Provide temporary traffic/pedestrian safety barricade until hazard is fixed"),
    ]
    for kws, sec_dept, resp in rules:
        if sec_dept != primary_dept and sec_dept in all_depts and any(k in low for k in kws):
            if all(d != sec_dept for d, _ in pairs):
                pairs.append((sec_dept, resp))
    return pairs[:3]


def compute_citizen_impact(
    conn: sqlite3.Connection,
    area: str,
    dept: str,
    text: str,
    supporter_count: int = 0,
    base_score: int = 50,
) -> tuple[int, str]:
    """Compute explainable Citizen Impact Score (0-100) from affected population, essential services, and ward volume."""
    same_area_open = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE area=? AND status NOT IN ('Resolved','Closed')",
        (area,),
    ).fetchone()[0]
    low = (text or "").lower()

    score = int(min(99, max(20, round(base_score * 0.55 + min(25, supporter_count * 6) + min(15, int(same_area_open) * 2)))))
    factors: list[str] = []

    essential_hits = [
        w for w in ("hospital", "clinic", "school", "drinking water", "no water", "electricity", "power", "live wire", "drain", "sewage", "dengue", "ambulance")
        if w in low
    ]
    if essential_hits:
        score = min(99, score + min(15, len(essential_hits) * 5))
        factors.append(f"affects essential service/public facility ({', '.join(essential_hits[:3])})")
    if supporter_count > 0:
        factors.append(f"{supporter_count} community supporter report(s)")
    if int(same_area_open) >= 2:
        factors.append(f"{int(same_area_open)} active issues in {area}")
    if not factors:
        factors.append(f"localized ward impact in {area} ({dept})")

    return score, f"Impact {score}/100: " + "; ".join(factors) + "."


def analyze_root_causes_and_clusters(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """1. RootCause AI: Group related complaints with TF-IDF cosine similarity and identify common root causes."""
    rows = conn.execute(
        """SELECT id, area, dept, sub, title, description, priority, score, status, COALESCE(supporter_count, 0) AS sup_cnt
           FROM complaints ORDER BY created DESC LIMIT 120"""
    ).fetchall()
    if not rows:
        return []

    texts = [normalize_text(f"{r['title'] or ''} {r['description'] or ''} {r['sub'] or ''}") for r in rows]
    vec = TfidfVectorizer(ngram_range=(1, 2), max_features=1500)
    try:
        mat = vec.fit_transform(texts)
        sim_mat = cosine_similarity(mat)
    except Exception:
        sim_mat = None

    visited = set()
    clusters: list[dict[str, Any]] = []
    for i, r in enumerate(rows):
        if r["id"] in visited:
            continue
        members = [r]
        visited.add(r["id"])
        if sim_mat is not None:
            for j in range(i + 1, len(rows)):
                if rows[j]["id"] not in visited and rows[j]["area"] == r["area"] and sim_mat[i, j] >= 0.28:
                    members.append(rows[j])
                    visited.add(rows[j]["id"])

        cause, action = infer_root_cause(" ".join((m["description"] or "") for m in members), r["dept"], r["sub"] or "")
        total_sup = sum(int(m["sup_cnt"] or 0) for m in members)
        avg_risk = round(sum(int(m["score"] or 50) for m in members) / len(members), 1)
        clusters.append({
            "lead_cid": r["id"],
            "area": r["area"],
            "dept": r["dept"],
            "sub": r["sub"] or "General",
            "ticket_count": len(members),
            "supporter_count": total_sup,
            "avg_risk": avg_risk,
            "root_cause": cause,
            "recommended_action": action,
            "ticket_ids": [m["id"] for m in members[:6]],
        })

    clusters.sort(key=lambda x: (-x["ticket_count"], -x["avg_risk"]))
    return clusters[:12]


def compute_disruption_alerts(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """6. Public Service Disruption Alerts: Detect clusters indicating water, electricity, road, or sanitation disruptions."""
    rows = conn.execute(
        """SELECT area, dept, COUNT(*) AS total_cnt,
                  SUM(CASE WHEN status NOT IN ('Resolved','Closed') THEN 1 ELSE 0 END) AS open_cnt,
                  ROUND(AVG(score), 1) AS avg_score
           FROM complaints
           GROUP BY area, dept
           HAVING COUNT(*) >= 2
           ORDER BY open_cnt DESC, total_cnt DESC, avg_score DESC"""
    ).fetchall()

    now_s = _now_str()
    conn.execute("DELETE FROM disruption_alerts")
    alerts: list[dict[str, Any]] = []
    for r in rows:
        cnt = int(r["total_cnt"] or 0)
        open_cnt = int(r["open_cnt"] or 0)
        avg_s = float(r["avg_score"] or 50.0)
        dept = r["dept"] or "Municipal Administration"
        area = r["area"] or "All Wards"

        if "Water" in dept:
            domain = "Water Supply Disruption"
        elif "Electric" in dept:
            domain = "Power / Streetlight Disruption"
        elif "Road" in dept:
            domain = "Road / Mobility Disruption"
        elif "Sanitation" in dept or "Health" in dept:
            domain = "Sanitation / Public Health Disruption"
        else:
            domain = f"{dept} Service Disruption"

        severity = "CRITICAL" if (open_cnt >= 2 and avg_s >= 75) or cnt >= 4 else ("HIGH" if open_cnt >= 1 or avg_s >= 65 else "MEDIUM")
        title = f"{domain} Cluster in {area}"
        msg = f"{cnt} complaints ({open_cnt} active/open, avg urgency {avg_s}/100) recorded in {area} under {dept}."

        conn.execute(
            """INSERT INTO disruption_alerts(area, service_domain, severity, cluster_count, alert_title, alert_message, status, created)
               VALUES(?,?,?,?,?,?,'Active',?)""",
            (area, domain, severity, cnt, title, msg, now_s),
        )
        alerts.append({
            "area": area,
            "dept": dept,
            "service_domain": domain,
            "severity": severity,
            "cluster_count": cnt,
            "open_count": open_cnt,
            "avg_score": avg_s,
            "alert_title": title,
            "alert_message": msg,
        })
    conn.commit()
    return alerts[:10]


def build_resource_plan(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """7. Smart Resource Planner: Recommend maintenance teams and resources based on priority, department, and pending workload."""
    rows = conn.execute(
        """SELECT dept,
                  SUM(CASE WHEN status NOT IN ('Resolved','Closed') THEN 1 ELSE 0 END) AS pending_cnt,
                  SUM(CASE WHEN status NOT IN ('Resolved','Closed') AND priority='CRITICAL' THEN 1 ELSE 0 END) AS crit_cnt,
                  SUM(CASE WHEN status NOT IN ('Resolved','Closed') AND priority='HIGH' THEN 1 ELSE 0 END) AS high_cnt
           FROM complaints
           GROUP BY dept
           ORDER BY crit_cnt DESC, high_cnt DESC, pending_cnt DESC"""
    ).fetchall()

    team_map = {
        "Water Supply": ("Pipeline & Valve Emergency Crew", "Water tanker, leak-clamp kit, pressure gauge, dewatering pump"),
        "Electricity": ("HT/LT Line & Transformer Rapid Unit", "Insulated tools, line tester, ladder van, replacement fuses/cables"),
        "Sanitation & Waste": ("Drain Desilting & Garbage Lift Squad", "Silt grabber/dumper, wheelbarrows, disinfectants, fogging sprayer"),
        "Roads & Infrastructure": ("Road & Manhole Repair Engineering Team", "Cold-mix/bitumen patch kit, manhole cover, safety barricades"),
        "Public Health": ("Field Sanitation & Rapid Response Team", "Larvicide/fogging unit, medical screening kit, awareness leaflets"),
    }

    plan: list[dict[str, Any]] = []
    for r in rows:
        dept = r["dept"] or "Municipal Administration"
        pending = int(r["pending_cnt"] or 0)
        crit = int(r["crit_cnt"] or 0)
        high = int(r["high_cnt"] or 0)
        crew, gear = team_map.get(dept, ("Ward Nodal Field Team", "Inspection checklist, safety gear, communication kit"))
        teams_needed = max(1, min(6, 1 + (crit * 2 + high + pending) // 3))
        load_level = "Peak Surge" if crit >= 2 or pending >= 5 else ("Elevated" if pending >= 2 else "Normal")
        plan.append({
            "dept": dept,
            "pending_count": pending,
            "critical_count": crit,
            "high_count": high,
            "recommended_teams": teams_needed,
            "workload_level": load_level,
            "crew_name": crew,
            "equipment": gear,
        })
    return plan


def suggest_resolution_knowledge(conn: sqlite3.Connection, query_text: str, dept: str = "", limit: int = 4) -> list[dict[str, Any]]:
    """8. AI Resolution Knowledge Hub: Suggest solutions from similar previously resolved complaints."""
    resolved_rows = conn.execute(
        """SELECT id, area, dept, sub, description, resolution, officer
           FROM complaints
           WHERE status IN ('Resolved', 'Closed') AND TRIM(COALESCE(resolution, '')) != ''
           ORDER BY created DESC LIMIT 100"""
    ).fetchall()
    if not resolved_rows:
        return []

    q_norm = normalize_text(f"{query_text} {dept}")
    docs = [normalize_text(f"{r['dept']} {r['sub'] or ''} {r['description'] or ''} {r['resolution'] or ''}") for r in resolved_rows]

    scores = []
    try:
        vec = TfidfVectorizer(ngram_range=(1, 2))
        mat = vec.fit_transform(docs + [q_norm])
        sims = cosine_similarity(mat[-1], mat[:-1]).ravel()
        for idx, r in enumerate(resolved_rows):
            s = float(sims[idx]) + (0.15 if dept and r["dept"] == dept else 0.0)
            scores.append((s, r))
    except Exception:
        for r in resolved_rows:
            s = 0.2 if dept and r["dept"] == dept else 0.05
            scores.append((s, r))

    scores.sort(key=lambda x: x[0], reverse=True)
    suggestions = []
    for sim_val, r in scores[:limit]:
        suggestions.append({
            "source_cid": r["id"],
            "dept": r["dept"],
            "sub": r["sub"] or "Civic Issue",
            "area": r["area"],
            "similarity_pct": min(99, max(15, int(round(sim_val * 100)))),
            "resolution": r["resolution"],
            "officer": r["officer"] or "Duty Nodal Officer",
        })
    return suggestions


def detect_repeat_issues(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """9. Repeat-Issue Prevention Tracker: Detect recurring problems in the same area/department after resolution."""
    resolved_items = conn.execute(
        """SELECT id, area, dept, sub, description, created
           FROM complaints
           WHERE status IN ('Resolved', 'Closed')
           ORDER BY created DESC LIMIT 80"""
    ).fetchall()
    all_items = conn.execute(
        """SELECT id, area, dept, sub, description, status, created
           FROM complaints
           ORDER BY created DESC LIMIT 150"""
    ).fetchall()

    now_s = _now_str()
    conn.execute("DELETE FROM preventive_inspections")
    findings: list[dict[str, Any]] = []
    seen_pairs = set()

    for res_row in resolved_items:
        key = (res_row["area"], res_row["dept"])
        if key in seen_pairs:
            continue
        matching = [
            x for x in all_items
            if x["area"] == res_row["area"] and x["dept"] == res_row["dept"] and x["id"] != res_row["id"]
        ]
        if len(matching) >= 2:
            seen_pairs.add(key)
            _, prev_action = infer_root_cause(res_row["description"] or "", res_row["dept"], res_row["sub"] or "")
            plan = f"Recurring activity ({len(matching) + 1} tickets in {res_row['area']}) around resolved ticket {res_row['id']}. Preventive action: {prev_action}"
            conn.execute(
                """INSERT INTO preventive_inspections(area, dept, source_cid, repeat_count, prevention_plan, status, created)
                   VALUES(?,?,?,?,?,'Recommended',?)""",
                (res_row["area"], res_row["dept"], res_row["id"], len(matching) + 1, plan, now_s),
            )
            findings.append({
                "area": res_row["area"],
                "dept": res_row["dept"],
                "source_cid": res_row["id"],
                "repeat_count": len(matching) + 1,
                "prevention_plan": plan,
                "status": "Recommended",
            })
    conn.commit()
    return findings[:10]
