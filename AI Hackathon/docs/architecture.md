# JanaSeva System Architecture & Data Flow (PS-17)

## End-to-End Pipeline Diagram
```text
[Citizen Input: EN / TE / Tanglish / Voice / Photo]
                      │
                      ▼
     [PII Masking & Text Normalization]
                      │
                      ▼
[TF-IDF + Logistic Regression Router & Risk Engine]
  ├──► Department & Sub-Category + Key Phrases
  ├──► Urgency Score (0–100) & SLA Deadline
  └──► Cosine Similarity -> Master Incident Grouping
                      │
                      ▼
    [SQLite DB + Flask Portal & Dashboards]
  ├──► Bilingual Ack & PDF Receipt (/submit, /receipt)
  ├──► Step-by-Step Tracking & Reopen (/track)
  └──► FloodGuard Map, Analytics & Admin (/map, /analytics, /admin)
```

## Stage-by-Stage Breakdown
1. **Multilingual & Multimodal Input (`/submit`, `/api/chat`):** Citizens submit grievances in English, Telugu, or code-mixed Telugu-English via text or browser speech-to-text, optionally attaching photo/video evidence.
2. **Privacy Guardrails & Text Normalization (`src/preprocess.py`):** `mask_pii()` redacts phone numbers, emails, and IDs before public display or logging, while `normalize_text()` expands Telugu and Tanglish civic terms.
3. **AI Routing, Explainability & Risk Scoring (`src/engine.py`, `src/ai_module.py`):**
   - **TF-IDF + Logistic Regression** predicts the responsible department and sub-category and extracts top contributing key phrases.
   - **Risk & Urgency Engine** computes a 0–100 score (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`) and sets SLA deadlines (`6h` for Critical, `12h` for High, `24h` for Medium, `48h` for Low).
   - **Duplicate & Master Incident Engine** uses cosine similarity within the same ward to link related reports to a Master Incident while keeping every individual Complaint ID active.
4. **Storage & Actionable Portals (`app.py`, SQLite):** Persists complaints, audit history, and notifications in SQLite, powering bilingual acknowledgements, PDF receipts (`/receipt/<id>`), 5-stage live tracking & reopen (`/track`), FloodGuard AI hotspot mapping (`/map`), analytics (`/analytics`), weekly CSV/PDF reports (`/reports`), and admin command controls (`/admin`).
