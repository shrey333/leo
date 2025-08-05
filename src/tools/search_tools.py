"""Search and reporting tools for Google Ads API."""

from typing import Any, Dict, List, Optional, Type
from pydantic import BaseModel, Field
from .base_tool import GoogleAdsBaseTool, GoogleAdsToolInput



class GetPerformanceReportInput(GoogleAdsToolInput):
    """Input for getting performance reports."""
    resource_type: str = Field(description="Type of resource (campaign, ad_group, keyword)")
    resource_id: Optional[str] = Field(default=None, description="Specific resource ID (optional)")
    date_range: str = Field(default="LAST_30_DAYS", description="Date range (LAST_7_DAYS, LAST_30_DAYS, etc.)")
    metrics: List[str] = Field(default=["impressions", "clicks", "cost_micros", "ctr"], description="Metrics to include")


class GetPerformanceReportTool(GoogleAdsBaseTool):
    """Tool to get performance reports."""
    
    name: str = "get_performance_report"
    description: str = "Get performance report for campaigns, ad groups, or keywords"
    args_schema: Type[BaseModel] = GetPerformanceReportInput
    
    def execute(self, resource_type: str, resource_id: Optional[str] = None, 
                date_range: str = "LAST_30_DAYS", 
                metrics: List[str] = None) -> str:
        """Get performance report for specified resources."""
        
        if metrics is None:
            metrics = ["impressions", "clicks", "cost_micros", "ctr"]
        
        # Validate resource type
        valid_resources = ["campaign", "ad_group", "keyword"]
        if resource_type.lower() not in valid_resources:
            return f"Invalid resource type: {resource_type}. Must be one of: {valid_resources}"
        
        # Build the query based on resource type
        if resource_type.lower() == "campaign":
            select_fields = [
                "campaign.id",
                "campaign.name",
                "campaign.status"
            ]
            from_table = "campaign"
            where_condition = f"campaign.id = {resource_id}" if resource_id else None
            
        elif resource_type.lower() == "ad_group":
            select_fields = [
                "ad_group.id", 
                "ad_group.name",
                "ad_group.status",
                "campaign.id",
                "campaign.name"
            ]
            from_table = "ad_group"
            where_condition = f"ad_group.id = {resource_id}" if resource_id else None
            
        else:  # keyword
            select_fields = [
                "ad_group_criterion.criterion_id",
                "ad_group_criterion.keyword.text",
                "ad_group_criterion.keyword.match_type",
                "ad_group.id",
                "ad_group.name",
                "campaign.id", 
                "campaign.name"
            ]
            from_table = "keyword_view"
            where_condition = f"ad_group_criterion.criterion_id = {resource_id}" if resource_id else None
        
        # Add metrics to select fields
        metric_fields = [f"metrics.{metric}" for metric in metrics]
        select_fields.extend(metric_fields)
        
        # Build query
        query = f"SELECT {', '.join(select_fields)} FROM {from_table}"
        
        if where_condition:
            query += f" WHERE {where_condition}"
        
        # Add date range if supported
        if date_range != "ALL_TIME":
            if where_condition:
                query += f" AND segments.date DURING {date_range}"
            else:
                query += f" WHERE segments.date DURING {date_range}"
        
        query += " LIMIT 100"  # Reasonable limit
        
        try:
            search_service = self._get_service("GoogleAdsService")
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            results = []
            for row in response:
                if resource_type.lower() == "campaign":
                    item = {
                        "id": row.campaign.id,
                        "name": row.campaign.name,
                        "status": row.campaign.status.name
                    }
                elif resource_type.lower() == "ad_group":
                    item = {
                        "id": row.ad_group.id,
                        "name": row.ad_group.name,
                        "status": row.ad_group.status.name,
                        "campaign_id": row.campaign.id,
                        "campaign_name": row.campaign.name
                    }
                else:  # keyword
                    item = {
                        "criterion_id": row.ad_group_criterion.criterion_id,
                        "text": row.ad_group_criterion.keyword.text,
                        "match_type": row.ad_group_criterion.keyword.match_type.name,
                        "ad_group_id": row.ad_group.id,
                        "ad_group_name": row.ad_group.name,
                        "campaign_id": row.campaign.id,
                        "campaign_name": row.campaign.name
                    }
                
                # Add metrics
                for metric in metrics:
                    value = getattr(row.metrics, metric, 0)
                    if metric in ["cost_micros", "average_cpc"] and value:
                        item[metric] = value / 1_000_000  # Convert to currency
                    elif metric == "ctr" and value:
                        item[metric] = value * 100  # Convert to percentage
                    else:
                        item[metric] = value
                
                results.append(item)
            
            if not results:
                return f"No {resource_type} data found for the specified criteria."
            
            # Format the output
            result_text = f"Performance Report for {resource_type.title()}s ({date_range}):\n"
            result_text += "=" * 60 + "\n\n"
            
            for item in results:
                if resource_type.lower() == "campaign":
                    result_text += f"Campaign: {item['name']} (ID: {item['id']})\n"
                    result_text += f"Status: {item['status']}\n"
                    
                elif resource_type.lower() == "ad_group":
                    result_text += f"Ad Group: {item['name']} (ID: {item['id']})\n"
                    result_text += f"Campaign: {item['campaign_name']} (ID: {item['campaign_id']})\n"
                    result_text += f"Status: {item['status']}\n"
                    
                else:  # keyword
                    result_text += f"Keyword: '{item['text']}' ({item['match_type']})\n"
                    result_text += f"Ad Group: {item['ad_group_name']} (ID: {item['ad_group_id']})\n"
                    result_text += f"Campaign: {item['campaign_name']} (ID: {item['campaign_id']})\n"
                
                # Add metrics
                metric_text = []
                for metric in metrics:
                    value = item.get(metric, 0)
                    if metric == "cost_micros":
                        metric_text.append(f"Cost: ${value:.2f}")
                    elif metric == "average_cpc":
                        metric_text.append(f"Avg CPC: ${value:.2f}")
                    elif metric == "ctr":
                        metric_text.append(f"CTR: {value:.2f}%")
                    elif metric in ["impressions", "clicks"]:
                        metric_text.append(f"{metric.title()}: {value:,}")
                    else:
                        metric_text.append(f"{metric}: {value}")
                
                result_text += " | ".join(metric_text) + "\n\n"
            
            return result_text
            
        except Exception as e:
            return f"Failed to get performance report: {str(e)}"


class SearchAccountStructureInput(GoogleAdsToolInput):
    """Input for searching account structure."""
    search_term: str = Field(description="Term to search for in campaigns, ad groups, or keywords")
    resource_types: List[str] = Field(default=["campaign", "ad_group"], description="Types to search in")


class SearchAccountStructureTool(GoogleAdsBaseTool):
    """Tool to search across account structure."""
    
    name: str = "search_account_structure"
    description: str = "Search for campaigns, ad groups, or keywords by name/text"
    args_schema: Type[BaseModel] = SearchAccountStructureInput
    
    def execute(self, search_term: str, resource_types: List[str] = None) -> str:
        """Search across account structure for the given term."""
        
        if resource_types is None:
            resource_types = ["campaign", "ad_group"]
        
        results = {}
        
        try:
            search_service = self._get_service("GoogleAdsService")
            
            # Search campaigns
            if "campaign" in resource_types:
                query = """
                    SELECT campaign.id, campaign.name, campaign.status
                    FROM campaign 
                    LIMIT 100
                """
                response = search_service.search(customer_id=self.customer_id, query=query)
                campaigns = []
                for row in response:
                    # Client-side filtering since CONTAINS_IGNORE_CASE isn't supported
                    if search_term.lower() in row.campaign.name.lower():
                        campaigns.append({
                            "id": row.campaign.id,
                            "name": row.campaign.name,
                            "status": row.campaign.status.name
                        })
                results["campaigns"] = campaigns[:50]  # Limit to 50
            
            # Search ad groups
            if "ad_group" in resource_types:
                query = """
                    SELECT ad_group.id, ad_group.name, ad_group.status, 
                           campaign.id, campaign.name
                    FROM ad_group 
                    LIMIT 100
                """
                response = search_service.search(customer_id=self.customer_id, query=query)
                ad_groups = []
                for row in response:
                    # Client-side filtering
                    if search_term.lower() in row.ad_group.name.lower():
                        ad_groups.append({
                            "id": row.ad_group.id,
                            "name": row.ad_group.name,
                            "status": row.ad_group.status.name,
                            "campaign_id": row.campaign.id,
                            "campaign_name": row.campaign.name
                        })
                results["ad_groups"] = ad_groups[:50]  # Limit to 50
            
            # Search keywords
            if "keyword" in resource_types:
                query = """
                    SELECT ad_group_criterion.criterion_id, 
                           ad_group_criterion.keyword.text,
                           ad_group_criterion.keyword.match_type,
                           ad_group.id, ad_group.name,
                           campaign.id, campaign.name
                    FROM keyword_view 
                    LIMIT 100
                """
                response = search_service.search(customer_id=self.customer_id, query=query)
                keywords = []
                for row in response:
                    # Client-side filtering
                    if search_term.lower() in row.ad_group_criterion.keyword.text.lower():
                        keywords.append({
                            "criterion_id": row.ad_group_criterion.criterion_id,
                            "text": row.ad_group_criterion.keyword.text,
                            "match_type": row.ad_group_criterion.keyword.match_type.name,
                            "ad_group_id": row.ad_group.id,
                            "ad_group_name": row.ad_group.name,
                            "campaign_id": row.campaign.id,
                            "campaign_name": row.campaign.name
                        })
                results["keywords"] = keywords[:50]  # Limit to 50
            
            # Format results
            output = f"Search Results for '{search_term}':\n"
            output += "=" * 50 + "\n\n"
            
            total_found = 0
            
            if "campaigns" in results and results["campaigns"]:
                output += f"Campaigns ({len(results['campaigns'])}):\n"
                for campaign in results["campaigns"]:
                    output += f"• {campaign['name']} (ID: {campaign['id']}, Status: {campaign['status']})\n"
                output += "\n"
                total_found += len(results["campaigns"])
            
            if "ad_groups" in results and results["ad_groups"]:
                output += f"Ad Groups ({len(results['ad_groups'])}):\n"
                for ag in results["ad_groups"]:
                    output += f"• {ag['name']} (ID: {ag['id']}, Status: {ag['status']})\n"
                    output += f"  Campaign: {ag['campaign_name']} (ID: {ag['campaign_id']})\n"
                output += "\n"
                total_found += len(results["ad_groups"])
            
            if "keywords" in results and results["keywords"]:
                output += f"Keywords ({len(results['keywords'])}):\n"
                for kw in results["keywords"]:
                    output += f"• '{kw['text']}' ({kw['match_type']})\n"
                    output += f"  Ad Group: {kw['ad_group_name']} | Campaign: {kw['campaign_name']}\n"
                output += "\n"
                total_found += len(results["keywords"])
            
            if total_found == 0:
                output += f"No results found for '{search_term}' in the specified resource types."
            else:
                output += f"Total: {total_found} items found"
            
            return output
            
        except Exception as e:
            return f"Failed to search account structure: {str(e)}"


class GetAccountInsightsInput(GoogleAdsToolInput):
    """Input for getting account insights."""
    insight_type: str = Field(default="overview", description="Type of insights (overview, top_performers, bottom_performers)")
    resource_type: str = Field(default="campaign", description="Resource type to analyze")
    metric: str = Field(default="cost_micros", description="Metric to sort by")
    limit: int = Field(default=10, description="Number of items to return")


class GetAccountInsightsTool(GoogleAdsBaseTool):
    """Tool to get account insights and top/bottom performers."""
    
    name: str = "get_account_insights"
    description: str = "Get insights about account performance and top/bottom performers"
    args_schema: Type[BaseModel] = GetAccountInsightsInput
    
    def execute(self, insight_type: str = "overview", resource_type: str = "campaign", 
                metric: str = "cost_micros", limit: int = 10) -> str:
        """Get account insights."""
        
        try:
            search_service = self._get_service("GoogleAdsService")
            
            if insight_type == "overview":
                # Get overall account metrics
                query = """
                    SELECT 
                        metrics.impressions,
                        metrics.clicks,
                        metrics.cost_micros,
                        metrics.ctr,
                        metrics.average_cpc,
                        metrics.conversions,
                        metrics.cost_per_conversion
                    FROM customer
                    WHERE segments.date DURING LAST_30_DAYS
                """
                response = search_service.search(customer_id=self.customer_id, query=query)
                
                total_metrics = {
                    "impressions": 0,
                    "clicks": 0,
                    "cost_micros": 0,
                    "conversions": 0
                }
                
                for row in response:
                    total_metrics["impressions"] += row.metrics.impressions
                    total_metrics["clicks"] += row.metrics.clicks
                    total_metrics["cost_micros"] += row.metrics.cost_micros
                    total_metrics["conversions"] += row.metrics.conversions
                
                cost = total_metrics["cost_micros"] / 1_000_000
                ctr = (total_metrics["clicks"] / total_metrics["impressions"] * 100) if total_metrics["impressions"] > 0 else 0
                avg_cpc = (cost / total_metrics["clicks"]) if total_metrics["clicks"] > 0 else 0
                
                result = "Account Overview (Last 30 Days):\n"
                result += "=" * 40 + "\n"
                result += f"Impressions: {total_metrics['impressions']:,}\n"
                result += f"Clicks: {total_metrics['clicks']:,}\n"
                result += f"Cost: ${cost:.2f}\n"
                result += f"CTR: {ctr:.2f}%\n"
                result += f"Average CPC: ${avg_cpc:.2f}\n"
                result += f"Conversions: {total_metrics['conversions']}\n"
                
                return result
                
            else:
                # Get top/bottom performers
                order_direction = "DESC" if insight_type == "top_performers" else "ASC"
                
                if resource_type == "campaign":
                    query = f"""
                        SELECT 
                            campaign.id,
                            campaign.name,
                            metrics.impressions,
                            metrics.clicks,
                            metrics.cost_micros,
                            metrics.ctr
                        FROM campaign
                        WHERE segments.date DURING LAST_30_DAYS
                        ORDER BY metrics.{metric} {order_direction}
                        LIMIT {limit}
                    """
                elif resource_type == "ad_group":
                    query = f"""
                        SELECT 
                            ad_group.id,
                            ad_group.name,
                            campaign.name,
                            metrics.impressions,
                            metrics.clicks,
                            metrics.cost_micros,
                            metrics.ctr
                        FROM ad_group
                        WHERE segments.date DURING LAST_30_DAYS
                        ORDER BY metrics.{metric} {order_direction}
                        LIMIT {limit}
                    """
                else:
                    return f"Unsupported resource type for insights: {resource_type}"
                
                response = search_service.search(customer_id=self.customer_id, query=query)
                
                items = []
                for row in response:
                    if resource_type == "campaign":
                        item = {
                            "id": row.campaign.id,
                            "name": row.campaign.name,
                            "impressions": row.metrics.impressions,
                            "clicks": row.metrics.clicks,
                            "cost": row.metrics.cost_micros / 1_000_000,
                            "ctr": row.metrics.ctr * 100
                        }
                    else:  # ad_group
                        item = {
                            "id": row.ad_group.id,
                            "name": row.ad_group.name,
                            "campaign_name": row.campaign.name,
                            "impressions": row.metrics.impressions,
                            "clicks": row.metrics.clicks,
                            "cost": row.metrics.cost_micros / 1_000_000,
                            "ctr": row.metrics.ctr * 100
                        }
                    items.append(item)
                
                if not items:
                    return f"No {resource_type} data found for insights."
                
                title = f"{'Top' if insight_type == 'top_performers' else 'Bottom'} {limit} {resource_type.title()}s by {metric.replace('_', ' ').title()}:\n"
                result = title + "=" * len(title) + "\n\n"
                
                for i, item in enumerate(items, 1):
                    if resource_type == "campaign":
                        result += f"{i}. {item['name']} (ID: {item['id']})\n"
                    else:
                        result += f"{i}. {item['name']} (ID: {item['id']})\n"
                        result += f"   Campaign: {item['campaign_name']}\n"
                    
                    result += f"   Impressions: {item['impressions']:,} | "
                    result += f"Clicks: {item['clicks']:,} | "
                    result += f"Cost: ${item['cost']:.2f} | "
                    result += f"CTR: {item['ctr']:.2f}%\n\n"
                
                return result
                
        except Exception as e:
            return f"Failed to get account insights: {str(e)}"
