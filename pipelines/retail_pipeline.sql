-- Bronze: picks up any new CSV dropped into the volume
CREATE OR REFRESH STREAMING TABLE bronze_sales
COMMENT 'Raw online retail rows, incremental'
AS SELECT Invoice,
          StockCode,
          Description,
          Quantity,
          InvoiceDate,
          Price,
          `Customer ID` AS customer_id,
          Country,
          _metadata.file_path AS _source_file,
          current_timestamp() AS _ingested_at
FROM STREAM read_files('/Volumes/retail_demo/bronze/raw_files/', format => 'csv', header => true);

-- Silver: typed and checked; bad rows are dropped and counted
CREATE OR REFRESH MATERIALIZED VIEW silver_sales (
    CONSTRAINT valid_quantity EXPECT (quantity > 0) ON VIOLATION DROP ROW,
    CONSTRAINT valid_price EXPECT (unit_price > 0) ON VIOLATION DROP ROW,
    CONSTRAINT has_date EXPECT (invoice_ts IS NOT NULL) ON VIOLATION DROP ROW)
AS SELECT Invoice AS invoice_no, StockCode AS stock_code, trim(Description)
AS description, 
    CAST(Quantity AS INT) AS quantity, to_timestamp(InvoiceDate) AS invoice_ts,
    to_date(to_timestamp(InvoiceDate)) AS invoice_date,
    CAST(Price AS DECIMAL(10,2)) AS unit_price,
    CAST(CAST(customer_id  AS DOUBLE) AS INT) AS customer_id, Country AS country,
    CAST(Quantity AS INT) * CAST(Price AS DECIMAL(10,2)) AS line_amount
FROM bronze_sales
WHERE NOT startswith(Invoice, 'C');

-- Gold
CREATE OR REFRESH MATERIALIZED VIEW gold_daily_sales
AS SELECT invoice_date, country, ROUND(SUM(line_amount), 2) AS revenue,
    COUNT(DISTINCT invoice_no) AS orders, SUM(quantity) AS units,
    COUNT(DISTINCT customer_id) AS customers
FROM silver_sales
GROUP BY invoice_date, country;