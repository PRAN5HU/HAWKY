import pandas as pd
import streamlit as st
from config.settings import RAW_DATA_DIR

@st.cache_data(ttl=86400)
def load_csv(filename: str) -> pd.DataFrame:
    """Load a single CSV file from the raw data directory.

    Args:
        filename: Name of the CSV file (e.g., "orders.csv").
    Returns:
        pandas DataFrame with the file contents.
    """
    file_path = RAW_DATA_DIR / filename
    if not file_path.exists():
        raise FileNotFoundError(f"Data file not found: {file_path}")
    return pd.read_csv(file_path, parse_dates=False)

@st.cache_data(ttl=86400)
def load_all() -> dict:
    """Load all CSV files in the raw data directory.

    Returns:
        A dict mapping the file stem (without extension) to its DataFrame.
    """
    data = {}
    for csv_file in RAW_DATA_DIR.glob("*.csv"):
        stem = csv_file.stem
        data[stem] = pd.read_csv(csv_file)
    return data
