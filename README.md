# Disney+ VIP Revenue & Customer Analytics Pipeline

An end-to-end Data Engineering and Business Intelligence project built on **AWS** and **Power BI**. The pipeline integrates multi-table NoSQL data from **Amazon DynamoDB** with transactional payment records (`CSV`), transforms and joins them using **AWS Glue (PySpark)** and **Amazon Athena (SQL)**, and visualizes revenue insights for high-value (VIP) accounts spending over **$220**.

> **Note:** All data in this project is **synthetic**, generated with the Python scripts in `scripts/`. It does not come from Disney+ and contains no real customer information.

![Dashboard Preview](assets/dashboard_preview.png)

---

## Business Questions

The dashboard answers the following questions:

1. Who are the most valuable (VIP) customers and how much do they spend?
2. How much VIP revenue is at risk because accounts are past due or canceled?
3. Which countries generate the most VIP revenue?

> **VIP definition:** an account whose total payments exceed **$220** over the 6-month period. In this synthetic dataset the average account pays **$234.70** in 6 months (range $173.94 – $287.94), so the threshold selects **121 of 150 accounts (81%)**, i.e. accounts spending above the low end of the range rather than a small elite segment.

---

## Architecture & Tech Stack

```text
Python (seed_data.py) ─────────▶ Amazon DynamoDB (5 NoSQL Tables) ──┐
                                                                    ├──▶ Amazon S3 (Raw Data Lake)
Python (generate_payments.py) ─▶ Transactional CSV (payments.csv) ──┘              │
                                                                                   ▼
Power BI Dashboard ◀── CSV export ◀── Amazon Athena (SQL & Deduplication) ◀── AWS Glue (PySpark ETL)
```

| Layer | Technology |
|---|---|
| Data generation & ingestion | Python (`boto3`), Amazon DynamoDB, CSV |
| Data lake & storage | Amazon S3 (`.json`, `.csv`, `.parquet`) |
| ETL & data quality | AWS Glue (PySpark, Glue Data Quality), Snappy Parquet |
| Analytical querying | Amazon Athena (SQL) |
| Visualization | Microsoft Power BI |

---

## Data Model

The pipeline integrates two raw data sources stored in Amazon S3.

**1. Structured data (CSV)**
* `payments.csv` – 900 billing records: 150 accounts × 6 monthly payments (January–June 2025). Columns: `accountid`, `year`, `month`, `amount`. Each payment is randomly one of three plan prices: `$28.99`, `$37.99` or `$49.99`.

**2. Semi-structured NoSQL data (5 DynamoDB tables, 1,750 records in total)**

| DynamoDB table | Export file | Records | Key schema | Description |
|---|---|---|---|---|
| `Accounts` | `ddb_accounts.json` | 150 | PK: `AccountID` | Account metadata, country, status (`ACTIVE`, `PAST_DUE`, `CANCELED`) |
| `Profiles` | `ddb_profiles.json` | 300 | PK: `ProfileID` | 2 profiles per account (Main, Kids) |
| `Sessions` | `ddb_sessions.json` | 300 | PK: `SessionID` (TTL on `ExpiresAt`) | Login and session records |
| `PlaybackEvents` | `ddb_playback_events.json` | 600 | PK: `ProfileID`, SK: `WatchedAt` | Content streaming and playback logs |
| `MyList` | `ddb_my_list.json` | 400 | PK: `ProfileID`, SK: `ContentID` | Saved watchlist items per profile |

Accounts and payments are linked by the account ID (`ACC#1001` – `ACC#1150`).


---

## Pipeline Steps

1. **Generate & load data** – `seed_data.py` populates the 5 DynamoDB tables; `generate_payments.py` creates `payments.csv`.
2. **Land raw data in S3** – DynamoDB exports and the payments CSV are stored in the raw zone of the data lake.
3. **ETL in AWS Glue** – the PySpark job `disney-payments-etl.py` reads `payments.csv`, aggregates spend per account, keeps accounts with `SUM(amount) > 220`, and writes Snappy-compressed Parquet.
4. **Data quality** – Glue Data Quality (`EvaluateDataQuality`) validates the aggregated dataset (`ColumnCount > 0`) before writing the Parquet output to S3.
5. **Analysis in Athena** – SQL queries (`sql/`) join the aggregated VIP payments with DynamoDB account metadata, deduplicate records, and produce the final datasets.
6. **Visualization** – the Athena results are exported to CSV and loaded into Power BI.

---

## Key Business Insights

Based on the final analytical dataset (`121` VIP accounts with total spend > `$220`):

* **Total VIP revenue:** `$29,176.74`, with an **average spend per user** of `$241.13`.
* **Revenue at risk:** `57.68%` (`$16,828.80`) of revenue comes from `ACTIVE` accounts, while over **42%** is at risk (`PAST_DUE`: `$6,532.38` / `22.39%`) or already lost (`CANCELED`: `$5,815.56` / `19.93%`). This points to a clear opportunity for targeted retention campaigns.
* **Geographic distribution:** the **US** is the top market, followed by **ES**, **GB**, **PL**, **FR** and **DE**. Note that countries and statuses are assigned randomly in the generator, so this ranking illustrates the analysis method, not a real market pattern. 

---

## Engineering Highlights

* **Multi-source integration:** combined semi-structured NoSQL exports from DynamoDB with structured CSV payment data in S3.
* **Automated ETL:** AWS Glue PySpark job that aggregates spend per account, filters VIP accounts and outputs Snappy-compressed Parquet.
* **Data quality checks:** Glue Data Quality rules applied to the input data.
* **Deduplication:** repeated Glue runs wrote overlapping output and inflated revenue totals. I detected this by validating totals and fixed it with deduplication logic in the Athena SQL queries.
* **Interactive reporting:** Power BI dashboard with country filter, KPI cards, subscription status breakdown and a top-customer revenue table.

---

## Repository Structure

```text
├── assets/
│   └── dashboard_preview.png            # Preview of the Power BI report
├── aws_glue/
│   └── disney-payments-etl.py           # PySpark ETL script used in AWS Glue
├── data/
│   ├── raw/                             # Raw DynamoDB exports (5 JSON files) & payments.csv
│   └── processed/
│       └── vip_accounts_details.csv     # Final cleaned dataset (121 VIP accounts)
├── powerbi/
│   ├── disney_vip_dashboard.pbix        # Source Power BI Desktop file
│   └── disney_vip_dashboard.pdf         # Static PDF export of the dashboard
├── scripts/
│   ├── generate_payments.py             # Synthetic payment data generator (900 rows)
│   └── seed_data.py                     # Populates DynamoDB tables (1,750 records)
└── sql/
    ├── 01_vip_accounts_details.sql      # Athena query for VIP account aggregation
    └── 02_revenue_by_country_status.sql # Athena query for country/status breakdown
```

---

## How to View the Dashboard

1. **Quick preview:** see the image at the top of this page or open `powerbi/disney_vip_dashboard.pdf`.
2. **Interactive version:** download `powerbi/disney_vip_dashboard.pbix` and open it in **Power BI Desktop** (the dataset is embedded in the file).

---

## How to Reproduce

> Requires an AWS account. Running the pipeline may incur small costs (the dataset is tiny, so they should be minimal).

1. Configure AWS credentials locally (`aws configure`). **Never commit credentials to the repository.**
2. Install dependencies: `pip install boto3`.
3. Create the 5 DynamoDB tables with the key schema from the Data Model section (the script does not create tables). Enable TTL on `ExpiresAt` for `Sessions` if desired.
4. Run `python scripts/seed_data.py` to populate the tables, then `python scripts/generate_payments.py` to generate `payments.csv`.
   Both generators are random and unseeded, so a fresh run produces different numbers than those reported above. Use the files in `data/` to reproduce the exact results.
5. Upload the exports and CSV to your S3 bucket and create the tables in the Glue Data Catalog (crawler).
6. Create a Glue job from `aws_glue/disney-payments-etl.py` and run it.
7. Run the queries from `sql/` in Athena and export the results to CSV.

Alternatively, skip the AWS steps: the raw and processed data are included in `data/`, and the dashboard can be opened directly from the `.pbix` file.

---

## Limitations & Future Improvements

* The data is synthetic and small, so the project focuses on pipeline design rather than scale.
* Payments and account statuses are generated independently: `CANCELED` accounts still have all 6 monthly payments, and payments are not tied to account creation dates. The "revenue at risk" figure therefore demonstrates the analysis rather than a real churn effect.
* Deduplication is handled in SQL. A cleaner fix is to write Glue output in `overwrite` mode or to partition it by run date, so duplicates never appear.
* The infrastructure was created manually. It could be defined as code (Terraform / CloudFormation) for reproducible deployment.
* Athena results are exported to CSV by hand. Power BI could connect directly to Athena (ODBC) or the process could be scheduled with Glue workflows / EventBridge.
* The `sessions` and `playback_events` tables are not yet used in the dashboard. They could support engagement and churn analysis.

---

## Author

Filip Szewczyk – [LinkedIn](https://www.linkedin.com/in/fszewczyk/) | [GitHub](https://github.com/Kypren)
