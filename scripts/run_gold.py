import os
import yaml
import sys

# Ensure local imports work correctly when running as a script
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from data_processing.gold_aggregator import GoldAggregator
from data_processing.sentiment_analyzer import SentimentAnalyzer
from data_ingestion.logger import logger

def load_config(config_path: str) -> dict:
    with open(config_path, 'r') as file:
        return yaml.safe_load(file)

def main():
    logger.info("Starting Gold Layer Data Aggregation...")
    
    # Load Configuration
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.yaml')
    config = load_config(config_path)
    
    # Initialize Aggregator and Run
    aggregator = GoldAggregator(config=config)
    aggregator.process_silver_to_gold()
    
    # Run AI Sentiment Analysis
    analyzer = SentimentAnalyzer(config=config)
    analyzer.run_analysis()
    
    logger.info("Gold Layer Data Processing completed successfully.")

if __name__ == "__main__":
    main()
