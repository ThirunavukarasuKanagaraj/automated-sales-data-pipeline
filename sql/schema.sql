-- MySQL DDL for the sales warehouse (generated from src/db.py; the pipeline creates these automatically).

CREATE TABLE etl_run_log (
	run_id INTEGER NOT NULL AUTO_INCREMENT, 
	source VARCHAR(10) NOT NULL, 
	started_at DATETIME NOT NULL, 
	finished_at DATETIME, 
	rows_extracted INTEGER, 
	rows_loaded INTEGER, 
	rows_rejected INTEGER, 
	duplicates_removed INTEGER, 
	status VARCHAR(10) NOT NULL, 
	message VARCHAR(500), 
	PRIMARY KEY (run_id)
);


CREATE TABLE etl_watermark (
	source VARCHAR(10) NOT NULL, 
	last_order_date DATE NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (source)
);


CREATE TABLE sales (
	order_id VARCHAR(20) NOT NULL, 
	order_date DATE NOT NULL, 
	order_month VARCHAR(7) NOT NULL, 
	customer_id VARCHAR(20) NOT NULL, 
	product VARCHAR(100) NOT NULL, 
	category VARCHAR(50) NOT NULL, 
	region VARCHAR(20) NOT NULL, 
	quantity INTEGER NOT NULL, 
	unit_price NUMERIC(12, 2) NOT NULL, 
	discount NUMERIC(4, 2) NOT NULL, 
	revenue NUMERIC(14, 2) NOT NULL, 
	source VARCHAR(10) NOT NULL, 
	loaded_at DATETIME NOT NULL DEFAULT (now()), 
	PRIMARY KEY (order_id)
);

CREATE INDEX ix_sales_month_region ON sales (order_month, region);
CREATE INDEX ix_sales_order_date ON sales (order_date);
CREATE INDEX ix_sales_region_date ON sales (region, order_date);
