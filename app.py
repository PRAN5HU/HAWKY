"""Hawky Intelligence: synthetic returns and profitability control centre."""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import plotly.express as px
import streamlit as st
from services.data_loader import load_all
from services.analytics_engine import (calculate_customer_return_rate, calculate_rto_rate,
    calculate_overall_return_rate, calculate_return_cost, campaign_profitability,
    calculate_contribution_margin, detect_return_patterns, customer_return_rate_by_dimension)
from services.database_service import init_db, list_cases, save_case, update_case
from services.gemini_service import generate_business_verdict, answer_question, generate_pattern_brief, fallback_verdict, gemini_status

st.set_page_config(page_title="Hawky Intelligence | Breltz", page_icon="📊", layout="wide")
st.markdown("""<style>
.stApp{background:#f5f7fb;color:#14213d}.block-container{padding-top:1.2rem;max-width:1500px}
[data-testid=stMetric]{background:white;border:1px solid #e5eaf2;padding:16px;border-radius:14px}
.hero{padding:22px 26px;background:linear-gradient(120deg,#10294d,#164e83);color:white;border-radius:16px;margin-bottom:18px}
.hero h1{color:white;margin:0}.hero p{color:#dce9f7;margin:4px 0 0}
</style>""", unsafe_allow_html=True)
init_db()
data = load_all()
orders, returns = data["orders"], data["returns"]
orders["order_date"] = pd.to_datetime(orders.order_date, errors="coerce")
if "return_date" in returns: returns["return_date"] = pd.to_datetime(returns.return_date, errors="coerce")

with st.sidebar:
    st.markdown("## HAWKY\n**INTELLIGENCE**")
    st.caption("BRELTZ RETURNS & PROFITABILITY")
    section = st.radio("Workspace", ["Executive Overview", "Return Intelligence", "Campaign Profitability", "Product & Creative Insights", "Return Prevention Centre", "Order 360", "AI Business Analyst", "Data Explorer"], label_visibility="collapsed")
    st.divider()
    dates = st.date_input("Order date range", value=(orders.order_date.min().date(), orders.order_date.max().date()))
    channels = st.multiselect("Sales channel", sorted(orders.channel.unique()), default=sorted(orders.channel.unique()))
    categories = st.multiselect("Product category", sorted(orders.product_category.unique()), default=sorted(orders.product_category.unique()))

if isinstance(dates, tuple) and len(dates)==2:
    lo, hi = pd.Timestamp(dates[0]), pd.Timestamp(dates[1])+pd.Timedelta(days=1)-pd.Timedelta(seconds=1)
else: lo, hi = orders.order_date.min(), orders.order_date.max()
f = orders[orders.order_date.between(lo,hi) & orders.channel.isin(channels) & orders.product_category.isin(categories)].copy()
r = returns[returns.order_id.isin(f.order_id)].copy()
joined = f.merge(r[["order_id","return_type","return_reason_category","return_reason_raw","qc_grade","reverse_pickup_cost","qc_cost","repacking_cost","inventory_loss","refund_amount","return_status"]], on="order_id", how="left")
delivered = f[f.delivery_status.eq("Delivered")]
cust_rate = calculate_customer_return_rate(f,r)
rto_rate = calculate_rto_rate(f,r)
overall_rate = calculate_overall_return_rate(f,r)
return_cost = calculate_return_cost(r)

def money(v): return f"₹{v:,.0f}"
def header(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)
def metrics(items):
    cols=st.columns(len(items))
    for c,(label,val,helptext) in zip(cols,items): c.metric(label,val,help=helptext)

if section == "Executive Overview":
    header("Returns & Profitability Control Centre", "A connected view of retained revenue, return drivers and preventable customer friction.")
    metrics([("Filtered orders",f"{len(f):,}","Synthetic order records matching current filters"),("Net sales",money(f.net_revenue.sum()),"Before return outcome adjustment"),("Customer return rate",f"{cust_rate:.1%}","Customer-initiated returns / delivered eligible orders"),("RTO rate",f"{rto_rate:.1%}","RTO orders / shipped orders"),("Return cost",money(return_cost),"Reverse pickup, QC, repacking and inventory loss")])
    left,right=st.columns(2)
    with left:
        monthly=f.assign(month=f.order_date.dt.to_period("M").astype(str)).groupby("month",as_index=False).net_revenue.sum()
        st.subheader("Sales trend"); st.plotly_chart(px.line(monthly,x="month",y="net_revenue",markers=True,labels={"month":"Month","net_revenue":"Net sales (₹)"}),use_container_width=True)
    with right:
        reasons=r.return_reason_category.value_counts().rename_axis("Return reason").reset_index(name="Orders")
        st.subheader("Return outcomes by reason"); st.plotly_chart(px.bar(reasons,x="Orders",y="Return reason",orientation="h",color_discrete_sequence=["#3478b8"]),use_container_width=True)
    st.subheader("Business guardrails")
    st.info("RTO, cancellation, customer-initiated returns and exchanges are reported separately. Recent orders may not have completed their return window, so rates are provisional.")
    st.caption("All records and financial metrics in this prototype are synthetic and for demonstration purposes only.")
elif section == "Return Intelligence":
    header("Return Intelligence", "Separate return mechanisms, then inspect who and what is driving them.")
    metrics([("Customer-initiated",f"{cust_rate:.1%}","Delivered orders with customer return outcome"),("RTO",f"{rto_rate:.1%}","RTO among shipped orders"),("Overall outcome rate",f"{overall_rate:.1%}","Unique orders with return/RTO/exchange outcome / filtered orders"),("Return records",f"{len(r):,}","Includes distinct outcome types")])
    a,b=st.columns(2)
    with a:
        st.subheader("Reasons"); st.plotly_chart(px.histogram(r,x="return_reason_category",color="return_type",barmode="group",labels={"return_reason_category":"Reason","return_type":"Outcome"}),use_container_width=True)
    with b:
        st.subheader("Return rate by channel")
        t=f.merge(r[["order_id","return_type"]],on="order_id",how="left"); t["has_return"]=t.return_type.notna()
        ch=t.groupby("channel",as_index=False).agg(orders=("order_id","nunique"),outcome_orders=("has_return","sum")); ch["rate"]=ch.outcome_orders/ch.orders
        st.plotly_chart(px.bar(ch,x="channel",y="rate",text=ch.rate.map(lambda x:f"{x:.1%}"),labels={"rate":"Orders with outcome"}),use_container_width=True)
    st.dataframe(r.groupby(["return_type","return_reason_category"],dropna=False).size().reset_index(name="orders"),use_container_width=True,hide_index=True)
elif section == "Campaign Profitability":
    header("Campaign Profitability", "Compare platform reported ROAS with retained revenue after observed returns.")
    result=campaign_profitability(f,r,data["campaigns"])
    metrics([("Campaigns",str(len(result)),"Campaign-level spend joined by campaign ID"),("Total spend",money(result.spend.sum()),"Synthetic campaign spend"),("Attributed retained revenue",money(result.retained_revenue.sum()),"Order revenue excluding customer-initiated returns and RTO")])
    st.plotly_chart(px.scatter(result,x="spend",y="retained_roas",size="attributed_orders",color="platform",hover_name="campaign_name",labels={"retained_roas":"Return-adjusted ROAS","spend":"Spend (₹)"}),use_container_width=True)
    st.dataframe(result.sort_values("retained_roas",ascending=False),use_container_width=True,hide_index=True)
    st.caption("Attribution uses the order's campaign_id field. This is synthetic last-touch linkage, not causal lift or independently verified ad attribution.")
elif section == "Product & Creative Insights":
    header("Product & Creative Insights", "Spot expectation gaps in sizing, colour, product versions and advertised claims.")
    p=f.groupby(["product_name","sku"],as_index=False).agg(orders=("order_id","nunique"),sales=("net_revenue","sum"))
    pr=f.merge(r[["order_id","return_type"]],on="order_id",how="left").groupby(["product_name","sku"],as_index=False).agg(orders=("order_id","nunique"),outcomes=("return_type",lambda x:x.notna().sum()));pr["outcome_rate"]=pr.outcomes/pr.orders
    st.subheader("Product outcome rate"); st.plotly_chart(px.bar(pr.sort_values("outcome_rate",ascending=False),x="sku",y="outcome_rate",color="product_name",labels={"outcome_rate":"Return/RTO/exchange rate"}),use_container_width=True)
    creative=data["creative_claims"].merge(data["products"][["product_name","capacity_litres","official_laptop_limit","product_version"]],left_on="advertised_product",right_on="product_name",how="left")
    creative["capacity_mismatch"]=creative.advertised_capacity.ne(creative.capacity_litres)
    creative["laptop_claim_mismatch"]=creative.advertised_laptop_limit>creative.official_laptop_limit
    st.subheader("Creative claims needing review"); st.dataframe(creative[creative.capacity_mismatch|creative.laptop_claim_mismatch][["creative_id","campaign_id","advertised_product","advertised_capacity","capacity_litres","advertised_laptop_limit","official_laptop_limit","approval_status"]],use_container_width=True,hide_index=True)
elif section == "Return Prevention Centre":
    header("Return Prevention Centre", "Find repeatable return signals, write evidence-backed pattern briefs, and turn them into owned actions.")
    st.subheader("Pattern discovery")
    st.caption("Patterns use customer-initiated returns among delivered orders. Minimum segment size: 15 delivered orders. A high rate is a review signal, not proof of cause.")
    patterns=detect_return_patterns(f,r,minimum_orders=15)
    if patterns.empty:
        st.info("No segments meet the minimum sample size under the current filters. Expand the date range or clear filters.")
        selected_pattern=None
    else:
        display=patterns.head(20).copy()
        display["return_rate"]=display.return_rate.map(lambda x:f"{x:.1%}")
        display["baseline_rate"]=display.baseline_rate.map(lambda x:f"{x:.1%}")
        display["lift_pp"]=display.lift_pp.map(lambda x:f"{x:+.1f} pp")
        st.dataframe(display.rename(columns={"dimension":"Dimension","segment":"Segment","orders":"Delivered orders","returns":"Customer returns","return_rate":"Return rate","baseline_rate":"Filtered baseline","lift_pp":"Difference"}),use_container_width=True,hide_index=True)
        choices=list(range(min(20,len(patterns))))
        chosen=st.selectbox("Pattern to investigate",choices,format_func=lambda i:f"{patterns.iloc[i].dimension}: {patterns.iloc[i].segment} · {patterns.iloc[i].return_rate:.1%} ({patterns.iloc[i].orders} delivered orders)")
        selected_pattern=patterns.iloc[chosen].to_dict()
        pat_ids=set(f.loc[f[selected_pattern["dimension"]].astype(str).eq(str(selected_pattern["segment"])),"order_id"]) if selected_pattern["dimension"] in f else set()
        reason_counts=r[r.order_id.isin(pat_ids)&r.return_type.eq("Customer Return")].return_reason_category.value_counts().head(5).to_dict()
        linked_tickets=data["support_tickets"][data["support_tickets"].order_id.isin(pat_ids)]
        ticket_counts=linked_tickets.issue_category.value_counts().head(5).to_dict() if not linked_tickets.empty else {}
        pattern_context={"top_return_reasons":reason_counts,"linked_support_issue_counts":ticket_counts,"filtered_order_count":len(f)}
        if st.button("Write pattern brief with AI",type="primary",key="write_pattern"):
            with st.spinner("Writing a grounded pattern brief…"):
                st.session_state["pattern_brief"]=generate_pattern_brief(selected_pattern,pattern_context)
                st.session_state["pattern_brief_key"]=(selected_pattern["dimension"],selected_pattern["segment"])
            status=gemini_status()
            if status["error"]: st.warning(f"Gemini request failed ({status['model']}): {status['error']}")
        brief=st.session_state.get("pattern_brief")
        current_key=(selected_pattern["dimension"],selected_pattern["segment"])
        if brief and st.session_state.get("pattern_brief_key")==current_key:
            st.markdown(f"#### {brief['summary']}")
            st.caption(brief["source"])
            st.markdown(f"**Evidence**  \n{brief['evidence']}\n\n**Hypothesis to validate**  \n{brief['hypothesis']}")
            st.markdown("**Suggested checks**")
            for action in brief["actions"]: st.write(f"- {action}")
            st.caption(f"Limitations: {brief['limitations']}")
        with st.expander("Supporting signals for selected pattern"):
            a,b=st.columns(2)
            a.write("**Return reasons**"); a.json(reason_counts)
            b.write("**Linked support themes**"); b.json(ticket_counts)
        if st.button("Create action from selected pattern",key="pattern_action",disabled=selected_pattern is None):
            save_case(f"Investigate {selected_pattern['dimension']}: {selected_pattern['segment']}","CX","High")
            st.success("Action added to the case tracker.")
    st.divider()
    st.subheader("Action tracker")
    with st.form("new_case"):
        title=st.text_input("Action / issue",placeholder="Update Commuter laptop fit guidance")
        owner=st.selectbox("Owner",["Product","Marketing","CX","Operations","Marketplace"])
        priority=st.select_slider("Priority",["Low","Medium","High"],value="High")
        if st.form_submit_button("Create action") and title.strip(): save_case(title.strip(),owner,priority)
    cases=list_cases()
    if not cases.empty:
        st.dataframe(cases,use_container_width=True,hide_index=True)
        case_id=st.selectbox("Update case",cases.id.tolist(),format_func=lambda x:cases.loc[cases.id==x,"title"].iloc[0])
        current_status=cases.loc[cases.id==case_id,"status"].iloc[0]
        status=st.selectbox("Status",["Open","In Progress","Done"],index=["Open","In Progress","Done"].index(current_status))
        if st.button("Save status"): update_case(case_id,status); st.rerun()
elif section == "Order 360":
    header("Order 360", "Search synthetic order identifiers and trace campaign, delivery, support and return evidence.")
    q=st.text_input("Search order ID, customer ID, SKU or campaign")
    if not q.strip():
        st.info("Enter an order ID (for example ORD0000001), customer ID, SKU, or campaign ID to search all orders. This lookup is independent of dashboard filters.")
    else:
        query=q.strip()
        match_mask=orders.apply(lambda col:col.astype("string").str.contains(query,case=False,regex=False,na=False)).any(axis=1)
        view=orders.loc[match_mask].copy()
        st.caption(f"{len(view):,} matching order(s) across the full dataset")
        if not view.empty:
            view=view.sort_values("order_date",ascending=False)
            selected=st.selectbox("Matching order",view.order_id.tolist(),format_func=lambda oid:f"{oid} · {view.loc[view.order_id==oid,'product_name'].iloc[0]} · {view.loc[view.order_id==oid,'order_date'].iloc[0].date()}")
            row=view.loc[view.order_id.eq(selected)].iloc[0]
            order_return=returns[returns.order_id.eq(selected)].copy()
            order_tickets=data["support_tickets"][data["support_tickets"].order_id.eq(selected)].copy()
            if order_tickets.empty and not data["support_tickets"].empty:
                order_tickets=data["support_tickets"][data["support_tickets"].customer_id.eq(row.customer_id)].copy()
            campaign=data["campaigns"][data["campaigns"].campaign_id.eq(row.campaign_id)] if pd.notna(row.campaign_id) else pd.DataFrame()
            creative=data["creative_claims"][data["creative_claims"].creative_id.eq(row.creative_id)] if pd.notna(row.creative_id) else pd.DataFrame()
            a,b,c,d=st.columns(4)
            a.metric("Order value",money(row.net_revenue)); b.metric("Order status",str(row.order_status)); c.metric("Delivery",str(row.delivery_status)); d.metric("Return records",len(order_return))
            overview,product,journey,support=st.tabs(["Order details","Product & campaign","Fulfilment & returns","Support"])
            with overview:
                st.dataframe(pd.DataFrame([{"Order ID":row.order_id,"Order date":row.order_date,"Customer ID":row.customer_id,"Customer type":row.customer_type,"Channel":row.channel,"Payment":row.payment_method,"SKU":row.sku,"Quantity":row.quantity,"List price":row.selling_price,"Discount":row.discount,"Net revenue":row.net_revenue}]),use_container_width=True,hide_index=True)
            with product:
                st.write({"Product":row.product_name,"Category":row.product_category,"Colour":row.colour,"SKU":row.sku,"Campaign ID":row.campaign_id,"Creative ID":row.creative_id,"UTM source":row.utm_source,"UTM campaign":row.utm_campaign})
                if not campaign.empty: st.markdown("**Campaign record**"); st.dataframe(campaign,use_container_width=True,hide_index=True)
                if not creative.empty: st.markdown("**Creative claims**"); st.dataframe(creative,use_container_width=True,hide_index=True)
            with journey:
                events=[{"Date":row.order_date,"Event":"Order placed","Status":row.order_status}]
                if pd.notna(row.delivery_date):events.append({"Date":pd.to_datetime(row.delivery_date),"Event":"Delivery","Status":row.delivery_status})
                for _,rr in order_return.iterrows():events.append({"Date":rr.return_date,"Event":str(rr.return_type),"Status":rr.return_status})
                st.dataframe(pd.DataFrame(events).sort_values("Date",na_position="last"),use_container_width=True,hide_index=True)
                if order_return.empty: st.info("No return or RTO record is linked to this order.")
                else: st.dataframe(order_return,use_container_width=True,hide_index=True)
            with support:
                if order_tickets.empty: st.info("No linked support tickets were found for this order or customer.")
                else: st.dataframe(order_tickets.sort_values("ticket_date",ascending=False),use_container_width=True,hide_index=True)
        else:
            st.warning("No order matched that search. Try the full order ID or a shorter SKU/campaign fragment.")
elif section == "AI Business Analyst":
    header("AI Business Analyst", "Ask a question; answers are grounded in aggregated synthetic application data.")
    if "analyst_history" not in st.session_state: st.session_state["analyst_history"]=[]
    for turn in st.session_state["analyst_history"]:
        with st.chat_message("user"): st.write(turn["question"])
        with st.chat_message("assistant"): st.markdown(turn["answer"])
    question=st.text_input("Question",placeholder="Why are Commuter 28L returns high?")
    suggested=False
    for sample in ["Which channel has the highest return rate?","What are the most common customer complaints?","Which campaigns have low retained revenue?"]:
        if st.button(sample): question=sample; suggested=True
    customer_returns=r[r.return_type.eq("Customer Return")]
    linked_customer_returns=customer_returns.merge(f[["order_id","product_name"]],on="order_id",how="inner")
    campaign_context=campaign_profitability(f,r,data["campaigns"]).sort_values("retained_roas").head(8)[["campaign_name","platform","spend","retained_revenue","retained_roas"]]
    support=data["support_tickets"][data["support_tickets"].order_id.isin(f.order_id)]
    product_patterns=detect_return_patterns(f,r,minimum_orders=15)
    reason_by_product={name:group.return_reason_category.value_counts().head(3).to_dict() for name,group in linked_customer_returns.groupby("product_name")} if not linked_customer_returns.empty else {}
    context={"orders":len(f),"customer_return_rate":cust_rate,"rto_rate":rto_rate,"overall_outcome_rate":overall_rate,"return_cost_inr":return_cost,
        "top_reasons":customer_returns.return_reason_category.value_counts().head(5).to_dict(),
        "return_reasons_by_product":reason_by_product,
        "channel_customer_return_rates":customer_return_rate_by_dimension(f,r,"channel"),
        "product_customer_return_rates":product_patterns[product_patterns.dimension.eq("product_name")].head(8).to_dict("records"),
        "support_issue_counts":support.issue_category.value_counts().head(8).to_dict(),
        "campaigns":__import__("json").loads(campaign_context.to_json(orient="records"))}
    submitted=st.button("Ask analyst",type="primary",disabled=not question)
    if submitted or suggested:
        with st.spinner("Building an evidence based response…"):
            answer=answer_question(question,context,st.session_state["analyst_history"])
        status=gemini_status()
        if status["error"]: st.warning(f"Gemini request failed ({status['model']}): {status['error']}")
        st.session_state["analyst_history"].append({"question":question,"answer":answer})
        st.rerun()
    st.caption("Only aggregated metrics are sent to Gemini. The local fallback works without credentials.")
elif section == "Data Explorer":
    header("Data Explorer", "Inspect, filter and download source datasets. Raw CSV files are never edited here.")
    name=st.selectbox("Dataset",list(data)); df=data[name].copy()
    c1,c2=st.columns(2); c1.metric("Rows",f"{len(df):,}"); c2.metric("Columns",len(df.columns))
    search=st.text_input("Search across displayed columns")
    if search: df=df[df.astype(str).apply(lambda col:col.str.contains(search,case=False,na=False)).any(axis=1)]
    st.dataframe(df,use_container_width=True,hide_index=True)
    st.download_button("Download filtered CSV",df.to_csv(index=False).encode(),file_name=f"{name}_filtered.csv",mime="text/csv")
    missing=data[name].isna().sum(); st.subheader("Data quality: missing values"); st.dataframe(missing[missing.gt(0)].rename("missing").rename_axis("column").reset_index(),hide_index=True,use_container_width=True)

with st.sidebar:
    st.divider(); st.subheader("AI verdict")
    if st.button("Generate AI Verdict",use_container_width=True):
        with st.spinner("Reviewing current filtered evidence…"):
            verdict=generate_business_verdict({"orders":len(f),"customer_return_rate":cust_rate,"rto_rate":rto_rate,"overall_outcome_rate":overall_rate,"return_cost_inr":return_cost,"top_reasons":r.return_reason_category.value_counts().head(5).to_dict()})
        st.session_state["verdict"]=verdict
        status=gemini_status()
        if status["error"]: st.warning(f"Gemini request failed ({status['model']}): {status['error']}")
    if st.session_state.get("verdict"):
        st.caption("Gemini AI · AI-generated business verdict")
        st.write(st.session_state["verdict"])
    st.caption("Hawky Intelligence | Breltz Demo Environment")
st.caption("All records and financial metrics in this prototype are synthetic and for demonstration purposes only.")
