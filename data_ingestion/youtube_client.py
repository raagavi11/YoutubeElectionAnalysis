import os
import time
import random
from typing import Dict, Any, Optional
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from .logger import logger

class YouTubeClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.youtube = build('youtube', 'v3', developerKey=self.api_key)
        
    def search_videos(self, query: str, max_results: int = 50, page_token: Optional[str] = None, region_code: str = 'IN', language: str = 'ta') -> Dict[str, Any]:
        """
        Search for videos with exponential backoff for rate limiting and errors.
        """
        request = self.youtube.search().list(
            q=query,
            part="id,snippet",
            maxResults=max_results,
            pageToken=page_token,
            type="video",
            regionCode=region_code,
            relevanceLanguage=language,
            order="date"
        )
        return self._execute_with_backoff(request, endpoint="search.list")

    def get_video_stats(self, video_ids: list) -> Dict[str, Any]:
        """
        Get statistics for a list of video IDs (up to 50).
        """
        request = self.youtube.videos().list(
            part="statistics,snippet,contentDetails",
            id=",".join(video_ids)
        )
        return self._execute_with_backoff(request, endpoint="videos.list")

    def get_video_comments(self, video_id: str, max_results: int = 50) -> Dict[str, Any]:
        """
        Get top comments for a given video ID.
        """
        request = self.youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=max_results,
            order="relevance",
            textFormat="plainText"
        )
        try:
            return self._execute_with_backoff(request, endpoint="commentThreads.list")
        except HttpError as e:
            if e.resp.status in [403, 404]: # Comments disabled or video private
                return {}
            raise e
        
    def _execute_with_backoff(self, request, endpoint: str, max_retries: int = 5) -> Dict[str, Any]:
        """
        Executes a YouTube API request with exponential backoff.
        Handles quota limits (403), server errors (500), etc.
        """
        retry_count = 0
        backoff_time = 1  # start with 1 second

        while retry_count <= max_retries:
            try:
                logger.info(f"API request started: {endpoint}")
                response = request.execute()
                logger.info(f"API request completed: {endpoint}")
                return response
                
            except HttpError as e:
                status_code = e.resp.status
                logger.error(f"HTTPError {status_code} occurred on {endpoint}: {e}")
                
                # 403 Forbidden (Quota Exceeded or similar) or 500+ (Server Errors)
                if status_code in [403, 500, 502, 503, 504]:
                    if status_code == 403 and 'commentsDisabled' in str(e):
                        raise e
                        
                    if retry_count == max_retries:
                        logger.critical(f"Max retries reached for {endpoint}. Failing.")
                        raise e
                    
                    # Exponential backoff with jitter
                    sleep_time = backoff_time + random.uniform(0, 1)
                    logger.warning(f"Rate limit or server error. Retrying in {sleep_time:.2f} seconds...")
                    time.sleep(sleep_time)
                    
                    retry_count += 1
                    backoff_time *= 2  # Exponentially increase sleep time
                else:
                    # For 400 Bad Request or 404 Not Found, don't retry
                    raise e
            except Exception as e:
                logger.error(f"Unexpected error occurred on {endpoint}: {e}")
                raise e
        
        return {}
