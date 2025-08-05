"""Campaign management tools for Google Ads API."""

import json
from typing import Any, Dict, Optional, Type
from pydantic import BaseModel, Field
from .base_tool import GoogleAdsBaseTool, GoogleAdsToolInput


class CreateCampaignInput(GoogleAdsToolInput):
    """Input for creating a Google Ads campaign."""
    name: str = Field(description="Name of the campaign")
    campaign_type: str = Field(default="SEARCH", description="Type of campaign (SEARCH, DISPLAY, SHOPPING, VIDEO, PERFORMANCE_MAX)")
    budget_amount: float = Field(default=100.0, description="Daily budget amount in currency units")
    status: str = Field(default="PAUSED", description="Initial campaign status (PAUSED, ENABLED)")


class CreateCampaignTool(GoogleAdsBaseTool):
    """Tool to create a new Google Ads campaign."""
    
    name: str = "create_campaign"
    description: str = "Create a new Google Ads campaign with specified name, type, and budget"
    args_schema: Type[BaseModel] = CreateCampaignInput
    
    def execute(self, name: str, campaign_type: str = "SEARCH", budget_amount: float = 100.0, status: str = "PAUSED") -> str:
        """Create a new campaign with the specified parameters."""
        
        # First create a campaign budget
        budget_service = self._get_service("CampaignBudgetService")
        budget_operation = self._get_type("CampaignBudgetOperation")
        
        budget = budget_operation.create
        budget.name = f"{name} Budget"
        budget.amount_micros = int(budget_amount * 1_000_000)  # Convert to micros
        budget.delivery_method = self.ads_client.enums.BudgetDeliveryMethodEnum.STANDARD
        
        try:
            budget_response = budget_service.mutate_campaign_budgets(
                customer_id=self.customer_id, 
                operations=[budget_operation]
            )
            budget_resource_name = budget_response.results[0].resource_name
            
            # Now create the campaign
            campaign_service = self._get_service("CampaignService")
            campaign_operation = self._get_type("CampaignOperation")
            
            campaign = campaign_operation.create
            campaign.name = name
            campaign.campaign_budget = budget_resource_name
            
            # Set campaign type
            if campaign_type.upper() == "SEARCH":
                campaign.advertising_channel_type = self.ads_client.enums.AdvertisingChannelTypeEnum.SEARCH
            elif campaign_type.upper() == "DISPLAY":
                campaign.advertising_channel_type = self.ads_client.enums.AdvertisingChannelTypeEnum.DISPLAY
            elif campaign_type.upper() == "SHOPPING":
                campaign.advertising_channel_type = self.ads_client.enums.AdvertisingChannelTypeEnum.SHOPPING
            elif campaign_type.upper() == "VIDEO":
                campaign.advertising_channel_type = self.ads_client.enums.AdvertisingChannelTypeEnum.VIDEO
            elif campaign_type.upper() == "PERFORMANCE_MAX":
                campaign.advertising_channel_type = self.ads_client.enums.AdvertisingChannelTypeEnum.PERFORMANCE_MAX
            else:
                return f"Invalid campaign type: {campaign_type}. Must be one of: SEARCH, DISPLAY, SHOPPING, VIDEO, PERFORMANCE_MAX"
            
            # Set campaign status
            if status.upper() == "ENABLED":
                campaign.status = self.ads_client.enums.CampaignStatusEnum.ENABLED
            else:
                campaign.status = self.ads_client.enums.CampaignStatusEnum.PAUSED
            
            # Set bidding strategy - required field
            if campaign_type.upper() == "SEARCH":
                # Use manual CPC bidding for search campaigns
                campaign.manual_cpc = self.ads_client.get_type("ManualCpc")
            elif campaign_type.upper() == "DISPLAY":
                # Use maximize conversions for display campaigns
                campaign.maximize_conversions = self.ads_client.get_type("MaximizeConversions")
            elif campaign_type.upper() == "PERFORMANCE_MAX":
                # Use maximize conversions for Performance Max
                campaign.maximize_conversions = self.ads_client.get_type("MaximizeConversions")
            else:
                # Default to manual CPC for other campaign types
                campaign.manual_cpc = self.ads_client.get_type("ManualCpc")
            
            # Execute campaign creation
            campaign_response = campaign_service.mutate_campaigns(
                customer_id=self.customer_id,
                operations=[campaign_operation]
            )
            
            campaign_resource_name = campaign_response.results[0].resource_name
            campaign_id = self._extract_id_from_resource_name(campaign_resource_name)
            
            return f"Successfully created campaign '{name}' with ID {campaign_id}. Resource: {campaign_resource_name}"
            
        except Exception as e:
            return f"Failed to create campaign: {str(e)}"


class ListCampaignsInput(GoogleAdsToolInput):
    """Input for listing campaigns."""
    name_filter: Optional[str] = Field(default=None, description="Filter campaigns by name (optional)")
    status_filter: Optional[str] = Field(default=None, description="Filter campaigns by status (optional)")
    limit: int = Field(default=50, description="Maximum number of campaigns to return")


class ListCampaignsTool(GoogleAdsBaseTool):
    """Tool to list Google Ads campaigns."""
    
    name: str = "list_campaigns"
    description: str = "List Google Ads campaigns with optional filtering by name or status"
    args_schema: Type[BaseModel] = ListCampaignsInput
    
    def execute(self, name_filter: Optional[str] = None, status_filter: Optional[str] = None, limit: int = 50) -> str:
        """List campaigns with optional filtering."""
        
        # Build GAQL query
        query = """
            SELECT 
                campaign.id,
                campaign.name,
                campaign.status,
                campaign.advertising_channel_type,
                campaign_budget.amount_micros,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros
            FROM campaign
        """
        
        # Add WHERE conditions if filters are provided
        where_conditions = []
        if status_filter:
            where_conditions.append(f"campaign.status = {status_filter.upper()}")
        
        if where_conditions:
            query += " WHERE " + " AND ".join(where_conditions)
        
        query += f" LIMIT {limit}"
        
        try:
            search_service = self._get_service("GoogleAdsService")
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            campaigns = []
            for row in response:
                # Apply name filter after fetching (since CONTAINS_IGNORE_CASE isn't supported)
                if name_filter and name_filter.lower() not in row.campaign.name.lower():
                    continue
                    
                campaign_info = {
                    "id": row.campaign.id,
                    "name": row.campaign.name,
                    "status": row.campaign.status.name,
                    "type": row.campaign.advertising_channel_type.name,
                    "budget_micros": row.campaign_budget.amount_micros,
                    "impressions": row.metrics.impressions,
                    "clicks": row.metrics.clicks,
                    "cost_micros": row.metrics.cost_micros
                }
                campaigns.append(campaign_info)
            
            if not campaigns:
                return "No campaigns found matching the specified criteria."
            
            result = f"Found {len(campaigns)} campaigns:\n\n"
            for campaign in campaigns:
                budget_amount = campaign["budget_micros"] / 1_000_000
                cost_amount = campaign["cost_micros"] / 1_000_000
                result += f"• {campaign['name']} (ID: {campaign['id']})\n"
                result += f"  Status: {campaign['status']}, Type: {campaign['type']}\n"
                result += f"  Budget: ${budget_amount:.2f}, Cost: ${cost_amount:.2f}\n"
                result += f"  Impressions: {campaign['impressions']}, Clicks: {campaign['clicks']}\n\n"
            
            return result
            
        except Exception as e:
            return f"Failed to list campaigns: {str(e)}"


class UpdateCampaignInput(GoogleAdsToolInput):
    """Input for updating a campaign."""
    campaign_id: str = Field(description="ID of the campaign to update")
    name: Optional[str] = Field(default=None, description="New campaign name (optional)")
    status: Optional[str] = Field(default=None, description="New campaign status (ENABLED, PAUSED)")
    budget_amount: Optional[float] = Field(default=None, description="New daily budget amount")


class UpdateCampaignTool(GoogleAdsBaseTool):
    """Tool to update an existing Google Ads campaign."""
    
    name: str = "update_campaign"
    description: str = "Update an existing Google Ads campaign's name, status, or budget"
    args_schema: Type[BaseModel] = UpdateCampaignInput
    
    def execute(self, campaign_id: str, name: Optional[str] = None, status: Optional[str] = None, budget_amount: Optional[float] = None) -> str:
        """Update campaign with the specified parameters."""
        
        try:
            campaign_service = self._get_service("CampaignService")
            campaign_operation = self._get_type("CampaignOperation")
            
            # Build the update operation
            campaign = campaign_operation.update
            campaign.resource_name = self._get_resource_name("campaigns", campaign_id)
            
            update_mask_paths = []
            
            if name:
                campaign.name = name
                update_mask_paths.append("name")
            
            if status:
                if status.upper() == "ENABLED":
                    campaign.status = self.ads_client.enums.CampaignStatusEnum.ENABLED
                elif status.upper() == "PAUSED":
                    campaign.status = self.ads_client.enums.CampaignStatusEnum.PAUSED
                else:
                    return f"Invalid status: {status}. Must be ENABLED or PAUSED"
                update_mask_paths.append("status")
            
            if budget_amount:
                # Budget updates should be handled via the update_budget tool
                # Get the budget ID for this campaign first
                try:
                    campaign_info = self._get_campaign_info(campaign_id)
                    if campaign_info and 'budget_id' in campaign_info:
                        return f"Budget updates should be handled separately. Use the 'update_budget' tool with budget_id: {campaign_info['budget_id']} and amount_micros: {int(budget_amount * 1_000_000)}"
                    else:
                        return "Budget updates are not yet supported via campaign update. Please use the 'update_budget' tool directly with the budget ID."
                except Exception:
                    return "Budget updates are not yet supported via campaign update. Please use the 'update_budget' tool directly with the budget ID."
            
            if not update_mask_paths:
                return "No updates specified. Please provide name, status, or budget_amount."
            
            # Set the update mask
            campaign_operation.update_mask.paths.extend(update_mask_paths)
            
            # Execute the update
            response = campaign_service.mutate_campaigns(
                customer_id=self.customer_id,
                operations=[campaign_operation]
            )
            
            updated_resource = response.results[0].resource_name
            return f"Successfully updated campaign {campaign_id}. Resource: {updated_resource}"
            
        except Exception as e:
            return f"Failed to update campaign: {str(e)}"
    
    def _get_campaign_info(self, campaign_id: str) -> Dict[str, Any]:
        """Get campaign information including budget ID."""
        try:
            search_service = self._get_service("GoogleAdsService")
            query = f"""
                SELECT 
                    campaign.id,
                    campaign.name,
                    campaign.campaign_budget
                FROM campaign 
                WHERE campaign.id = {campaign_id}
            """
            
            search_request = self._get_type("SearchGoogleAdsRequest")
            search_request.customer_id = self.customer_id
            search_request.query = query
            
            response = search_service.search(request=search_request)
            
            for row in response:
                budget_resource = row.campaign.campaign_budget
                budget_id = budget_resource.split('/')[-1] if budget_resource else None
                return {
                    'campaign_id': campaign_id,
                    'name': row.campaign.name,
                    'budget_id': budget_id
                }
            
            return {}
        except Exception:
            return {}


class PauseCampaignInput(GoogleAdsToolInput):
    """Input for pausing a campaign."""
    campaign_id: str = Field(description="ID of the campaign to pause")


class PauseCampaignTool(GoogleAdsBaseTool):
    """Tool to pause a Google Ads campaign."""
    
    name: str = "pause_campaign"
    description: str = "Pause a Google Ads campaign"
    args_schema: Type[BaseModel] = PauseCampaignInput
    
    def execute(self, campaign_id: str) -> str:
        """Pause the specified campaign."""
        return self._update_campaign_status(campaign_id, "PAUSED")


class EnableCampaignInput(GoogleAdsToolInput):
    """Input for enabling a campaign."""
    campaign_id: str = Field(description="ID of the campaign to enable")


class EnableCampaignTool(GoogleAdsBaseTool):
    """Tool to enable a Google Ads campaign."""
    
    name: str = "enable_campaign"
    description: str = "Enable a Google Ads campaign"
    args_schema: Type[BaseModel] = EnableCampaignInput
    
    def execute(self, campaign_id: str) -> str:
        """Enable the specified campaign."""
        return self._update_campaign_status(campaign_id, "ENABLED")
    
    def _update_campaign_status(self, campaign_id: str, status: str) -> str:
        """Helper method to update campaign status."""
        try:
            campaign_service = self._get_service("CampaignService")
            campaign_operation = self._get_type("CampaignOperation")
            
            campaign = campaign_operation.update
            campaign.resource_name = self._get_resource_name("campaigns", campaign_id)
            
            if status == "ENABLED":
                campaign.status = self.ads_client.enums.CampaignStatusEnum.ENABLED
            else:
                campaign.status = self.ads_client.enums.CampaignStatusEnum.PAUSED
                
            campaign_operation.update_mask.paths.append("status")
            
            response = campaign_service.mutate_campaigns(
                customer_id=self.customer_id,
                operations=[campaign_operation]
            )
            
            return f"Successfully {status.lower()} campaign {campaign_id}"
            
        except Exception as e:
            return f"Failed to {status.lower()} campaign: {str(e)}"


# Add the _update_campaign_status method to PauseCampaignTool as well
PauseCampaignTool._update_campaign_status = EnableCampaignTool._update_campaign_status
