import os
import glob
import json
import pandas as pd
from typing import Dict, Any
from data_ingestion.logger import logger

class SilverTransformer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.bronze_dir = self.config['extraction']['output_dir']
        self.silver_dir = self.config['processing']['silver_dir']
        os.makedirs(self.silver_dir, exist_ok=True)

    def process_bronze_to_silver(self):
        """
        Reads raw JSON files from Bronze, flattens, cleans, deduplicates, 
        and writes as Parquet to Silver layer.
        """
        logger.info("Starting Silver transformation...")
        
        # Read all JSON files in bronze directory
        json_files = glob.glob(os.path.join(self.bronze_dir, "*.json"))
        if not json_files:
            logger.warning("No JSON files found in the bronze layer.")
            return

        all_records = []
        for file in json_files:
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    all_records.extend(data)
            except Exception as e:
                logger.error(f"Failed to read file {file}: {e}")

        if not all_records:
            logger.warning("No valid records found.")
            return

        # Convert to Pandas DataFrame
        df = pd.json_normalize(all_records)
        
        # Data Quality Validations
        initial_count = len(df)
        
        # 1. Null check: Drop rows where video_id is null
        if 'video_id' in df.columns:
            df = df.dropna(subset=['video_id'])
        
        # 2. Deduplication using video_id as primary key
        # Keep the most recently ingested record if there are duplicates
        df = df.sort_values(by='ingestion_timestamp', ascending=False)
        df = df.drop_duplicates(subset=['video_id'], keep='first')
        
        # 3. Rename columns for clean schema (removing 'snippet.' and 'statistics.' prefixes)
        rename_mapping = {
            'snippet.publishedAt': 'published_at',
            'snippet.title': 'title',
            'snippet.description': 'description',
            'snippet.channelId': 'channel_id',
            'snippet.channelTitle': 'channel_title',
            'statistics.viewCount': 'view_count',
            'statistics.likeCount': 'like_count',
            'statistics.commentCount': 'comment_count'
        }
        df = df.rename(columns=rename_mapping)
        
        # Select only required columns (handling missing columns safely)
        expected_columns = [
            'video_id', 'search_keyword', 'associated_party', 'title', 'description', 'published_at',
            'channel_id', 'channel_title', 'view_count', 'like_count', 'comment_count',
            'comments', 'ingestion_timestamp', 'source_system', 'api_endpoint', 'extraction_batch_id', 'record_id'
        ]
        
        # Add missing columns with None to ensure schema consistency
        for col in expected_columns:
            if col not in df.columns:
                df[col] = None
                
        df = df[expected_columns]
        
        # 4. Format Check: Convert metrics to numeric (filling NaNs with 0)
        numeric_cols = ['view_count', 'like_count', 'comment_count']
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype('int64')
            
        # 5. Format Check: Convert timestamps to datetime objects
        df['published_at'] = pd.to_datetime(df['published_at'], errors='coerce')
        df['ingestion_timestamp'] = pd.to_datetime(df['ingestion_timestamp'], errors='coerce')
        
        # Range validation: Ensure likes >= 0
        df = df[df['like_count'] >= 0]
        
        final_count = len(df)
        logger.info(f"Processed records. Initial: {initial_count}, Final (deduped/cleaned): {final_count}")

        # Save to Parquet format (partitioned/named by batch or processing time)
        from datetime import datetime
        process_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = os.path.join(self.silver_dir, f"silver_videos_{process_id}.parquet")
        
        df.to_parquet(output_file, engine='pyarrow', index=False)
        logger.info(f"Successfully saved Silver data to {output_file}")
