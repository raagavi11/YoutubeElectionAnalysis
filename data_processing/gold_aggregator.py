import os
import glob
import pandas as pd
from typing import Dict, Any
from data_ingestion.logger import logger

class GoldAggregator:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.silver_dir = self.config['processing']['silver_dir']
        self.gold_dir = self.config['processing']['gold_dir']
        os.makedirs(self.gold_dir, exist_ok=True)

        self.party_mapping = {
            'DMK': ['dmk', 'stalin', 'udhayanidhi', 'dravida munnetra kazhagam'],
            'AIADMK': ['aiadmk', 'eps', 'edappadi', 'all india anna dravida munnetra kazhagam'],
            'BJP': ['bjp', 'annamalai', 'bharatiya janata party', 'modi tamil nadu'],
            'NTK': ['ntk', 'seeman', 'naam tamilar katchi'],
            'TVK': ['tvk', 'vijay', 'tamilaga vettri kazhagam', 'thalapathy vijay']
        }

    def _determine_party(self, row) -> str:
        """
        Derives the associated political party based on search keyword and title.
        """
        text_to_search = str(row['search_keyword']).lower() + " " + str(row['title']).lower()
        
        for party, keywords in self.party_mapping.items():
            for kw in keywords:
                if kw in text_to_search:
                    return party
        return 'Other/Neutral'

    def process_silver_to_gold(self):
        """
        Reads Silver Parquet data, aggregates metrics by political party,
        calculates a Momentum Score, and saves the business output.
        """
        logger.info("Starting Gold aggregation...")
        
        silver_files = glob.glob(os.path.join(self.silver_dir, "*.parquet"))
        if not silver_files:
            logger.warning("No Parquet files found in the silver layer.")
            return

        df_list = []
        for file in silver_files:
            try:
                df_list.append(pd.read_parquet(file))
            except Exception as e:
                logger.error(f"Failed to read Parquet file {file}: {e}")

        if not df_list:
            logger.warning("No valid data loaded from Silver layer.")
            return

        df = pd.concat(df_list, ignore_index=True)
        
        # Deduplicate again in case multiple silver batches contained the same video_id
        df = df.drop_duplicates(subset=['video_id'], keep='first')

        # 1. Map to Political Party directly from ingestion
        if 'associated_party' in df.columns:
            df['political_party'] = df['associated_party']
        else:
            df['political_party'] = df.apply(self._determine_party, axis=1)

        # 2. Filter out "Other/Neutral" if we only want strict party prediction
        party_df = df[df['political_party'] != 'Other/Neutral']

        if party_df.empty:
            logger.warning("No data could be mapped to specific political parties.")
            party_df = df # Fallback to show at least something

        # 3. Aggregate Metrics
        aggregated = party_df.groupby('political_party').agg(
            total_videos=('video_id', 'count'),
            total_views=('view_count', 'sum'),
            total_likes=('like_count', 'sum'),
            total_comments=('comment_count', 'sum')
        ).reset_index()

        # Calculate Averages (to normalize for video volume bias)
        aggregated['avg_views_per_video'] = (aggregated['total_views'] / aggregated['total_videos']).round(0).astype(int)
        aggregated['avg_likes_per_video'] = (aggregated['total_likes'] / aggregated['total_videos']).round(0).astype(int)
        aggregated['avg_comments_per_video'] = (aggregated['total_comments'] / aggregated['total_videos']).round(0).astype(int)

        # 4. Calculate Business Logic: "Momentum Score"
        aggregated['total_momentum_score'] = (
            (aggregated['total_views'] * 1) + 
            (aggregated['total_likes'] * 5) + 
            (aggregated['total_comments'] * 10)
        )
        
        # Average Momentum Per Video (True Engagement Rate)
        aggregated['avg_momentum_per_video'] = (
            (aggregated['avg_views_per_video'] * 1) + 
            (aggregated['avg_likes_per_video'] * 5) + 
            (aggregated['avg_comments_per_video'] * 10)
        )

        # 5. Predict Winner (Rank by Average Momentum to avoid volume bias)
        aggregated = aggregated.sort_values(by='avg_momentum_per_video', ascending=False)
        aggregated['predicted_rank'] = aggregated['avg_momentum_per_video'].rank(ascending=False).astype(int)

        # 6. Save Final Output (Gold Layer)
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save as CSV for business users
        csv_output = os.path.join(self.gold_dir, f"election_prediction_{timestamp}.csv")
        aggregated.to_csv(csv_output, index=False)
        
        # Save detailed mapped data as Parquet for further ML modeling
        parquet_output = os.path.join(self.gold_dir, f"video_party_mapping_{timestamp}.parquet")
        party_df.to_parquet(parquet_output, index=False)

        logger.info(f"Gold Aggregation Complete! Predicted Winner: {aggregated.iloc[0]['political_party']}")
        logger.info(f"Saved business report to {csv_output}")
        logger.info(f"Saved detailed mapped data to {parquet_output}")

