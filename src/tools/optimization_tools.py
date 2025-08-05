"""Budget optimization and management tools for Google Ads campaigns."""

from typing import List, Dict, Any, Optional, Type
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
from .base_tool import GoogleAdsBaseTool, GoogleAdsToolInput


class OptimizeBudgetInput(GoogleAdsToolInput):
    """Input for optimizing campaign budgets based on performance."""
    campaign_id: str = Field(description="The campaign ID to optimize budget for")
    target_cpa: Optional[float] = Field(default=None, description="Target cost per acquisition in dollars")
    target_roas: Optional[float] = Field(default=None, description="Target return on ad spend (e.g., 4.0 for 4:1 ROAS)")
    days_lookback: Optional[int] = Field(default=30, description="Number of days to look back for performance data")


class GetBudgetRecommendationsInput(GoogleAdsToolInput):
    """Input for getting budget recommendations."""
    campaign_id: str = Field(description="The campaign ID to get budget recommendations for")
    days_lookback: Optional[int] = Field(default=30, description="Number of days to look back for performance data")


class SetBudgetStrategyInput(GoogleAdsToolInput):
    """Input for setting automated budget strategies."""
    campaign_id: str = Field(description="The campaign ID to set budget strategy for")
    strategy_type: str = Field(description="Budget strategy type: 'MAXIMIZE_CLICKS', 'MAXIMIZE_CONVERSIONS', 'TARGET_CPA', 'TARGET_ROAS'")
    target_value: Optional[float] = Field(default=None, description="Target value for CPA or ROAS strategies")


class OptimizeBudgetTool(GoogleAdsBaseTool):
    """Tool for optimizing campaign budgets based on performance data."""
    
    name: str = "optimize_budget"
    description: str = "Optimize campaign budget based on performance metrics like CPA and ROAS"
    args_schema: Type[BaseModel] = OptimizeBudgetInput
    
    def execute(self, campaign_id: str, target_cpa: Optional[float] = None, 
             target_roas: Optional[float] = None, days_lookback: int = 30) -> str:
        """Optimize campaign budget based on performance."""
        try:
            # Get performance data
            performance_data = self._get_campaign_performance(campaign_id, days_lookback)
            
            if not performance_data:
                return f"No performance data found for campaign {campaign_id} in the last {days_lookback} days"
            
            current_budget = performance_data.get('budget_amount', 0)
            current_cpa = performance_data.get('cost_per_conversion', 0)
            current_roas = performance_data.get('roas', 0)
            conversions = performance_data.get('conversions', 0)
            
            if conversions == 0:
                return f"Cannot optimize budget for campaign {campaign_id}: No conversions in the last {days_lookback} days"
            
            # Calculate recommended budget
            recommended_budget = current_budget
            reasoning = []
            
            if target_cpa and current_cpa > 0:
                if current_cpa > target_cpa:
                    # CPA too high, reduce budget
                    multiplier = target_cpa / current_cpa
                    recommended_budget = max(current_budget * multiplier, current_budget * 0.5)  # Don't reduce by more than 50%
                    reasoning.append(f"CPA ${current_cpa:.2f} > target ${target_cpa:.2f}, reducing budget")
                elif current_cpa < target_cpa * 0.8:
                    # CPA significantly below target, increase budget
                    multiplier = target_cpa / current_cpa
                    recommended_budget = min(current_budget * multiplier, current_budget * 1.5)  # Don't increase by more than 50%
                    reasoning.append(f"CPA ${current_cpa:.2f} < target ${target_cpa:.2f}, increasing budget")
            
            if target_roas and current_roas > 0:
                if current_roas < target_roas:
                    # ROAS too low, reduce budget
                    multiplier = current_roas / target_roas
                    recommended_budget = max(current_budget * multiplier, current_budget * 0.5)
                    reasoning.append(f"ROAS {current_roas:.2f} < target {target_roas:.2f}, reducing budget")
                elif current_roas > target_roas * 1.2:
                    # ROAS significantly above target, increase budget
                    multiplier = min(current_roas / target_roas, 1.5)
                    recommended_budget = min(current_budget * multiplier, current_budget * 1.5)
                    reasoning.append(f"ROAS {current_roas:.2f} > target {target_roas:.2f}, increasing budget")
            
            # Update budget if recommendation differs significantly
            if abs(recommended_budget - current_budget) > current_budget * 0.05:  # 5% threshold
                budget_service = self._get_service("CampaignBudgetService")
                
                # Get the budget resource name first
                ga_service = self._get_service("GoogleAdsService")
                query = f"""
                    SELECT campaign_budget.resource_name
                    FROM campaign 
                    WHERE campaign.id = {campaign_id}
                """
                
                response = ga_service.search(customer_id=self.customer_id, query=query)
                budget_resource_name = None
                for row in response:
                    budget_resource_name = row.campaign_budget.resource_name
                    break
                
                if budget_resource_name:
                    operation = self._get_service_operation("CampaignBudgetOperation")
                    budget = operation.update
                    budget.resource_name = budget_resource_name
                    budget.amount_micros = int(recommended_budget * 1_000_000)
                    
                    # Set update mask
                    operation.update_mask = self._get_type("FieldMask")
                    operation.update_mask.paths.append("amount_micros")
                    
                    budget_service.mutate_campaign_budgets(
                        customer_id=self.customer_id,
                        operations=[operation]
                    )
                    
                    return f"Budget optimized for campaign {campaign_id}: ${current_budget:.2f} → ${recommended_budget:.2f}. Reasoning: {'; '.join(reasoning)}"
                else:
                    return f"Could not find budget for campaign {campaign_id}"
            else:
                return f"Budget for campaign {campaign_id} is already optimized (${current_budget:.2f}). Current CPA: ${current_cpa:.2f}, ROAS: {current_roas:.2f}"
            
        except Exception as e:
            return f"Failed to optimize budget: {str(e)}"
    
    def _get_campaign_performance(self, campaign_id: str, days_lookback: int) -> Dict[str, float]:
        """Get campaign performance data."""
        try:
            ga_service = self._get_service("GoogleAdsService")
            
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days_lookback)
            
            query = f"""
                SELECT 
                    campaign.id,
                    campaign_budget.amount_micros,
                    metrics.cost_micros,
                    metrics.conversions,
                    metrics.conversions_value
                FROM campaign 
                WHERE campaign.id = {campaign_id}
                AND segments.date >= '{start_date}'
                AND segments.date <= '{end_date}'
            """
            
            response = ga_service.search(customer_id=self.customer_id, query=query)
            
            total_cost = 0
            total_conversions = 0
            total_value = 0
            budget_amount = 0
            
            for row in response:
                if row.campaign_budget.amount_micros > 0:
                    budget_amount = row.campaign_budget.amount_micros / 1_000_000
                total_cost += row.metrics.cost_micros / 1_000_000
                total_conversions += row.metrics.conversions
                total_value += row.metrics.conversions_value
            
            if total_conversions > 0:
                cpa = total_cost / total_conversions
                roas = total_value / total_cost if total_cost > 0 else 0
            else:
                cpa = 0
                roas = 0
            
            return {
                'budget_amount': budget_amount,
                'cost_per_conversion': cpa,
                'roas': roas,
                'conversions': total_conversions,
                'total_cost': total_cost,
                'total_value': total_value
            }
            
        except Exception as e:
            print(f"Error getting performance data: {e}")
            return {}


class GetBudgetRecommendationsTool(GoogleAdsBaseTool):
    """Tool for getting budget recommendations."""
    
    name: str = "get_budget_recommendations"
    description: str = "Get budget recommendations for a campaign based on performance data"
    args_schema: Type[BaseModel] = GetBudgetRecommendationsInput
    
    def execute(self, campaign_id: str, days_lookback: int = 30) -> str:
        """Get budget recommendations for a campaign."""
        try:
            ga_service = self._get_service("GoogleAdsService")
            
            # Get performance data
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days_lookback)
            
            query = f"""
                SELECT 
                    campaign.id,
                    campaign.name,
                    campaign_budget.amount_micros,
                    metrics.cost_micros,
                    metrics.conversions,
                    metrics.conversions_value,
                    metrics.clicks,
                    metrics.impressions
                FROM campaign 
                WHERE campaign.id = {campaign_id}
                AND segments.date >= '{start_date}'
                AND segments.date <= '{end_date}'
            """
            
            response = ga_service.search(customer_id=self.customer_id, query=query)
            
            recommendations = []
            total_cost = 0
            total_conversions = 0
            total_value = 0
            total_clicks = 0
            total_impressions = 0
            current_budget = 0
            campaign_name = ""
            
            for row in response:
                campaign_name = row.campaign.name
                current_budget = row.campaign_budget.amount_micros / 1_000_000
                total_cost += row.metrics.cost_micros / 1_000_000
                total_conversions += row.metrics.conversions
                total_value += row.metrics.conversions_value
                total_clicks += row.metrics.clicks
                total_impressions += row.metrics.impressions
            
            if total_cost == 0:
                return f"No spend data found for campaign {campaign_id} ({campaign_name}) in the last {days_lookback} days"
            
            # Calculate metrics
            cpa = total_cost / total_conversions if total_conversions > 0 else 0
            roas = total_value / total_cost if total_cost > 0 else 0
            ctr = total_clicks / total_impressions if total_impressions > 0 else 0
            budget_utilization = (total_cost / days_lookback) / current_budget if current_budget > 0 else 0
            
            # Generate recommendations
            if budget_utilization > 0.9:
                recommendations.append("• Budget is being fully utilized - consider increasing to capture more traffic")
            elif budget_utilization < 0.5:
                recommendations.append("• Budget is underutilized - consider reducing or improving ad targeting")
            
            if ctr < 0.02:  # 2%
                recommendations.append("• Low CTR suggests poor ad relevance - optimize ad copy and keywords")
            elif ctr > 0.05:  # 5%
                recommendations.append("• Good CTR indicates strong ad performance - consider increasing budget")
            
            if total_conversions > 0:
                if roas < 2.0:
                    recommendations.append("• Low ROAS - focus on higher-converting keywords and reduce budget")
                elif roas > 4.0:
                    recommendations.append("• High ROAS - increase budget to scale successful campaigns")
                
                if cpa > 50:  # Arbitrary threshold
                    recommendations.append("• High CPA - optimize targeting and bidding strategy")
            else:
                recommendations.append("• No conversions - review landing page, targeting, and conversion tracking")
            
            result = f"""Budget Recommendations for {campaign_name} (Campaign ID: {campaign_id})
            
Performance Summary ({days_lookback} days):
• Current Daily Budget: ${current_budget:.2f}
• Total Spend: ${total_cost:.2f}
• Budget Utilization: {budget_utilization:.1%}
• Conversions: {total_conversions}
• CPA: ${cpa:.2f}
• ROAS: {roas:.2f}
• CTR: {ctr:.2%}

Recommendations:
{chr(10).join(recommendations) if recommendations else '• Campaign performance looks good - continue monitoring'}
"""
            
            return result
            
        except Exception as e:
            return f"Failed to get budget recommendations: {str(e)}"


class SetBudgetStrategyTool(GoogleAdsBaseTool):
    """Tool for setting automated budget strategies."""
    
    name: str = "set_budget_strategy"
    description: str = "Set automated bidding strategy for a campaign (MAXIMIZE_CLICKS, MAXIMIZE_CONVERSIONS, TARGET_CPA, TARGET_ROAS)"
    args_schema: Type[BaseModel] = SetBudgetStrategyInput
    
    def execute(self, campaign_id: str, strategy_type: str, target_value: Optional[float] = None) -> str:
        """Set automated budget strategy for a campaign."""
        try:
            campaign_service = self._get_service("CampaignService")
            operation = self._get_service_operation("CampaignOperation")
            
            campaign = operation.update
            campaign.resource_name = self._get_resource_name("campaigns", campaign_id)
            
            # Set bidding strategy based on type
            if strategy_type == "MAXIMIZE_CLICKS":
                campaign.maximize_clicks = self._get_type("MaximizeClicks")()
                paths = ["maximize_clicks"]
                
            elif strategy_type == "MAXIMIZE_CONVERSIONS":
                campaign.maximize_conversions = self._get_type("MaximizeConversions")()
                paths = ["maximize_conversions"]
                
            elif strategy_type == "TARGET_CPA":
                if not target_value:
                    return "Target CPA value is required for TARGET_CPA strategy"
                campaign.target_cpa = self._get_type("TargetCpa")()
                campaign.target_cpa.target_cpa_micros = int(target_value * 1_000_000)
                paths = ["target_cpa"]
                
            elif strategy_type == "TARGET_ROAS":
                if not target_value:
                    return "Target ROAS value is required for TARGET_ROAS strategy"
                campaign.target_roas = self._get_type("TargetRoas")()
                campaign.target_roas.target_roas = target_value
                paths = ["target_roas"]
                
            else:
                return f"Invalid strategy type: {strategy_type}. Must be one of: MAXIMIZE_CLICKS, MAXIMIZE_CONVERSIONS, TARGET_CPA, TARGET_ROAS"
            
            # Set update mask
            operation.update_mask = self._get_type("FieldMask")
            operation.update_mask.paths.extend(paths)
            
            # Execute the operation
            response = campaign_service.mutate_campaigns(
                customer_id=self.customer_id,
                operations=[operation]
            )
            
            target_info = f" with target {target_value}" if target_value else ""
            return f"Successfully set bidding strategy for campaign {campaign_id} to {strategy_type}{target_info}"
            
        except Exception as e:
            return f"Failed to set budget strategy: {str(e)}"
