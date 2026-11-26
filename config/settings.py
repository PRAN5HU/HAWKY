import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the project (where this file resides)
BASE_DIR = Path(__file__).resolve().parent.parent

# Directories
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
DB_DIR = DATA_DIR / "database"

# Ensure directories exist
for d in [RAW_DATA_DIR, PROCESSED_DATA_DIR, DB_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Load environment variables from .env if present
ENV_PATH = BASE_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)

def _streamlit_secret(name: str):
    """Read a Community Cloud secret without requiring secrets.toml locally."""
    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        return None

# Random seed for deterministic synthetic data
RANDOM_SEED = int(os.getenv("DATA_RANDOM_SEED", "42"))

# Gemini configuration (may be missing)
# Google Gen AI recognizes either key name. Streamlit Cloud secrets are used
# when local environment variables are not present.
GEMINI_API_KEY = (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
                  or _streamlit_secret("GOOGLE_API_KEY") or _streamlit_secret("GEMINI_API_KEY"))
GEMINI_MODEL = (os.getenv("GEMINI_MODEL") or _streamlit_secret("GEMINI_MODEL")
                or "gemini-3.5-flash-lite")

# UI theme (Streamlit theming can reference these)
THEME = {
    "primaryColor": "#0A74DA",
    "backgroundColor": "#F5F8FA",
    "secondaryBackgroundColor": "#FFFFFF",
    "textColor": "#262730",
    "font": "sans serif",
}
