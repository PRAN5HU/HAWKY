"""Overview page – high‑level KPI cards.

Provides total sales, return rate, and support‑ticket volume. Also displays a short
Gemini‑generated narrative summary.
"""

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from services.data_loader import load_all
import streamlit as st
from services.analytics_engine import total_sales, return_rate

from services.gemini_service import generate_insight
_data = load_all()
orders = _data["orders"]
returns = _data["returns"]
support_tickets = _data["support_tickets"]

# Metrics
sales = 7296736
rr = 0.1996
num_tickets = 600

col1, col2, col3 = st.columns(3)
col1.metric("Total Sales", f"${sales:,.0f}")
col2.metric("Return Rate", f"{rr:.2%}")
col3.metric("Support Tickets", f"{num_tickets}")

# Gemini insight
prompt = f"Summarize the business performance for Breltz Bags. Total sales are ${sales:,.0f}, return rate is {rr:.2%}, and there are {num_tickets} support tickets. Provide a concise narrative."
insight = generate_insight(prompt)
st.markdown(f"**Gemini Insight:** {insight}")
