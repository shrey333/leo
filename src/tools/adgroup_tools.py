"""Ad Group management tools for Google Ads API."""

from typing import Optional, Type
from pydantic import BaseModel, Field
from .base_tool import GoogleAdsBaseTool, GoogleAdsToolInput


class CreateAdGroupInput(GoogleAdsToolInput):
    """Input for creating an ad group."""
    campaign_id: str = Field(description="ID of the campaign to create the ad group in")
    name: str = Field(description="Name of the ad group")
    cpc_bid_micros: int = Field(description="CPC bid in micros (e.g., 2000000 for $2.00)")
    status: str = Field(default="PAUSED", description="Initial ad group status (PAUSED, ENABLED)")


class CreateAdGroupTool(GoogleAdsBaseTool):
    """Tool to create a new ad group."""
    
    name: str = "create_ad_group"
    description: str = "Create a new ad group within a campaign"
    args_schema: Type[BaseModel] = CreateAdGroupInput
    
    def execute(self, campaign_id: str, name: str, cpc_bid_micros: int, status: str = "PAUSED") -> str:
        """Create a new ad group."""
        
        try:
            ad_group_service = self._get_service("AdGroupService")
            ad_group_operation = self._get_type("AdGroupOperation")
            
            ad_group = ad_group_operation.create
            ad_group.name = name
            ad_group.campaign = self._get_resource_name("campaigns", campaign_id)
            ad_group.cpc_bid_micros = cpc_bid_micros
            
            # Set status
            if status.upper() == "ENABLED":
                ad_group.status = self.ads_client.enums.AdGroupStatusEnum.ENABLED
            else:
                ad_group.status = self.ads_client.enums.AdGroupStatusEnum.PAUSED
            
            # Set ad group type (most common is SEARCH_STANDARD)
            ad_group.type_ = self.ads_client.enums.AdGroupTypeEnum.SEARCH_STANDARD
            
            response = ad_group_service.mutate_ad_groups(
                customer_id=self.customer_id,
                operations=[ad_group_operation]
            )
            
            ad_group_resource_name = response.results[0].resource_name
            ad_group_id = self._extract_id_from_resource_name(ad_group_resource_name)
            
            return f"Successfully created ad group '{name}' with ID {ad_group_id} in campaign {campaign_id}"
            
        except Exception as e:
            return f"Failed to create ad group: {str(e)}"


class ListAdGroupsInput(GoogleAdsToolInput):
    """Input for listing ad groups."""
    campaign_id: Optional[str] = Field(default=None, description="Filter by campaign ID (optional)")
    name_filter: Optional[str] = Field(default=None, description="Filter by ad group name (optional)")
    status_filter: Optional[str] = Field(default=None, description="Filter by status (optional)")
    limit: int = Field(default=50, description="Maximum number of ad groups to return")


class ListAdGroupsTool(GoogleAdsBaseTool):
    """Tool to list ad groups."""
    
    name: str = "list_ad_groups"
    description: str = "List ad groups with optional filtering"
    args_schema: Type[BaseModel] = ListAdGroupsInput
    
    def execute(self, campaign_id: Optional[str] = None, name_filter: Optional[str] = None, 
                status_filter: Optional[str] = None, limit: int = 50) -> str:
        """List ad groups with optional filtering."""
        
        query = """
            SELECT 
                ad_group.id,
                ad_group.name,
                ad_group.status,
                ad_group.type,
                ad_group.cpc_bid_micros,
                campaign.id,
                campaign.name,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros
            FROM ad_group
        """
        
        where_conditions = []
        if campaign_id:
            where_conditions.append(f"campaign.id = {campaign_id}")
        if name_filter:
            where_conditions.append(f"ad_group.name CONTAINS_IGNORE_CASE '{name_filter}'")
        if status_filter:
            where_conditions.append(f"ad_group.status = {status_filter.upper()}")
        
        if where_conditions:
            query += " WHERE " + " AND ".join(where_conditions)
        
        query += f" LIMIT {limit}"
        
        try:
            search_service = self._get_service("GoogleAdsService")
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            ad_groups = []
            for row in response:
                ad_group_info = {
                    "id": row.ad_group.id,
                    "name": row.ad_group.name,
                    "status": row.ad_group.status.name,
                    "type": row.ad_group.type_.name,
                    "cpc_bid_micros": row.ad_group.cpc_bid_micros,
                    "campaign_id": row.campaign.id,
                    "campaign_name": row.campaign.name,
                    "impressions": row.metrics.impressions,
                    "clicks": row.metrics.clicks,
                    "cost_micros": row.metrics.cost_micros
                }
                ad_groups.append(ad_group_info)
            
            if not ad_groups:
                return "No ad groups found matching the specified criteria."
            
            result = f"Found {len(ad_groups)} ad groups:\n\n"
            for ag in ad_groups:
                cpc_bid = ag["cpc_bid_micros"] / 1_000_000 if ag["cpc_bid_micros"] else 0
                cost = ag["cost_micros"] / 1_000_000
                result += f"• {ag['name']} (ID: {ag['id']})\n"
                result += f"  Campaign: {ag['campaign_name']} (ID: {ag['campaign_id']})\n"
                result += f"  Status: {ag['status']}, Type: {ag['type']}\n"
                result += f"  CPC Bid: ${cpc_bid:.2f}, Cost: ${cost:.2f}\n"
                result += f"  Impressions: {ag['impressions']}, Clicks: {ag['clicks']}\n\n"
            
            return result
            
        except Exception as e:
            return f"Failed to list ad groups: {str(e)}"


class UpdateAdGroupInput(GoogleAdsToolInput):
    """Input for updating an ad group."""
    ad_group_id: str = Field(description="ID of the ad group to update")
    name: Optional[str] = Field(default=None, description="New ad group name")
    status: Optional[str] = Field(default=None, description="New status (ENABLED, PAUSED)")
    cpc_bid_micros: Optional[int] = Field(default=None, description="New CPC bid in micros")


class UpdateAdGroupTool(GoogleAdsBaseTool):
    """Tool to update an ad group."""
    
    name: str = "update_ad_group"
    description: str = "Update an ad group's name, status, or CPC bid"
    args_schema: Type[BaseModel] = UpdateAdGroupInput
    
    def execute(self, ad_group_id: str, name: Optional[str] = None, 
                status: Optional[str] = None, cpc_bid_micros: Optional[int] = None) -> str:
        """Update an ad group."""
        
        try:
            ad_group_service = self._get_service("AdGroupService")
            ad_group_operation = self._get_type("AdGroupOperation")
            
            ad_group = ad_group_operation.update
            ad_group.resource_name = self._get_resource_name("adGroups", ad_group_id)
            
            update_mask_paths = []
            
            if name:
                ad_group.name = name
                update_mask_paths.append("name")
            
            if status:
                if status.upper() == "ENABLED":
                    ad_group.status = self.ads_client.enums.AdGroupStatusEnum.ENABLED
                elif status.upper() == "PAUSED":
                    ad_group.status = self.ads_client.enums.AdGroupStatusEnum.PAUSED
                else:
                    return f"Invalid status: {status}. Must be ENABLED or PAUSED"
                update_mask_paths.append("status")
            
            if cpc_bid_micros is not None:
                ad_group.cpc_bid_micros = cpc_bid_micros
                update_mask_paths.append("cpc_bid_micros")
            
            if not update_mask_paths:
                return "No updates specified. Please provide name, status, or cpc_bid_micros."
            
            ad_group_operation.update_mask.paths.extend(update_mask_paths)
            
            response = ad_group_service.mutate_ad_groups(
                customer_id=self.customer_id,
                operations=[ad_group_operation]
            )
            
            return f"Successfully updated ad group {ad_group_id}"
            
        except Exception as e:
            return f"Failed to update ad group: {str(e)}"


class PauseAdGroupInput(GoogleAdsToolInput):
    """Input for pausing an ad group."""
    ad_group_id: str = Field(description="ID of the ad group to pause")


class PauseAdGroupTool(GoogleAdsBaseTool):
    """Tool to pause an ad group."""
    
    name: str = "pause_ad_group"
    description: str = "Pause an ad group"
    args_schema: Type[BaseModel] = PauseAdGroupInput
    
    def execute(self, ad_group_id: str) -> str:
        """Pause an ad group."""
        return self._update_ad_group_status(ad_group_id, "PAUSED")


class EnableAdGroupInput(GoogleAdsToolInput):
    """Input for enabling an ad group."""
    ad_group_id: str = Field(description="ID of the ad group to enable")


class EnableAdGroupTool(GoogleAdsBaseTool):
    """Tool to enable an ad group."""
    
    name: str = "enable_ad_group"
    description: str = "Enable an ad group"
    args_schema: Type[BaseModel] = EnableAdGroupInput
    
    def execute(self, ad_group_id: str) -> str:
        """Enable an ad group."""
        return self._update_ad_group_status(ad_group_id, "ENABLED")
    
    def _update_ad_group_status(self, ad_group_id: str, status: str) -> str:
        """Helper method to update ad group status."""
        try:
            ad_group_service = self._get_service("AdGroupService")
            ad_group_operation = self._get_type("AdGroupOperation")
            
            ad_group = ad_group_operation.update
            ad_group.resource_name = self._get_resource_name("adGroups", ad_group_id)
            
            if status == "ENABLED":
                ad_group.status = self.ads_client.enums.AdGroupStatusEnum.ENABLED
            else:
                ad_group.status = self.ads_client.enums.AdGroupStatusEnum.PAUSED
            
            ad_group_operation.update_mask.paths.append("status")
            
            response = ad_group_service.mutate_ad_groups(
                customer_id=self.customer_id,
                operations=[ad_group_operation]
            )
            
            return f"Successfully {status.lower()} ad group {ad_group_id}"
            
        except Exception as e:
            return f"Failed to {status.lower()} ad group: {str(e)}"


# Add the helper method to PauseAdGroupTool as well
PauseAdGroupTool._update_ad_group_status = EnableAdGroupTool._update_ad_group_status
