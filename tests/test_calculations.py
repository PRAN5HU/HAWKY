import pandas as pd
from services.analytics_engine import calculate_customer_return_rate,calculate_rto_rate,calculate_overall_return_rate,calculate_return_cost,calculate_return_adjusted_roas,calculate_contribution_margin,campaign_profitability,detect_return_patterns

def fixtures():
    orders=pd.DataFrame({"order_id":["a","b","c"],"delivery_status":["Delivered","Failed","Delivered"],"net_revenue":[100,200,100]})
    returns=pd.DataFrame({"order_id":["a","b"],"return_type":["Customer Return","RTO"],"reverse_pickup_cost":[10,20],"qc_cost":[2,2],"repacking_cost":[1,1],"inventory_loss":[0,5]})
    return orders,returns
def test_return_types_are_separate():
    o,r=fixtures(); assert calculate_customer_return_rate(o,r)==0.5; assert calculate_rto_rate(o,r)==1/3; assert calculate_overall_return_rate(o,r)==2/3
def test_cost_and_profitability_math():
    _,r=fixtures(); assert calculate_return_cost(r)==41; assert calculate_return_adjusted_roas(300,100)==3; assert calculate_contribution_margin(100,60,10)==.3
def test_empty_handling():
    o,r=fixtures(); assert calculate_customer_return_rate(o.iloc[:0],r)==0; assert calculate_rto_rate(o.iloc[:0],r)==0
def test_campaign_retained_roas_excludes_return_and_rto():
    o,r=fixtures(); o["campaign_id"]=["x","x","y"]
    campaigns=pd.DataFrame({"campaign_id":["x","y"],"campaign_name":["X","Y"],"platform":["Meta","Meta"],"spend":[50,25]})
    result=campaign_profitability(o,r,campaigns).set_index("campaign_id")
    assert result.loc["x","retained_revenue"]==0
    assert result.loc["y","retained_revenue"]==100
    assert result.loc["y","retained_roas"]==4
def test_pattern_detection_returns_segment_evidence():
    o,r=fixtures(); o["product_name"]=["Commuter","Other","Other"]
    found=detect_return_patterns(o,r,minimum_orders=1)
    result=found[(found.dimension=="product_name")&(found.segment=="Commuter")].iloc[0]
    assert result.orders==1 and result.returns==1 and result.return_rate==1
