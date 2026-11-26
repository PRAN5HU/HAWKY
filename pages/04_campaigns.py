"""Campaigns page – ROI table and Gemini narrative.
"""

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import streamlit as st
from services.data_loader import load_all
from services.analytics_engine import campaign_roi
from services.gemini_service import generate_insight

# Load data (cached)
data = load_all()
orders = data["orders"]
campaigns = data["campaigns"]

# Compute ROI per campaign
roi_df = campaign_roi(campaigns, orders)

st.title("Campaign Performance")
st.dataframe(roi_df)

# Gemini insight
prompt = (
    f"Provide a brief business insight on campaign performance. "
    f"The ROI values are {roi_df['roi'].round(2).tolist()}. "
    "Highlight any particularly high or low ROI campaigns."
)
insight = generate_insight(prompt)
st.markdown(f"**Gemini Insight:** {insight}")
