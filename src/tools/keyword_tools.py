"""Keyword management tools for Google Ads API."""

from typing import List, Optional, Type
from pydantic import BaseModel, Field
from .base_tool import GoogleAdsBaseTool, GoogleAdsToolInput


class AddKeywordsInput(GoogleAdsToolInput):
    """Input for adding keywords to an ad group."""
    ad_group_id: str = Field(description="ID of the ad group to add keywords to")
    keywords: List[str] = Field(description="List of keywords to add")
    match_type: str = Field(default="BROAD", description="Match type: EXACT, PHRASE, or BROAD")
    cpc_bid_micros: Optional[int] = Field(default=None, description="CPC bid in micros (optional)")


class AddKeywordsTool(GoogleAdsBaseTool):
    """Tool to add keywords to an ad group."""
    
    name: str = "add_keywords"
    description: str = "Add keywords to an ad group with specified match type"
    args_schema: Type[BaseModel] = AddKeywordsInput
    
    def execute(self, ad_group_id: str, keywords: List[str], match_type: str = "BROAD", 
                cpc_bid_micros: Optional[int] = None) -> str:
        """Add keywords to an ad group."""
        
        if not keywords:
            return "No keywords provided"
        
        # Validate match type
        valid_match_types = ["EXACT", "PHRASE", "BROAD"]
        if match_type.upper() not in valid_match_types:
            return f"Invalid match type: {match_type}. Must be one of: {valid_match_types}"
        
        try:
            ad_group_criterion_service = self._get_service("AdGroupCriterionService")
            operations = []
            
            for keyword in keywords:
                operation = self._get_type("AdGroupCriterionOperation")
                criterion = operation.create
                
                criterion.ad_group = self._get_resource_name("adGroups", ad_group_id)
                criterion.status = self.ads_client.enums.AdGroupCriterionStatusEnum.ENABLED
                
                # Set keyword details
                criterion.keyword.text = keyword.strip()
                
                # Set match type
                if match_type.upper() == "EXACT":
                    criterion.keyword.match_type = self.ads_client.enums.KeywordMatchTypeEnum.EXACT
                elif match_type.upper() == "PHRASE":
                    criterion.keyword.match_type = self.ads_client.enums.KeywordMatchTypeEnum.PHRASE
                else:  # BROAD
                    criterion.keyword.match_type = self.ads_client.enums.KeywordMatchTypeEnum.BROAD
                
                # Set CPC bid if provided
                if cpc_bid_micros is not None:
                    criterion.cpc_bid_micros = cpc_bid_micros
                
                operations.append(operation)
            
            response = ad_group_criterion_service.mutate_ad_group_criteria(
                customer_id=self.customer_id,
                operations=operations
            )
            
            added_keywords = []
            for i, result in enumerate(response.results):
                keyword_id = self._extract_id_from_resource_name(result.resource_name)
                added_keywords.append(f"'{keywords[i]}' (ID: {keyword_id})")
            
            return f"Successfully added {len(added_keywords)} keywords to ad group {ad_group_id}:\n" + "\n".join(f"• {kw}" for kw in added_keywords)
            
        except Exception as e:
            return f"Failed to add keywords: {str(e)}"


class ListKeywordsInput(GoogleAdsToolInput):
    """Input for listing keywords."""
    ad_group_id: Optional[str] = Field(default=None, description="Filter by ad group ID (optional)")
    campaign_id: Optional[str] = Field(default=None, description="Filter by campaign ID (optional)")
    keyword_filter: Optional[str] = Field(default=None, description="Filter by keyword text (optional)")
    match_type_filter: Optional[str] = Field(default=None, description="Filter by match type (optional)")
    limit: int = Field(default=50, description="Maximum number of keywords to return")


class ListKeywordsTool(GoogleAdsBaseTool):
    """Tool to list keywords."""
    
    name: str = "list_keywords"
    description: str = "List keywords with optional filtering by ad group, campaign, or keyword text"
    args_schema: Type[BaseModel] = ListKeywordsInput
    
    def execute(self, ad_group_id: Optional[str] = None, campaign_id: Optional[str] = None,
                keyword_filter: Optional[str] = None, match_type_filter: Optional[str] = None,
                limit: int = 50) -> str:
        """List keywords with optional filtering."""
        
        query = """
            SELECT 
                ad_group_criterion.criterion_id,
                ad_group_criterion.keyword.text,
                ad_group_criterion.keyword.match_type,
                ad_group_criterion.status,
                ad_group_criterion.cpc_bid_micros,
                ad_group.id,
                ad_group.name,
                campaign.id,
                campaign.name,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros,
                metrics.ctr,
                metrics.average_cpc
            FROM keyword_view
        """
        
        where_conditions = []
        if ad_group_id:
            where_conditions.append(f"ad_group.id = {ad_group_id}")
        if campaign_id:
            where_conditions.append(f"campaign.id = {campaign_id}")
        if keyword_filter:
            where_conditions.append(f"ad_group_criterion.keyword.text CONTAINS_IGNORE_CASE '{keyword_filter}'")
        if match_type_filter:
            where_conditions.append(f"ad_group_criterion.keyword.match_type = {match_type_filter.upper()}")
        
        if where_conditions:
            query += " WHERE " + " AND ".join(where_conditions)
        
        query += f" LIMIT {limit}"
        
        try:
            search_service = self._get_service("GoogleAdsService")
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            keywords = []
            for row in response:
                keyword_info = {
                    "criterion_id": row.ad_group_criterion.criterion_id,
                    "text": row.ad_group_criterion.keyword.text,
                    "match_type": row.ad_group_criterion.keyword.match_type.name,
                    "status": row.ad_group_criterion.status.name,
                    "cpc_bid_micros": row.ad_group_criterion.cpc_bid_micros,
                    "ad_group_id": row.ad_group.id,
                    "ad_group_name": row.ad_group.name,
                    "campaign_id": row.campaign.id,
                    "campaign_name": row.campaign.name,
                    "impressions": row.metrics.impressions,
                    "clicks": row.metrics.clicks,
                    "cost_micros": row.metrics.cost_micros,
                    "ctr": row.metrics.ctr,
                    "average_cpc": row.metrics.average_cpc
                }
                keywords.append(keyword_info)
            
            if not keywords:
                return "No keywords found matching the specified criteria."
            
            result = f"Found {len(keywords)} keywords:\n\n"
            for kw in keywords:
                cpc_bid = kw["cpc_bid_micros"] / 1_000_000 if kw["cpc_bid_micros"] else 0
                cost = kw["cost_micros"] / 1_000_000
                avg_cpc = kw["average_cpc"] / 1_000_000 if kw["average_cpc"] else 0
                ctr_percent = kw["ctr"] * 100 if kw["ctr"] else 0
                
                result += f"• '{kw['text']}' ({kw['match_type']}) - ID: {kw['criterion_id']}\n"
                result += f"  Campaign: {kw['campaign_name']} > Ad Group: {kw['ad_group_name']}\n"
                result += f"  Status: {kw['status']}, CPC Bid: ${cpc_bid:.2f}\n"
                result += f"  Impressions: {kw['impressions']}, Clicks: {kw['clicks']}\n"
                result += f"  Cost: ${cost:.2f}, CTR: {ctr_percent:.2f}%, Avg CPC: ${avg_cpc:.2f}\n\n"
            
            return result
            
        except Exception as e:
            return f"Failed to list keywords: {str(e)}"


class UpdateKeywordInput(GoogleAdsToolInput):
    """Input for updating a keyword."""
    ad_group_id: str = Field(description="ID of the ad group containing the keyword")
    criterion_id: str = Field(description="Criterion ID of the keyword to update")
    status: Optional[str] = Field(default=None, description="New status (ENABLED, PAUSED)")
    cpc_bid_micros: Optional[int] = Field(default=None, description="New CPC bid in micros")


class UpdateKeywordTool(GoogleAdsBaseTool):
    """Tool to update a keyword."""
    
    name: str = "update_keyword"
    description: str = "Update a keyword's status or CPC bid"
    args_schema: Type[BaseModel] = UpdateKeywordInput
    
    def execute(self, ad_group_id: str, criterion_id: str, status: Optional[str] = None, 
                cpc_bid_micros: Optional[int] = None) -> str:
        """Update a keyword."""
        
        try:
            ad_group_criterion_service = self._get_service("AdGroupCriterionService")
            operation = self._get_type("AdGroupCriterionOperation")
            
            criterion = operation.update
            criterion.resource_name = f"customers/{self.customer_id}/adGroupCriteria/{ad_group_id}~{criterion_id}"
            
            update_mask_paths = []
            
            if status:
                if status.upper() == "ENABLED":
                    criterion.status = self.ads_client.enums.AdGroupCriterionStatusEnum.ENABLED
                elif status.upper() == "PAUSED":
                    criterion.status = self.ads_client.enums.AdGroupCriterionStatusEnum.PAUSED
                else:
                    return f"Invalid status: {status}. Must be ENABLED or PAUSED"
                update_mask_paths.append("status")
            
            if cpc_bid_micros is not None:
                criterion.cpc_bid_micros = cpc_bid_micros
                update_mask_paths.append("cpc_bid_micros")
            
            if not update_mask_paths:
                return "No updates specified. Please provide status or cpc_bid_micros."
            
            operation.update_mask.paths.extend(update_mask_paths)
            
            response = ad_group_criterion_service.mutate_ad_group_criteria(
                customer_id=self.customer_id,
                operations=[operation]
            )
            
            return f"Successfully updated keyword with criterion ID {criterion_id}"
            
        except Exception as e:
            return f"Failed to update keyword: {str(e)}"


class PauseKeywordsByPerformanceInput(GoogleAdsToolInput):
    """Input for pausing keywords by performance."""
    ad_group_id: Optional[str] = Field(default=None, description="Filter by ad group ID (optional)")
    campaign_id: Optional[str] = Field(default=None, description="Filter by campaign ID (optional)")
    min_impressions: int = Field(default=100, description="Minimum impressions to consider")
    max_ctr: float = Field(default=1.0, description="Maximum CTR % to pause (e.g., 1.0 for 1%)")


class PauseKeywordsByPerformanceTool(GoogleAdsBaseTool):
    """Tool to pause keywords based on performance criteria."""
    
    name: str = "pause_keywords_by_performance"
    description: str = "Pause keywords with poor performance (low CTR)"
    args_schema: Type[BaseModel] = PauseKeywordsByPerformanceInput
    
    def execute(self, ad_group_id: Optional[str] = None, campaign_id: Optional[str] = None,
                min_impressions: int = 100, max_ctr: float = 1.0) -> str:
        """Pause keywords with poor performance."""
        
        # First, find keywords that meet the criteria
        query = """
            SELECT 
                ad_group_criterion.criterion_id,
                ad_group_criterion.keyword.text,
                ad_group.id,
                metrics.impressions,
                metrics.ctr
            FROM keyword_view
            WHERE ad_group_criterion.status = ENABLED
        """
        
        where_conditions = [f"metrics.impressions >= {min_impressions}"]
        if ad_group_id:
            where_conditions.append(f"ad_group.id = {ad_group_id}")
        if campaign_id:
            where_conditions.append(f"campaign.id = {campaign_id}")
        
        query += " AND " + " AND ".join(where_conditions)
        
        try:
            search_service = self._get_service("GoogleAdsService")
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            keywords_to_pause = []
            for row in response:
                ctr_percent = row.metrics.ctr * 100 if row.metrics.ctr else 0
                if ctr_percent <= max_ctr:
                    keywords_to_pause.append({
                        "ad_group_id": row.ad_group.id,
                        "criterion_id": row.ad_group_criterion.criterion_id,
                        "text": row.ad_group_criterion.keyword.text,
                        "impressions": row.metrics.impressions,
                        "ctr": ctr_percent
                    })
            
            if not keywords_to_pause:
                return f"No keywords found with CTR <= {max_ctr}% and impressions >= {min_impressions}"
            
            # Pause the keywords
            ad_group_criterion_service = self._get_service("AdGroupCriterionService")
            operations = []
            
            for kw in keywords_to_pause:
                operation = self._get_type("AdGroupCriterionOperation")
                criterion = operation.update
                criterion.resource_name = f"customers/{self.customer_id}/adGroupCriteria/{kw['ad_group_id']}~{kw['criterion_id']}"
                criterion.status = self.ads_client.enums.AdGroupCriterionStatusEnum.PAUSED
                operation.update_mask.paths.append("status")
                operations.append(operation)
            
            if operations:
                pause_response = ad_group_criterion_service.mutate_ad_group_criteria(
                    customer_id=self.customer_id,
                    operations=operations
                )
                
                result = f"Successfully paused {len(keywords_to_pause)} keywords with poor performance:\n\n"
                for kw in keywords_to_pause:
                    result += f"• '{kw['text']}' (CTR: {kw['ctr']:.2f}%, Impressions: {kw['impressions']})\n"
                
                return result
            else:
                return "No keywords to pause"
            
        except Exception as e:
            return f"Failed to pause keywords by performance: {str(e)}"


class RemoveKeywordInput(GoogleAdsToolInput):
    """Input for removing a keyword."""
    ad_group_id: str = Field(description="ID of the ad group containing the keyword")
    criterion_id: str = Field(description="Criterion ID of the keyword to remove")


class RemoveKeywordTool(GoogleAdsBaseTool):
    """Tool to remove a keyword."""
    
    name: str = "remove_keyword"
    description: str = "Remove a keyword from an ad group"
    args_schema: Type[BaseModel] = RemoveKeywordInput
    
    def execute(self, ad_group_id: str, criterion_id: str) -> str:
        """Remove a keyword from an ad group."""
        
        try:
            ad_group_criterion_service = self._get_service("AdGroupCriterionService")
            operation = self._get_type("AdGroupCriterionOperation")
            
            operation.remove = f"customers/{self.customer_id}/adGroupCriteria/{ad_group_id}~{criterion_id}"
            
            response = ad_group_criterion_service.mutate_ad_group_criteria(
                customer_id=self.customer_id,
                operations=[operation]
            )
            
            return f"Successfully removed keyword with criterion ID {criterion_id} from ad group {ad_group_id}"
            
        except Exception as e:
            return f"Failed to remove keyword: {str(e)}"
