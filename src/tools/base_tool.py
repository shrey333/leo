"""Base tool class for Google Ads operations."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Type
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun, AsyncCallbackManagerForToolRun
from pydantic import BaseModel, Field, ConfigDict, PrivateAttr
from google.ads.googleads.client import GoogleAdsClient


class GoogleAdsToolInput(BaseModel):
    """Base input model for Google Ads tools."""

    pass


class GoogleAdsBaseTool(BaseTool, ABC):
    """Base class for Google Ads API tools."""

    # Required BaseTool properties
    name: str = "google_ads_tool"
    description: str = "A Google Ads API tool"
    
    # Private attributes for Google Ads client and customer ID
    _ads_client: GoogleAdsClient = PrivateAttr()
    _customer_id: str = PrivateAttr()
    
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    def __init__(self, ads_client: GoogleAdsClient, customer_id: str, **kwargs):
        """Initialize the tool with Google Ads client and customer ID."""
        super().__init__(**kwargs)
        self._ads_client = ads_client
        self._customer_id = customer_id

    @property 
    def ads_client(self) -> GoogleAdsClient:
        """Get the Google Ads client."""
        return self._ads_client
    
    @property
    def customer_id(self) -> str:
        """Get the customer ID."""
        return self._customer_id

    def _run(self, run_manager: Optional[CallbackManagerForToolRun] = None, **kwargs) -> str:
        """Execute the tool operation with error handling."""
        try:
            return self.execute(**kwargs)
        except Exception as e:
            return f"Error executing {self.name}: {str(e)}"

    async def _arun(self, run_manager: Optional[AsyncCallbackManagerForToolRun] = None, **kwargs) -> str:
        """Async execution (not implemented for Google Ads API)."""
        return self._run(run_manager=run_manager.get_sync() if run_manager else None, **kwargs)

    @abstractmethod
    def execute(self, **kwargs) -> str:
        """Execute the specific Google Ads operation."""
        pass

    def _get_service(self, service_name: str):
        """Get a Google Ads API service."""
        return self.ads_client.get_service(service_name)

    def _get_type(self, type_name: str):
        """Get a Google Ads API type."""
        return self.ads_client.get_type(type_name)

    def _get_service_operation(self, operation_name: str):
        """Get a Google Ads API operation."""
        return self.ads_client.get_type(operation_name)

    def _get_enum_value(self, enum_name: str, value: str):
        """Get an enum value from Google Ads API."""
        enum_type = self.ads_client.enums
        return getattr(getattr(enum_type, enum_name), value)

    def _get_resource_name(self, resource_type: str, resource_id: str) -> str:
        """Get a properly formatted resource name."""
        # Handle proper resource name formatting for Google Ads API
        resource_mapping = {
            "campaigns": "campaigns",
            "campaign": "campaigns", 
            "adGroups": "adGroups",
            "ad_groups": "adGroups",
            "ad_group": "adGroups",
            "ad_group_ads": "adGroupAds",
            "ad_group_ad": "adGroupAds",
            "keywords": "adGroupCriteria",
            "keyword": "adGroupCriteria",
            "campaign_budget": "campaignBudgets",
            "campaign_budgets": "campaignBudgets",
            "budget": "campaignBudgets",
            "budgets": "campaignBudgets",
            "ads": "ads",
            "ad": "ads"
        }
        
        # Get the correct resource type
        correct_resource_type = resource_mapping.get(resource_type, resource_type)
        return f"customers/{self.customer_id}/{correct_resource_type}/{resource_id}"

    def _extract_id_from_resource_name(self, resource_name: str) -> str:
        """Extract ID from a Google Ads resource name."""
        return resource_name.split("/")[-1]

    pass
