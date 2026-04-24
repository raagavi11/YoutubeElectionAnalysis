import os
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List
from .youtube_client import YouTubeClient
from .logger import logger

class YouTubeExtractor:
    def __init__(self, client: YouTubeClient, config: Dict[str, Any]):
        self.client = client
        self.config = config
        self.batch_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.output_dir = self.config['extraction']['output_dir']
        os.makedirs(self.output_dir, exist_ok=True)

    def extract_and_save(self):
        """
        Extracts data for all parties defined in config and saves in batches to JSON.
        Ensures exactly target_videos_per_party are ingested per party.
        Fetches top comments for each video.
        """
        parties = self.config['youtube_api'].get('parties', {})
        if not parties:
            logger.error("No parties defined in configuration.")
            return

        target_per_party = self.config['youtube_api'].get('target_videos_per_party', 100)
        max_results = self.config['youtube_api']['max_results_per_page']
        region = self.config['youtube_api']['region_code']
        language = self.config['youtube_api']['language']
        batch_size = self.config['extraction']['batch_size']

        logger.info(f"Starting extraction batch: {self.batch_id}")

        for party, keywords in parties.items():
            logger.info(f"Extracting data for party: '{party}' (Target: {target_per_party})")
            party_video_count = 0
            seen_videos = set()
            buffer: List[Dict[str, Any]] = []
            
            for keyword in keywords:
                if party_video_count >= target_per_party:
                    break
                
                logger.info(f"  Searching keyword: '{keyword}'")
                page_token = None
                
                while party_video_count < target_per_party:
                    # Determine how many more videos we need to hit the exact target
                    remaining = target_per_party - party_video_count
                    fetch_count = min(max_results, remaining)
                    if fetch_count <= 0:
                        break

                    response = self.client.search_videos(
                        query=keyword,
                        max_results=50, # Always fetch 50 to maximize chance of new videos
                        page_token=page_token,
                        region_code=region,
                        language=language
                    )
                    
                    if not response or 'items' not in response:
                        logger.warning(f"Empty or invalid response for keyword '{keyword}'.")
                        break
                        
                    items = response.get('items', [])
                    if not items:
                        break
                    
                    # Filter items for new videos and respect the remaining count
                    new_items = []
                    for item in items:
                        if item['id'].get('kind') == 'youtube#video':
                            vid = item['id'].get('videoId')
                            if vid and vid not in seen_videos:
                                new_items.append(item)
                                seen_videos.add(vid)
                                if len(new_items) == remaining:
                                    break
                    
                    if not new_items:
                        page_token = response.get('nextPageToken')
                        if not page_token:
                            break
                        continue

                    # Get stats for the new videos
                    video_ids = [item['id']['videoId'] for item in new_items]
                    stats_response = self.client.get_video_stats(video_ids)
                    stats_items = {item['id']: item for item in stats_response.get('items', [])}

                    ingestion_timestamp = datetime.utcnow().isoformat()
                    
                    for item in new_items:
                        video_id = item['id']['videoId']
                        
                        # Fetch comments
                        comments_response = self.client.get_video_comments(video_id, max_results=50)
                        comments = []
                        if 'items' in comments_response:
                            for c in comments_response['items']:
                                try:
                                    text = c['snippet']['topLevelComment']['snippet']['textDisplay']
                                    comments.append(text)
                                except KeyError:
                                    continue
                        
                        record = {
                            "video_id": video_id,
                            "search_keyword": keyword,
                            "associated_party": party,
                            "snippet": item.get('snippet', {}),
                            "statistics": stats_items.get(video_id, {}).get('statistics', {}),
                            "comments": comments,
                            "ingestion_timestamp": ingestion_timestamp,
                            "source_system": "youtube_api",
                            "api_endpoint": "search.list/videos.list/commentThreads.list",
                            "extraction_batch_id": self.batch_id,
                            "record_id": str(uuid.uuid4())
                        }
                        buffer.append(record)
                        party_video_count += 1
                        
                        # Save batch to disk
                        if len(buffer) >= batch_size:
                            self._save_to_json(buffer, party, party_video_count)
                            buffer.clear()
                    
                    page_token = response.get('nextPageToken')
                    if not page_token or party_video_count >= target_per_party:
                        break
            
            # Flush remaining items in buffer for this party
            if buffer:
                self._save_to_json(buffer, party, party_video_count)
                buffer.clear()
                
            logger.info(f"Finished extracting {party_video_count} videos for {party}")

        logger.info(f"Completed extraction batch: {self.batch_id}")

    def _save_to_json(self, data: List[Dict[str, Any]], prefix: str, chunk_index: int):
        safe_prefix = prefix.replace(" ", "_").lower()
        filename = f"bronze_{safe_prefix}_{self.batch_id}_chunk{chunk_index}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        logger.info(f"Saved {len(data)} records to {filepath}")
