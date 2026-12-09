import os
import pandas as pd
import streamlit as st
from databricks import sql
from databricks.sdk import WorkspaceClient
from databricks.sdk.core import Config

cfg = Config() # picks up the app's credentials automatically
WAREHOUSE = os.getenv("DATABRICKS_WAREHOUSE_ID")

@st.cache_data(ttl=600)
def query(q: str) -> pd.DataFrame:
    with sql.connect(server_hostname=cfg.host,
                     http_path=f"/sql/1.0/warehouses/{WAREHOUSE}",
                     credentials_provider=lambda: cfg.authenticate) as conn:
        with conn.cursor() as cur:
            cur.execute(q)
            return cur.fetchall_arrow().to_pandas()
st.set_page_config(page_title="Retail Insights", layout="wide")
st.title("Retail Insights")
tab1, tab2, tab3, tab4 = st.tabs(["Segments", "Bought together", "Forecast", "Ask a question"])

with tab1: 
    seg = query("SELECT segment, COUNT(*) customers, ROUND(SUM(monetary)) revenue "
                "FROM retail_demo.gold.customer_rfm GROUP BY 1 ORDER BY revenue DESC")
    st.bar_chart(seg, x="segment", y="revenue")
    pick = st.selectbox("Segment", seg["segment"])
    st.dataframe(query(f"SELECT c.customer_id, c.country, c.frequency, c.monetary, v.cltv_3yr "
                       f"FROM retail_demo.gold.customer_rfm c JOIN retail_demo.gold.customer_cltv v "
                       f"USING (customer_id) WHERE c.segment = '{pick}' ORDER BY v.cltv_3yr DESC LIMIT 50"))

with tab2: 
    pairs = query("SELECT item_a_name, item_b_name, together, lift FROM retail_demo.gold.product_pairs")
    product = st.selectbox("Product", sorted(pairs["item_a_name"].dropna().unique()))
    st.dataframe(pairs[pairs["item_a_name"] == product].sort_values("lift", ascending=False))

with tab3: 
    fc = query("SELECT week, revenue AS actual, forecast FROM retail_demo.gold.revenue_forecast ORDER BY week")
    st.line_chart(fc, x="week", y=["actual", "forecast"])

with tab4: 
    question = st.text_input("Ask about sales, customers or products")
    if question:
        try:
            w = WorkspaceClient()
            msg = w.genie.start_conversation_and_wait(os.getenv("GENIE_SPACE_ID"), question)
            for att in msg.attachments or []:
                if att.text:
                    st.write(att.text.content)
                if att.query:
                    st.code(att.query.query, language="sql") 
                    st.dataframe(query(att.query.query))
        except Exception as e:
            st.warning(f"Genie is not available here ({e}). Try the other tabs.")