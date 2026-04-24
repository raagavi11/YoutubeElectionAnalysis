# YouTube Election Analytics Data Platform

## Overview
This project is a production-ready data engineering pipeline designed to ingest, process, and analyze YouTube data concerning the Tamil Nadu elections. The goal is to predict the political party with the most momentum (e.g., DMK, AIADMK, BJP, NTK) based on video engagement metrics (views, likes, comments).

The pipeline uses a **Medallion Architecture**:
- **Bronze Layer**: Raw JSON data ingested from the YouTube Data API v3.
- **Silver Layer**: Cleaned, deduplicated, and validated data stored as Parquet files.
- **Gold Layer**: Business-level aggregations predicting the winning party, stored as CSV.

## Project Structure
```
d:\Youtube_Election\
├── config/
│   └── config.yaml          # Pipeline configuration (keywords, limits, paths)
├── data/                    # Data storage (ignored in version control)
│   ├── bronze/              # Raw JSON responses
│   ├── silver/              # Cleaned Parquet files
│   └── gold/                # Final business CSVs and mapped Parquet data
├── data_ingestion/          # Bronze Layer Logic
│   ├── youtube_client.py    # API client with exponential backoff
│   ├── extractor.py         # Batch extraction and pagination logic
│   └── logger.py            # Production logging
├── data_processing/         # Silver & Gold Layer Logic
│   ├── silver_transformer.py# JSON -> Parquet, Validation, Deduplication
│   └── gold_aggregator.py   # Business logic & Election prediction
├── docs/
│   └── README.md            # This documentation
├── logs/                    # Execution logs
├── scripts/
│   ├── run_bronze.py        # Execute Bronze layer
│   ├── run_silver.py        # Execute Silver layer
│   └── run_gold.py          # Execute Gold layer
├── .env                     # Contains YOUTUBE_API_KEY
└── requirements.txt         # Dependencies
```

## Setup & Installation
1. Clone this repository.
2. Create a virtual environment and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Open the `.env` file and replace `REPLACE_ME` with your actual YouTube Data API Key.
4. Review the `config/config.yaml` to ensure the keywords and extraction limits match your needs.

## Execution
Run the pipeline in order:

**1. Bronze Layer (Ingestion)**
```bash
python scripts/run_bronze.py
```
*Note: This handles rate limiting using exponential backoff and tracks extraction with audit columns.*

**2. Silver Layer (Transformation)**
```bash
python scripts/run_silver.py
```
*Note: This flattens the JSON, drops nulls, deduplicates based on `video_id`, and saves to Parquet.*

**3. Gold Layer (Business Aggregation)**
```bash
python scripts/run_gold.py
```
*Note: This maps videos to political parties, calculates a "Momentum Score" based on weighted engagement, and generates the final election prediction CSV report.*
