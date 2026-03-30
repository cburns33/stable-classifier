"""
Configuration settings for the stable-classifier project.
"""

import os
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class APIConfig:
    """API endpoints and rate limiting settings."""
    nominatim_url: str = "https://nominatim.openstreetmap.org/search"
    overpass_url: str = "https://overpass-api.de/api/interpreter"
    geocode_url: str = "https://maps.googleapis.com/maps/api/geocode/json"
    places_url: str = "https://maps.googleapis.com/maps/api/place/details/json"
    nearby_url: str = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    textsearch_url: str = "https://maps.googleapis.com/maps/api/place/textsearch/json"
    
    # Rate limiting (seconds between requests)
    nominatim_delay: float = 1.0
    google_delay: float = 0.05
    overpass_timeout: int = 120
    request_timeout: int = 15
    
    # Retry settings
    max_retries: int = 3
    retry_delay: float = 1.0


@dataclass
class ClassificationConfig:
    """Scoring thresholds and classification parameters."""
    # Scoring thresholds
    positive_threshold: int = 0
    max_confidence: int = 100
    
    # Search parameters
    nearby_radius: int = 100  # meters
    textsearch_radius: int = 200  # meters
    max_nearby_results: int = 40
    max_textsearch_results: int = 5
    
    # Batch processing
    max_workers: int = 5
    batch_delay: float = 0.2


@dataclass
class DataSourceConfig:
    """OSM tag filters for retail properties."""
    retail_tag_filters: List[Tuple[str, str]] = None
    
    def __post_init__(self):
        if self.retail_tag_filters is None:
            self.retail_tag_filters = [
                ("shop", "mall"),
                ("shop", "strip_mall"),
                ("shop", "shopping_centre"),
                ("landuse", "retail"),
                ("building", "retail"),
                ("amenity", "marketplace"),
                ("leisure", "shopping_centre"),
            ]


@dataclass
class AppConfig:
    """Main application configuration."""
    # File paths
    default_input_file: str = "addresses.csv"
    default_output_file: str = "results.csv"
    default_sourced_output: str = "sourced_addresses.csv"
    
    # Deduplication settings
    coord_precision: int = 4  # decimal places for fuzzy matching
    duplicate_distance_threshold: float = 0.0001  # degrees (~11 meters)
    
    # User agent for API requests
    user_agent: str = "stable-classifier/1.0"
    
    # Sub-configs
    api: APIConfig = None
    classification: ClassificationConfig = None
    data_source: DataSourceConfig = None
    
    def __post_init__(self):
        if self.api is None:
            self.api = APIConfig()
        if self.classification is None:
            self.classification = ClassificationConfig()
        if self.data_source is None:
            self.data_source = DataSourceConfig()


def get_config() -> AppConfig:
    """Load configuration from environment variables and defaults."""
    config = AppConfig()
    
    # Override with environment variables if present
    if os.getenv("GOOGLE_PLACES_API_KEY"):
        config.api.google_api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    
    if os.getenv("MAX_WORKERS"):
        config.classification.max_workers = int(os.getenv("MAX_WORKERS"))
    
    if os.getenv("REQUEST_TIMEOUT"):
        config.api.request_timeout = int(os.getenv("REQUEST_TIMEOUT"))
    
    return config


# Global config instance
config = get_config()
