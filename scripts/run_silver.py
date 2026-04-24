import os
import yaml
import sys

# Ensure local imports work correctly when running as a script
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from data_processing.silver_transformer import SilverTransformer
from data_ingestion.logger import logger

def load_config(config_path: str) -> dict:
    with open(config_path, 'r') as file:
        return yaml.safe_load(file)

def main():
    logger.info("Starting Silver Layer Data Processing...")
    
    # Load Configuration
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.yaml')
    config = load_config(config_path)
    
    # Initialize Transformer and Run
    transformer = SilverTransformer(config=config)
    transformer.process_bronze_to_silver()
    
    logger.info("Silver Layer Data Processing completed successfully.")

if __name__ == "__main__":
    main()
