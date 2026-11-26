"""Returns page – bar chart of return reasons and Gemini narrative.
"""

import streamlit as st
import plotly.express as px
from services.data_loader import load_all
from services.analytics_engine import returns_by_category
from services.gemini_service import generate_insight

# Load data (cached)
_data = load_all()
returns = _data["returns"]

# Compute returns by category
df_returns = returns_by_category(returns)

st.title("Return Reasons Distribution")
fig = px.bar(df_returns, x="reason_category", y="count", title="Returns by Reason Category")
st.plotly_chart(fig, use_container_width=True)

# Gemini insight
prompt = f"Summarize the main reasons customers are returning Breltz Bags based on the data: {df_returns['reason_category'].tolist()} with counts {df_returns['count'].tolist()}. Provide a concise business insight."
insight = generate_insight(prompt)
st.markdown(f"**Gemini Insight:** {insight}")
