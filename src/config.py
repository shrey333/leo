"""Configuration management for Google Ads Agent."""

from dataclasses import dataclass
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


@dataclass
class Config:
    """Configuration settings for the Google Ads Agent."""
    
    # Google Ads API Configuration
    google_ads_developer_token: str = ""
    google_ads_customer_id: str = ""
    client_id: str = ""
    client_secret: str = ""
    google_refresh_token: str = ""
    
    # AI Configuration
    google_ai_api_key: str = ""
    openai_api_key: str = ""
    
    # Optional Configuration
    environment: str = "development"
    login_customer_id: Optional[str] = None
    
    def __post_init__(self):
        """Load configuration from environment variables and validate."""
        
        # Load from environment variables if not already set
        if not self.google_ads_developer_token:
            self.google_ads_developer_token = os.getenv('GOOGLE_ADS_DEVELOPER_TOKEN', '')
        if not self.google_ads_customer_id:
            self.google_ads_customer_id = os.getenv('GOOGLE_ADS_CUSTOMER_ID', '')
        if not self.client_id:
            self.client_id = os.getenv('CLIENT_ID', '')
        if not self.client_secret:
            self.client_secret = os.getenv('CLIENT_SECRET', '')
        if not self.google_refresh_token:
            self.google_refresh_token = os.getenv('GOOGLE_REFRESH_TOKEN', '')
        if not self.google_ai_api_key:
            self.google_ai_api_key = os.getenv('GOOGLE_AI_API_KEY', '')
        if not self.openai_api_key:
            self.openai_api_key = os.getenv('OPENAI_API_KEY', '')
        if not self.environment:
            self.environment = os.getenv('ENVIRONMENT', 'development')
        if not self.login_customer_id:
            self.login_customer_id = os.getenv('GOOGLE_ADS_LOGIN_CUSTOMER_ID')
        
        # Validate required configurations
        required_fields = [
            'google_ads_developer_token',
            'google_ads_customer_id', 
            'client_id',
            'client_secret',
            'google_refresh_token',
            'openai_api_key'  # Changed from google_ai_api_key to openai_api_key
        ]
        
        for field in required_fields:
            if not getattr(self, field):
                raise ValueError(f"Required configuration field '{field}' is missing or empty")


def load_config() -> Config:
    """Load configuration from environment variables."""
    load_dotenv()
    
    return Config(
        google_ads_developer_token=os.getenv("GOOGLE_ADS_DEVELOPER_TOKEN", ""),
        google_ads_customer_id=os.getenv("GOOGLE_ADS_CUSTOMER_ID", ""),
        client_id=os.getenv("GOOGLE_ADS_CLIENT_ID", ""),
        client_secret=os.getenv("GOOGLE_ADS_CLIENT_SECRET", ""),
        google_refresh_token=os.getenv("GOOGLE_ADS_REFRESH_TOKEN", ""),
        google_ai_api_key=os.getenv("GOOGLE_AI_API_KEY", ""),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        environment=os.getenv("ENVIRONMENT", "development"),
        login_customer_id=os.getenv("LOGIN_CUSTOMER_ID")
    )


def create_google_ads_yaml_config(config: Config, output_path: str) -> str:
    """Create a google-ads.yaml configuration file from Config object."""
    yaml_content = f"""# Google Ads API Configuration
developer_token: {config.google_ads_developer_token}
client_id: {config.client_id}
client_secret: {config.client_secret}
refresh_token: {config.google_refresh_token}

# Optional configurations
use_proto_plus: True
"""
    
    if config.login_customer_id:
        yaml_content += f"login_customer_id: {config.login_customer_id}\n"
    
    with open(output_path, 'w') as f:
        f.write(yaml_content)
    
    return output_path
