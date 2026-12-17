"""Run dataset generation, model training, and baseline evaluation from CLI."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.generate_data import generate_dataset
from src.train_evaluate import run_training_and_eval

if __name__ == "__main__":
    generate_dataset(n_samples=600, out_path=str(ROOT / "data" / "grievances_dataset.csv"))
    run_training_and_eval()
