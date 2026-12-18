"""Application-wide settings."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
HISTORY_FILE = OUTPUT_DIR / "history.json"
MAX_HISTORY, MAX_CHARS = 30, 5000
DEFAULT_RATE, DEFAULT_VOLUME = 175, 0.9
LANGUAGES = {"English (US)": "en-US", "English (UK)": "en-GB",
             "Urdu": "ur-PK", "Punjabi": "pa-IN", "Hindi": "hi-IN"}
# (light mode, dark mode)
BG = ("#eef3fb", "#0a1128")
CARD = ("#ffffff", "#121c3d")
TEXT = ("#0a1128", "#e6edf7")
BLUE, GREEN, RED = "#2563eb", "#059669", "#dc2626"
