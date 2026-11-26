"""Sales Trends page – monthly sales line chart and Gemini narrative.
"""

import streamlit as st
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import plotly.express as px
from services.data_loader import load_all
from services.analytics_engine import monthly_sales
from services.gemini_service import generate_insight

# Load data (cached)
data = load_all()
orders = data["orders"]

# Compute monthly sales
df_monthly = monthly_sales(orders)
# Ensure month is string for plotting
df_monthly = df_monthly.copy()
df_monthly["month"] = df_monthly["month"].astype(str)

st.title("Monthly Sales Trends")
fig = px.line(df_monthly, x="month", y="sales", markers=True, title="Sales by Month")
st.plotly_chart(fig, use_container_width=True)

# Gemini insight
prompt = f"Provide a brief business insight based on the monthly sales trend: {df_monthly['sales'].tolist()}"
insight = generate_insight(prompt)
st.markdown(f"**Gemini Insight:** {insight}")
