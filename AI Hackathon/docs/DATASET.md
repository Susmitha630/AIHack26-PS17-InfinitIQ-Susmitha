# Dataset Documentation — JanaSeva (PS-17)

## 1. Included CFPB Consumer Complaints Dataset (`data/CFPB_Consumer_Complaints_2024.csv`)
- **Dataset Name:** CFPB Consumer Complaints 2024 (`CFPB_Consumer_Complaints_2024.csv`)
- **Sample File Included:** `data/cfpb_sample_2024.csv` (first 50 records for quick inspection and testing)
- **Source Link:** https://www.consumerfinance.gov/data-research/consumer-complaints/
- **License:** Public Domain (Consumer Financial Protection Bureau / U.S. Government Open Data)

## 2. Primary Simulated Benchmark Dataset (`data/grievances_dataset.csv`)
- **Dataset Name:** JanaSeva Telugu–English Civic Grievance Corpus (Simulated Benchmark)
- **Records & Split:** 600 simulated civic grievances across 6 Kurnool municipal wards and 5 core civic departments (`450` train / `150` stratified test split).
- **Languages Covered:** English, Telugu (`తెలుగు` Unicode script), and code-mixed Telugu-English (`Tanglish`).
- **License:** MIT License (created for AI Internal Hackathon 2026 by Team InfinitIQ).
- **Generator Script:** `src/generate_data.py` (`python src/generate_data.py` regenerates `data/grievances_dataset.csv` deterministically with `SEED = 42`).

## 3. Public Reference Civic Datasets & KaggleHub Loader
- **NYC 311 Service Requests:** https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9 (NYC Open Data Terms of Use)
- **KaggleHub Loader Script (`src/kaggle_loader.py`):** Loads external datasets via `kagglehub` when `KAGGLE_DATASET_HANDLE` is set in `.env`, with automatic fallback to local CSVs on CPU.
