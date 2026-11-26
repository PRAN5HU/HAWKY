from pathlib import Path
import pandas as pd
from config.settings import RAW_DATA_DIR

def test_generated_datasets_have_expected_links():
    orders=pd.read_csv(RAW_DATA_DIR/"orders.csv"); returns=pd.read_csv(RAW_DATA_DIR/"returns.csv")
    assert len(orders)==5000
    assert returns.order_id.isin(orders.order_id).all()
    assert set(returns.return_type).issubset({"Customer Return","RTO","Exchange"})
    assert set(orders.channel).issubset({"Website","Amazon","Myntra","Corporate/Pop-up"})
