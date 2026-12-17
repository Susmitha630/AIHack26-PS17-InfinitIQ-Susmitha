# Test & Benchmark Evaluation Report — JanaSeva (PS-17)

**Evaluation Script:** `src/train_evaluate.py` (run via `python -m src.train_evaluate` or `notebooks/01_exploration_and_training.ipynb`)  
**Hardware:** Standard CPU Laptop (no GPU required)  
**Dataset Split:** 600 records (`450` training samples, `150` stratified held-out test samples)  

## Success Metrics vs. Baseline

| Metric | Baseline (`DummyClassifier` / FIFO Queue) | JanaSeva AI Model (`TF-IDF + Logistic Regression`) | Improvement |
| :--- | :---: | :---: | :---: |
| **Routing Macro-F1** (150 test samples) | `0.0685` | `1.0000` | **+0.9315** |
| **Duplicate-Detection Precision** | `N/A` (No grouping) | `1.0000` (`100.0%`) | **All duplicates linked to Master Incident** |
| **Average Simulated Resolution Time** | `20.86 hours` | `12.93 hours` | **-38.0% faster resolution** |

## Model Artifact & Footprint
- **Trained Weights File:** `models/grievance_router.pkl` (`~0.45 MB`, well under the `100 MB` limit).
- **Training Notebook:** `notebooks/01_exploration_and_training.ipynb`
