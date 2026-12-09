# retail-lakehouse-databricks
An end-to-end retail project on Databricks platform : from 1M+ raw transactions to segments, product pairs, a revenue forecast and a natural-language app.

![Databricks](https://img.shields.io/badge/Databricks-Free%20Edition-FF3621?logo=databricks&logoColor=white)
![Unity Catalog](https://img.shields.io/badge/Unity%20Catalog-governed-blue)
![Delta Lake](https://img.shields.io/badge/Delta%20Lake-medallion-00ADD4)
![MLflow](https://img.shields.io/badge/MLflow-tracked-0194E2?logo=mlflow&logoColor=white)
![Status](https://img.shields.io/badge/status-in%20progress-yellow)

---

## The business problem

A UK online retailer has two years of transaction data and three questions:

| # | Business question | Where it is answered |
|---|---|---|
| 1 | **Who are our best customers, and who is at risk of leaving?** | RFM segmentation + 3-year CLTV (`gold.customer_rfm`, `gold.customer_cltv`) |
| 2 | **Which products sell together?** | Market basket analysis with support, confidence and lift (`gold.product_pairs`) |
| 3 | **How much revenue should we expect next month?** | Weekly revenue forecast tracked in MLflow (`gold.revenue_forecast`) |

All three are answered on **one platform**, from raw files to an app a store manager can use.

---

## Architecture

```mermaid
flowchart LR
    A["CSV files<br/>Online Retail II"] --> B["Volume<br/>bronze.raw_files"]
    B --> C["Bronze<br/>online_retail_raw<br/>(raw text + lineage)"]
    C --> D["Silver<br/>sales_lines, returns<br/>(typed, cleaned, checked)"]
    D --> E["Gold<br/>daily_sales, customer_summary,<br/>product_summary"]
    E --> F["Analytics<br/>RFM, CLTV, product pairs"]
    E --> G["ML<br/>revenue forecast<br/>(MLflow)"]
    F --> H["AI/BI Dashboard<br/>+ Genie space"]
    G --> H
    F --> I["Streamlit<br/>Databricks App"]
    G --> I
    subgraph Governance["Unity Catalog: retail_demo"]
        B
        C
        D
        E
        F
        G
    end
```

![Pipeline graph](docs/images/pipeline-graph.png)

---

## What I built, layer by layer

| Layer | What it does | Databricks feature | Why this choice |
|---|---|---|---|
| **Storage & governance** | One catalog `retail_demo` with `bronze`, `silver`, `gold`, `ml` schemas and a volume for raw files | Unity Catalog, Volumes | Central permissions, lineage and discovery from day one |
| **Bronze** | Loads both CSVs as-is (all text), adds `_source_file` and `_ingested_at` | PySpark, Delta Lake, `_metadata` column | Keeps an untouched, auditable copy of the source |
| **Silver** | Casts types, trims text, splits returns (invoices starting with `C`) into their own table, removes duplicates and invalid rows | PySpark, Delta Lake | One trusted, typed version of every sales line |
| **Gold** | Daily sales by country, one row per customer, one row per product, with table comments | Databricks SQL | Business-ready tables that dashboards, models and Genie all share |
| **Analytics** | RFM scores and segments, simple 3-year CLTV, product-pair lift | SQL window functions (`NTILE`) and self-joins | Transparent logic a business user can read and challenge |
| **Machine learning** | Weekly revenue forecast with lag features, compared with a same-week-last-year baseline | scikit-learn, MLflow tracking | Every run, parameter and metric is logged and reproducible |
| **Automation** | Declarative Bronze → Silver → Gold pipeline with data quality expectations, plus a scheduled Job | Lakeflow Declarative Pipelines, Lakeflow Jobs | Production pattern: incremental loads, quality metrics, dependencies |
| **BI & self-service** | KPI dashboard and a natural-language Q&A space | AI/BI Dashboards, Genie | Business users get answers without writing SQL |
| **Application** | Four-tab app: Segments, Bought together, Forecast, Ask a question | Databricks Apps (Streamlit), Databricks SQL connector, Genie API | Shows the data as a product, not just tables |

---

## Results

**Data volume:** ~1.07M raw rows (Dec 2009 – Dec 2011), _X_ clean sales lines, _X_ customers, _X_ products, _X_ countries.

| Segment | Customers | Revenue (£) | Share of revenue |
|---|---|---|---|
| Champions | 1,295 | 11,823,479 | 68.0% |
| Loyal | 1,404 | 2,894,959 | 16.7% |
| New or promising | 448 | 215,430 | 1.2% |
| At risk | 827 | 1,604,896 | 9.2% |
| Hibernating | 1,523 | 641,082 | 3.7% |
| Needs attention | 381 | 194,959 | 1.1% |

**Top product pairs by lift:**

| support | confidence | lift |
|---|---|---|
|0.013|0.694|36.15|
|0.0138|0.663|34.62|
|0.0136|0.72|31.62|
|0.0162|0.772|31.45|
|0.0123|0.626|31.1|

**Revenue forecast**

| Model | MAPE (8-week holdout) |
|---|---|
| Baseline: same week last year | 16.1% |
| scikit-learn model with lag features (GBR, depth 2) | 17.0% |

The seasonal baseline slightly outperformed the model. With only ~2 years of weekly data (about 45 training weeks after the 52-week lag), there isn't enough history for gradient boosting to beat "same week last year". Next steps: more history, promotion and holiday features, or a seasonal model such as Prophet.

**Key insight:** Champions are 22% of customers but generate 68% of revenue (£11.8M), so retention spend should protect them first. The next-biggest opportunity is the £1.6M held by At risk customers (14% of the base), a clear target for a win-back campaign.

---

## Screenshots

![AI/BI dashboard](docs/images/dashboard.png)
![Streamlit app](docs/images/app.png)
![MLflow runs](docs/images/mlflow_runs.png)
![Genie answer](docs/images/genie.png) 

**Streamlit app demo**

[app-demo.webm](https://github.com/user-attachments/assets/110a1822-96d3-43f6-8416-39324d7be80e)

## Assumptions and trade-offs

- **Rows without a customer ID** stay in Silver because they are real revenue, but are excluded from customer analytics (RFM, CLTV).
- **Returns** (invoice numbers starting with `C`) are kept in a separate `silver.returns` table rather than deleted, so return rates can be analysed later.
- **CLTV** = average order value × orders per year × **3-year lifespan** × **25% margin**. Both figures are assumptions, stated so they can be challenged and changed.
- **Bronze keeps everything as text** (no schema inference); typing happens once, in Silver.
- **Column names:** the source column `Customer ID` contains a space, so the Bronze table uses Delta column mapping (`delta.columnMapping.mode = name`) to keep the original name.
- **Product pairs** use a SQL self-join (pairs only). Spark MLlib `FPGrowth` would find larger itemsets and is a natural next step.
- **Free Edition limits:** serverless compute only, no custom clusters, raw files uploaded manually instead of streamed from cloud storage, and apps stop after 24 hours.

---

## Repository structure

```
retail-lakehouse-databricks/
├── notebooks/
│   ├── 01_bronze_ingest          # PySpark: CSV → Bronze Delta table
│   ├── 02_silver_clean           # PySpark: typing, cleaning, returns split
│   ├── 03_gold_tables            # SQL: daily sales, customer and product summaries
│   ├── 04_customer_analytics     # SQL: RFM, CLTV, product pairs
│   └── 05_forecast               # Python: scikit-learn + MLflow
├── pipelines/
│   └── retail_pipeline.sql       # Lakeflow declarative pipeline with expectations
├── app/
│   ├── app.py                    # Streamlit Databricks App
│   ├── app.yaml
│   └── requirements.txt
├── docs/
│   └── images/                   # screenshots used in this README
└── README.md
```

---

## How to run it

1. **Set up:** create a free [Databricks Free Edition](https://www.databricks.com/learn/free-edition) workspace and clone this repo as a Git folder (Workspace → Create → Git folder).
2. **Get the data:** download [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) from the UCI Machine Learning Repository and convert both Excel sheets to CSV.
3. **Unity Catalog:** create catalog `retail_demo`, schemas `bronze`, `silver`, `gold`, `ml`, and volume `bronze.raw_files`; upload the two CSVs to the volume.
4. **Bronze → Silver → Gold:** run notebooks `01` to `03` on serverless compute.
5. **Analytics:** run `04_customer_analytics`.
6. **Forecast:** run `05_forecast` and open the MLflow experiment to compare runs.
7. **Automate:** create the Lakeflow pipeline from `pipelines/retail_pipeline.sql` (catalog `retail_demo`, schema `pipeline`) and a Job that runs the pipeline, then notebooks `04` and `05`.
8. **Dashboard & Genie:** build the AI/BI dashboard on the Gold tables and create the "Ask the retailer" Genie space.
9. **App:** deploy `app/` as a Databricks App with a SQL warehouse and the Genie space as resources.

---

## At enterprise scale I would

- Replace manual uploads with **Auto Loader** reading from cloud storage, for incremental, schema-aware ingestion.
- Add **Unity Catalog row filters and column masks** so regional teams see only their countries and PII is protected.
- Serve the forecast through **Model Serving** endpoints for real-time scoring.
- Share Gold tables with suppliers through **Delta Sharing**, without copying data.
- Control cost with **serverless budget policies**, job compute and table optimisation (liquid clustering, predictive optimisation).
- Add **CI/CD with Databricks Asset Bundles** to promote code from dev to prod.

---

## Tech stack

Databricks Free Edition · Unity Catalog · Delta Lake · PySpark · Databricks SQL · Lakeflow Declarative Pipelines · Lakeflow Jobs · MLflow · scikit-learn · AI/BI Dashboards · Genie · Databricks Apps · Streamlit · GitHub

---

## Author

**Neha Dhamnani** — data science, analytics and pre-sales
[LinkedIn](https://www.linkedin.com/in/neha-dhamnani/)

_Dataset: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository._

