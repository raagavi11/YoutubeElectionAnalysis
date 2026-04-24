import os
import yaml
from dotenv import load_dotenv

# Ensure local imports work correctly when running as a script
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from data_ingestion.youtube_client import YouTubeClient
from data_ingestion.extractor import YouTubeExtractor
from data_ingestion.logger import logger

def load_config(config_path: str) -> dict:
    with open(config_path, 'r') as file:
        return yaml.safe_load(file)

def main():
    logger.info("Starting Bronze Layer Data Ingestion...")
    
    # 1. Load Environment Variables
    load_dotenv()
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key or api_key == "YOUR_API_KEY_HERE" or api_key == "REPLACE_ME":
        logger.error("YOUTUBE_API_KEY not found or is default in .env file. Please update it.")
        return

    # 2. Load Configuration
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.yaml')
    config = load_config(config_path)
    
    # 3. Initialize API Client
    client = YouTubeClient(api_key=api_key)
    
    # 4. Initialize Extractor and Run
    extractor = YouTubeExtractor(client=client, config=config)
    extractor.extract_and_save()
    
    logger.info("Bronze Layer Data Ingestion completed successfully.")

if __name__ == "__main__":
    main()
