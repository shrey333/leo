"""Ad management tools for Google Ads API."""

from typing import List, Optional, Dict, Any, Type
from pydantic import BaseModel, Field
from .base_tool import GoogleAdsBaseTool, GoogleAdsToolInput


class CreateResponsiveSearchAdInput(GoogleAdsToolInput):
    """Input for creating responsive search ads."""
    ad_group_id: str = Field(description="Ad group ID to create ad in")
    headlines: List[str] = Field(description="List of headlines (3-15 required)")
    descriptions: List[str] = Field(description="List of descriptions (2-4 required)")
    path1: Optional[str] = Field(default=None, description="First path in display URL")
    path2: Optional[str] = Field(default=None, description="Second path in display URL")
    final_urls: Optional[List[str]] = Field(default=None, description="Final URLs for the ad (defaults to example.com if not provided)")


class CreateResponsiveSearchAdTool(GoogleAdsBaseTool):
    """Tool to create responsive search ads."""
    
    name: str = "create_responsive_search_ad"
    description: str = "Create a responsive search ad in an ad group"
    args_schema: Type[BaseModel] = CreateResponsiveSearchAdInput
    
    def execute(self, ad_group_id: str, headlines: List[str], descriptions: List[str],
                path1: Optional[str] = None, path2: Optional[str] = None,
                final_urls: Optional[List[str]] = None) -> str:
        """Create a responsive search ad."""
        
        # Set default final URLs if not provided
        if not final_urls:
            final_urls = ["https://www.example.com"]
        
        # Validation
        if len(headlines) < 3 or len(headlines) > 15:
            return "Error: Headlines must be between 3 and 15 items"
        
        if len(descriptions) < 2 or len(descriptions) > 4:
            return "Error: Descriptions must be between 2 and 4 items"
        
        try:
            ad_service = self._get_service("AdService")
            ad_group_ad_service = self._get_service("AdGroupAdService")
            
            # Create the ad
            ad_operation = self._get_service_operation("AdGroupAdOperation")
            ad_group_ad = ad_operation.create
            
            # Set ad group
            ad_group_ad.ad_group = self._get_resource_name("ad_group", ad_group_id)
            
            # Create responsive search ad
            rsa = ad_group_ad.ad.responsive_search_ad
            
            # Add headlines
            for headline in headlines:
                text_asset = self.ads_client.get_type("AdTextAsset")
                text_asset.text = headline
                rsa.headlines.append(text_asset)
            
            # Add descriptions  
            for description in descriptions:
                text_asset = self.ads_client.get_type("AdTextAsset")
                text_asset.text = description
                rsa.descriptions.append(text_asset)
            
            # Set final URLs
            ad_group_ad.ad.final_urls.extend(final_urls)
            
            # Set paths if provided
            if path1:
                ad_group_ad.ad.responsive_search_ad.path1 = path1
            if path2:
                ad_group_ad.ad.responsive_search_ad.path2 = path2
            
            # Set ad status
            ad_group_ad.status = self._get_enum_value("AdGroupAdStatusEnum", "ENABLED")
            
            # Execute the operation
            response = ad_group_ad_service.mutate_ad_group_ads(
                customer_id=self.customer_id,
                operations=[ad_operation]
            )
            
            result = response.results[0]
            ad_id = result.resource_name.split('/')[-1]
            
            return f"Successfully created responsive search ad with ID {ad_id} in ad group {ad_group_id}. Headlines: {len(headlines)}, Descriptions: {len(descriptions)}"
            
        except Exception as e:
            return f"Failed to create responsive search ad: {str(e)}"



class ListAdsInput(GoogleAdsToolInput):
    """Input for listing ads."""
    ad_group_id: Optional[str] = Field(default=None, description="Filter by ad group ID")
    campaign_id: Optional[str] = Field(default=None, description="Filter by campaign ID")
    status: Optional[str] = Field(default=None, description="Filter by status (ENABLED, PAUSED, REMOVED)")


class ListAdsTool(GoogleAdsBaseTool):
    """Tool to list ads."""
    
    name: str = "list_ads"
    description: str = "List ads with optional filtering"
    args_schema: Type[BaseModel] = ListAdsInput
    
    def execute(self, ad_group_id: Optional[str] = None, campaign_id: Optional[str] = None,
                status: Optional[str] = None) -> str:
        """List ads with optional filtering."""
        
        try:
            search_service = self._get_service("GoogleAdsService")
            
            # Build query
            query = """
                SELECT 
                    ad_group_ad.ad.id,
                    ad_group_ad.ad.name,
                    ad_group_ad.ad.type,
                    ad_group_ad.status,
                    ad_group_ad.ad.responsive_search_ad.headlines,
                    ad_group_ad.ad.responsive_search_ad.descriptions,
                    ad_group_ad.ad.final_urls,
                    ad_group.id,
                    ad_group.name,
                    campaign.id,
                    campaign.name
                FROM ad_group_ad
            """
            
            conditions = []
            
            if ad_group_id:
                conditions.append(f"ad_group.id = {ad_group_id}")
            
            if campaign_id:
                conditions.append(f"campaign.id = {campaign_id}")
            
            if status:
                status_enum = self._get_enum_value("AdGroupAdStatusEnum", status.upper())
                conditions.append(f"ad_group_ad.status = {status_enum}")
            
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            
            query += " LIMIT 50"
            
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            ads = []
            for row in response:
                ad_data = {
                    "id": row.ad_group_ad.ad.id,
                    "name": row.ad_group_ad.ad.name or "Unnamed Ad",
                    "type": row.ad_group_ad.ad.type_.name,
                    "status": row.ad_group_ad.status.name,
                    "ad_group_id": row.ad_group.id,
                    "ad_group_name": row.ad_group.name,
                    "campaign_id": row.campaign.id,
                    "campaign_name": row.campaign.name,
                    "final_urls": list(row.ad_group_ad.ad.final_urls)
                }
                
                # Get ad content based on type
                if row.ad_group_ad.ad.type_.name == "RESPONSIVE_SEARCH_AD":
                    rsa = row.ad_group_ad.ad.responsive_search_ad
                    ad_data["headlines"] = [h.text for h in rsa.headlines]
                    ad_data["descriptions"] = [d.text for d in rsa.descriptions]
                
                ads.append(ad_data)
            
            if not ads:
                return "No ads found matching the criteria."
            
            # Format output
            result = f"Found {len(ads)} ads:\n"
            result += "=" * 40 + "\n\n"
            
            for ad in ads:
                result += f"Ad: {ad['name']} (ID: {ad['id']})\n"
                result += f"Type: {ad['type']} | Status: {ad['status']}\n"
                result += f"Ad Group: {ad['ad_group_name']} (ID: {ad['ad_group_id']})\n"
                result += f"Campaign: {ad['campaign_name']} (ID: {ad['campaign_id']})\n"
                
                if "headlines" in ad:
                    result += f"Headlines: {', '.join(ad['headlines'][:3])}...\n"
                if "descriptions" in ad:
                    result += f"Descriptions: {', '.join(ad['descriptions'][:2])}...\n"
                
                result += f"Final URLs: {', '.join(ad['final_urls'])}\n"
                result += "-" * 40 + "\n"
            
            return result
            
        except Exception as e:
            return f"Failed to list ads: {str(e)}"


class UpdateAdStatusInput(GoogleAdsToolInput):
    """Input for updating ad status."""
    ad_group_id: str = Field(description="Ad group ID")
    ad_id: str = Field(description="Ad ID to update")
    status: str = Field(description="New status (ENABLED, PAUSED, REMOVED)")


class UpdateAdStatusTool(GoogleAdsBaseTool):
    """Tool to update ad status."""
    
    name: str = "update_ad_status"
    description: str = "Update the status of an ad (enable, pause, or remove)"
    args_schema: Type[BaseModel] = UpdateAdStatusInput
    
    def execute(self, ad_group_id: str, ad_id: str, status: str) -> str:
        """Update ad status."""
        
        valid_statuses = ["ENABLED", "PAUSED", "REMOVED"]
        if status.upper() not in valid_statuses:
            return f"Invalid status: {status}. Must be one of: {valid_statuses}"
        
        try:
            ad_group_ad_service = self._get_service("AdGroupAdService")
            
            # Create the operation
            operation = self._get_service_operation("AdGroupAdOperation")
            ad_group_ad = operation.update
            
            # Set the resource name
            ad_group_ad.resource_name = self._get_resource_name("ad_group_ad", 
                                                              f"{ad_group_id}~{ad_id}")
            
            # Set the new status
            ad_group_ad.status = self._get_enum_value("AdGroupAdStatusEnum", status.upper())
            
            # Set the update mask
            operation.update_mask.paths.append("status")
            
            # Execute the operation
            response = ad_group_ad_service.mutate_ad_group_ads(
                customer_id=self.customer_id,
                operations=[operation]
            )
            
            return f"Successfully updated ad {ad_id} status to {status.upper()}"
            
        except Exception as e:
            return f"Failed to update ad status: {str(e)}"


class GetAdPerformanceInput(GoogleAdsToolInput):
    """Input for getting ad performance."""
    ad_group_id: Optional[str] = Field(default=None, description="Filter by ad group ID")
    campaign_id: Optional[str] = Field(default=None, description="Filter by campaign ID")
    date_range: str = Field(default="LAST_30_DAYS", description="Date range for metrics")
    sort_by: str = Field(default="cost_micros", description="Metric to sort by")
    limit: int = Field(default=20, description="Number of ads to return")


class GetAdPerformanceTool(GoogleAdsBaseTool):
    """Tool to get ad performance metrics."""
    
    name: str = "get_ad_performance"
    description: str = "Get performance metrics for ads"
    args_schema: Type[BaseModel] = GetAdPerformanceInput
    
    def execute(self, ad_group_id: Optional[str] = None, campaign_id: Optional[str] = None,
                date_range: str = "LAST_30_DAYS", sort_by: str = "cost_micros",
                limit: int = 20) -> str:
        """Get ad performance metrics."""
        
        try:
            search_service = self._get_service("GoogleAdsService")
            
            # Build query
            query = f"""
                SELECT 
                    ad_group_ad.ad.id,
                    ad_group_ad.ad.name,
                    ad_group_ad.ad.type,
                    ad_group_ad.status,
                    ad_group.id,
                    ad_group.name,
                    campaign.id,
                    campaign.name,
                    metrics.impressions,
                    metrics.clicks,
                    metrics.cost_micros,
                    metrics.ctr,
                    metrics.average_cpc,
                    metrics.conversions
                FROM ad_group_ad
                WHERE segments.date DURING {date_range}
            """
            
            conditions = []
            if ad_group_id:
                conditions.append(f"ad_group.id = {ad_group_id}")
            if campaign_id:
                conditions.append(f"campaign.id = {campaign_id}")
            
            if conditions:
                query += " AND " + " AND ".join(conditions)
            
            query += f" ORDER BY metrics.{sort_by} DESC LIMIT {limit}"
            
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            ads = []
            for row in response:
                ad_data = {
                    "id": row.ad_group_ad.ad.id,
                    "name": row.ad_group_ad.ad.name or "Unnamed Ad",
                    "type": row.ad_group_ad.ad.type_.name,
                    "status": row.ad_group_ad.status.name,
                    "ad_group_name": row.ad_group.name,
                    "campaign_name": row.campaign.name,
                    "impressions": row.metrics.impressions,
                    "clicks": row.metrics.clicks,
                    "cost": row.metrics.cost_micros / 1_000_000,
                    "ctr": row.metrics.ctr * 100,
                    "avg_cpc": row.metrics.average_cpc / 1_000_000,
                    "conversions": row.metrics.conversions
                }
                ads.append(ad_data)
            
            if not ads:
                return "No ad performance data found for the specified criteria."
            
            # Format output
            result = f"Ad Performance Report ({date_range}):\n"
            result += "=" * 50 + "\n\n"
            
            for i, ad in enumerate(ads, 1):
                result += f"{i}. {ad['name']} (ID: {ad['id']})\n"
                result += f"   Type: {ad['type']} | Status: {ad['status']}\n"
                result += f"   Ad Group: {ad['ad_group_name']} | Campaign: {ad['campaign_name']}\n"
                result += f"   Impressions: {ad['impressions']:,} | Clicks: {ad['clicks']:,}\n"
                result += f"   Cost: ${ad['cost']:.2f} | CTR: {ad['ctr']:.2f}%\n"
                result += f"   Avg CPC: ${ad['avg_cpc']:.2f} | Conversions: {ad['conversions']}\n"
                result += "-" * 50 + "\n"
            
            return result
            
        except Exception as e:
            return f"Failed to get ad performance: {str(e)}"


class PauseUnderperformingAdsInput(GoogleAdsToolInput):
    """Input for pausing underperforming ads."""
    campaign_id: Optional[str] = Field(default=None, description="Campaign ID to analyze")
    ad_group_id: Optional[str] = Field(default=None, description="Ad group ID to analyze")
    min_impressions: int = Field(default=1000, description="Minimum impressions required")
    max_ctr: float = Field(default=1.0, description="Maximum CTR threshold (as percentage)")
    date_range: str = Field(default="LAST_30_DAYS", description="Date range for analysis")
    dry_run: bool = Field(default=True, description="If True, only show what would be paused")


class PauseUnderperformingAdsTool(GoogleAdsBaseTool):
    """Tool to pause underperforming ads based on performance criteria."""
    
    name: str = "pause_underperforming_ads"
    description: str = "Pause ads that don't meet performance thresholds"
    args_schema: Type[BaseModel] = PauseUnderperformingAdsInput
    
    def execute(self, campaign_id: Optional[str] = None, ad_group_id: Optional[str] = None,
                min_impressions: int = 1000, max_ctr: float = 1.0,
                date_range: str = "LAST_30_DAYS", dry_run: bool = True) -> str:
        """Pause underperforming ads based on criteria."""
        
        try:
            search_service = self._get_service("GoogleAdsService")
            
            # Build query to find underperforming ads
            query = f"""
                SELECT 
                    ad_group_ad.ad.id,
                    ad_group_ad.ad.name,
                    ad_group_ad.status,
                    ad_group.id,
                    ad_group.name,
                    campaign.id,
                    campaign.name,
                    metrics.impressions,
                    metrics.clicks,
                    metrics.ctr
                FROM ad_group_ad
                WHERE segments.date DURING {date_range}
                AND ad_group_ad.status = ENABLED
                AND metrics.impressions >= {min_impressions}
                AND metrics.ctr < {max_ctr / 100}
            """
            
            conditions = []
            if campaign_id:
                conditions.append(f"campaign.id = {campaign_id}")
            if ad_group_id:
                conditions.append(f"ad_group.id = {ad_group_id}")
            
            if conditions:
                query += " AND " + " AND ".join(conditions)
            
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            underperforming_ads = []
            for row in response:
                ad_data = {
                    "ad_id": row.ad_group_ad.ad.id,
                    "ad_name": row.ad_group_ad.ad.name or "Unnamed Ad",
                    "ad_group_id": row.ad_group.id,
                    "ad_group_name": row.ad_group.name,
                    "campaign_name": row.campaign.name,
                    "impressions": row.metrics.impressions,
                    "clicks": row.metrics.clicks,
                    "ctr": row.metrics.ctr * 100
                }
                underperforming_ads.append(ad_data)
            
            if not underperforming_ads:
                return "No underperforming ads found based on the specified criteria."
            
            result = f"Found {len(underperforming_ads)} underperforming ads:\n"
            result += f"Criteria: Min {min_impressions:,} impressions, Max {max_ctr}% CTR\n"
            result += "=" * 60 + "\n\n"
            
            # List the ads
            for ad in underperforming_ads:
                result += f"• {ad['ad_name']} (ID: {ad['ad_id']})\n"
                result += f"  Ad Group: {ad['ad_group_name']} | Campaign: {ad['campaign_name']}\n"
                result += f"  Impressions: {ad['impressions']:,} | Clicks: {ad['clicks']:,}\n"
                result += f"  CTR: {ad['ctr']:.2f}%\n\n"
            
            if dry_run:
                result += "\n*** DRY RUN MODE - No ads were actually paused ***\n"
                result += "Set dry_run=False to actually pause these ads."
            else:
                # Actually pause the ads
                ad_group_ad_service = self._get_service("AdGroupAdService")
                operations = []
                
                for ad in underperforming_ads:
                    operation = self._get_service_operation("AdGroupAdOperation")
                    ad_group_ad = operation.update
                    
                    ad_group_ad.resource_name = self._get_resource_name("ad_group_ad", 
                                                                      f"{ad['ad_group_id']}~{ad['ad_id']}")
                    ad_group_ad.status = self._get_enum_value("AdGroupAdStatusEnum", "PAUSED")
                    operation.update_mask.paths.append("status")
                    operations.append(operation)
                
                if operations:
                    response = ad_group_ad_service.mutate_ad_group_ads(
                        customer_id=self.customer_id,
                        operations=operations
                    )
                    result += f"\n✓ Successfully paused {len(operations)} underperforming ads."
            
            return result
            
        except Exception as e:
            return f"Failed to analyze/pause underperforming ads: {str(e)}"
