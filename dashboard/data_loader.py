import os
import pandas as pd
from pathlib import Path

def get_latest_file(directory: str, extension: str) -> str:
    """Find the most recently created file in a directory with a specific extension."""
    files = list(Path(directory).glob(f"*{extension}"))
    if not files:
        return None
    latest_file = max(files, key=os.path.getctime)
    return str(latest_file)

def load_gold_data():
    """Load the latest gold data files for the dashboard."""
    gold_dir = "data/gold"
    
    if not os.path.exists(gold_dir):
        return None, None, None
        
    latest_prediction_file = get_latest_file(gold_dir, ".csv")
    latest_mapping_file = get_latest_file(gold_dir, ".parquet")
    latest_sentiment_report = get_latest_file(gold_dir, ".md")
    
    prediction_df = None
    mapping_df = None
    sentiment_report = None
    
    if latest_prediction_file:
        prediction_df = pd.read_csv(latest_prediction_file)
        
    if latest_mapping_file:
        mapping_df = pd.read_parquet(latest_mapping_file)
        
    if latest_sentiment_report:
        with open(latest_sentiment_report, 'r', encoding='utf-8') as f:
            sentiment_report = f.read()
        
    return prediction_df, mapping_df, sentiment_report
