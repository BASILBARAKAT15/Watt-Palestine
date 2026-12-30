from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "Watt_Palestine.xlsx"
DATA = ROOT / "data"
RATES = DATA / "tariffs/verified_tariffs.json"
WEB = ROOT / "frontend"
MODELS = ROOT / "ml/models"
DEMO = DATA / "training/synthetic_demo_data.xlsx"
