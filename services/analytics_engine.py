"""Order-level analytics with explicit outcome and denominator definitions."""
import pandas as pd

CUSTOMER_TYPES={"Customer Return","Exchange"}
RTO_TYPES={"RTO"}

def _types(r): return r["return_type"].astype(str).str.strip().str.lower()

def calculate_customer_return_rate(orders, returns):
    eligible=orders[orders.delivery_status.eq("Delivered")]
    if eligible.order_id.nunique()==0:return 0.0
    mask=_types(returns).eq("customer return")
    ids=set(returns.loc[mask,"order_id"])
    return eligible.order_id.isin(ids).sum()/eligible.order_id.nunique()

def calculate_rto_rate(orders, returns):
    shipped=orders[orders.delivery_status.isin(["Delivered","In Transit","Failed"])].order_id.nunique()
    if not shipped:return 0.0
    ids=set(returns.loc[_types(returns).eq("rto"),"order_id"])
    return orders[orders.order_id.isin(ids)].order_id.nunique()/shipped

def calculate_overall_return_rate(orders, returns):
    n=orders.order_id.nunique()
    return orders.order_id.isin(set(returns.order_id)).sum()/n if n else 0.0

def calculate_return_cost(returns):
    cols=[c for c in ["reverse_pickup_cost","qc_cost","repacking_cost","inventory_loss"] if c in returns]
    return float(returns[cols].fillna(0).sum().sum()) if cols else 0.0

def calculate_contribution_margin(retained_revenue, variable_costs, advertising_costs):
    return 0.0 if retained_revenue<=0 else (retained_revenue-variable_costs-advertising_costs)/retained_revenue

def campaign_profitability(orders, returns, campaigns):
    excluded=returns.loc[_types(returns).isin({"customer return","rto"}),"order_id"]
    retained=orders[~orders.order_id.isin(set(excluded))]
    revenue=retained.groupby("campaign_id",dropna=True).net_revenue.sum().rename("retained_revenue")
    count=retained.groupby("campaign_id",dropna=True).order_id.nunique().rename("attributed_orders")
    out=campaigns.merge(revenue,on="campaign_id",how="left").merge(count,on="campaign_id",how="left")
    out[["retained_revenue","attributed_orders"]]=out[["retained_revenue","attributed_orders"]].fillna(0)
    out["retained_roas"]=out.retained_revenue.div(out.spend.where(out.spend.ne(0))).fillna(0)
    return out

def calculate_return_adjusted_roas(retained_revenue, spend):
    return float(retained_revenue/spend) if spend else 0.0

def calculate_product_return_rate(orders,returns):
    t=orders[["order_id","product_name"]].merge(returns[["order_id"]].drop_duplicates().assign(outcome=1),on="order_id",how="left")
    return t.groupby("product_name").agg(orders=("order_id","nunique"),outcomes=("outcome","sum")).assign(rate=lambda x:x.outcomes/x.orders)

def calculate_channel_return_rate(orders,returns):
    t=orders[["order_id","channel"]].merge(returns[["order_id"]].drop_duplicates().assign(outcome=1),on="order_id",how="left")
    return t.groupby("channel").agg(orders=("order_id","nunique"),outcomes=("outcome","sum")).assign(rate=lambda x:x.outcomes/x.orders)

def calculate_qc_distribution(returns): return returns.qc_grade.value_counts(dropna=False).rename_axis("qc_grade").reset_index(name="count")
def calculate_customer_segment_returns(orders,returns): return calculate_channel_return_rate(orders.rename(columns={"customer_type":"channel"}),returns)

def detect_return_patterns(orders, returns, minimum_orders=15):
    """Find high-frequency customer-return segments using order-level denominators."""
    dimensions=["product_name","sku","product_category","colour","channel","customer_type","campaign_id"]
    eligible=orders[orders.delivery_status.eq("Delivered")].copy()
    if eligible.empty:return pd.DataFrame(columns=["dimension","segment","orders","returns","return_rate","baseline_rate","lift_pp"])
    customer_return_ids=set(returns.loc[_types(returns).eq("customer return"),"order_id"])
    eligible["customer_return"]=eligible.order_id.isin(customer_return_ids)
    baseline=float(eligible.customer_return.mean())
    results=[]
    for dimension in dimensions:
        if dimension not in eligible:continue
        grouped=eligible.groupby(dimension,dropna=False).agg(orders=("order_id","nunique"),returns=("customer_return","sum"))
        grouped=grouped[grouped.orders>=minimum_orders]
        for value,row in grouped.iterrows():
            rate=float(row.returns/row.orders)
            results.append({"dimension":dimension,"segment":"(unattributed)" if pd.isna(value) else str(value),"orders":int(row.orders),"returns":int(row.returns),"return_rate":rate,"baseline_rate":baseline,"lift_pp":(rate-baseline)*100})
    return pd.DataFrame(results,columns=["dimension","segment","orders","returns","return_rate","baseline_rate","lift_pp"]).sort_values(["lift_pp","returns"],ascending=False).reset_index(drop=True)

def customer_return_rate_by_dimension(orders, returns, dimension):
    """Customer-initiated return rate by dimension among delivered orders."""
    if dimension not in orders.columns:return {}
    eligible=orders[orders.delivery_status.eq("Delivered")][["order_id",dimension]].copy()
    if eligible.empty:return {}
    returned=set(returns.loc[_types(returns).eq("customer return"),"order_id"])
    eligible["customer_return"]=eligible.order_id.isin(returned)
    grouped=eligible.groupby(dimension,dropna=False).agg(orders=("order_id","nunique"),returns=("customer_return","sum"))
    return {("(unattributed)" if pd.isna(k) else str(k)): {"orders":int(v.orders),"returns":int(v.returns),"rate":float(v.returns/v.orders)} for k,v in grouped.iterrows()}
