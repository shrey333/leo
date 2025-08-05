"""Budget management tools for Google Ads API."""

from typing import Optional, Dict, Any, Type
from pydantic import BaseModel, Field
from .base_tool import GoogleAdsBaseTool, GoogleAdsToolInput


class CreateBudgetInput(GoogleAdsToolInput):
    """Input for creating campaign budgets."""
    name: str = Field(description="Budget name")
    amount_micros: int = Field(description="Budget amount in micros (1 USD = 1,000,000 micros)")
    delivery_method: str = Field(default="STANDARD", description="Budget delivery method (STANDARD, ACCELERATED)")


class CreateBudgetTool(GoogleAdsBaseTool):
    """Tool to create campaign budgets."""
    
    name: str = "create_budget"
    description: str = "Create a new campaign budget"
    args_schema: Type[BaseModel] = CreateBudgetInput
    
    def execute(self, name: str, amount_micros: int, delivery_method: str = "STANDARD") -> str:
        """Create a new campaign budget."""
        
        valid_delivery_methods = ["STANDARD", "ACCELERATED"]
        if delivery_method.upper() not in valid_delivery_methods:
            return f"Invalid delivery method: {delivery_method}. Must be one of: {valid_delivery_methods}"
        
        try:
            budget_service = self._get_service("CampaignBudgetService")
            
            # Create the operation
            operation = self._get_service_operation("CampaignBudgetOperation")
            budget = operation.create
            
            # Set budget properties
            budget.name = name
            budget.amount_micros = amount_micros
            budget.delivery_method = self._get_enum_value("BudgetDeliveryMethodEnum", delivery_method.upper())
            
            # Execute the operation
            response = budget_service.mutate_campaign_budgets(
                customer_id=self.customer_id,
                operations=[operation]
            )
            
            budget_id = response.results[0].resource_name.split('/')[-1]
            amount_dollars = amount_micros / 1_000_000
            
            return f"Successfully created budget '{name}' with ID: {budget_id} (${amount_dollars:.2f} {delivery_method.lower()})"
            
        except Exception as e:
            return f"Failed to create budget: {str(e)}"


class ListBudgetsInput(GoogleAdsToolInput):
    """Input for listing budgets."""
    include_metrics: bool = Field(default=False, description="Include spending metrics")


class ListBudgetsTool(GoogleAdsBaseTool):
    """Tool to list campaign budgets."""
    
    name: str = "list_budgets"
    description: str = "List all campaign budgets"
    args_schema: Type[BaseModel] = ListBudgetsInput
    
    def execute(self, include_metrics: bool = False) -> str:
        """List all campaign budgets."""
        
        try:
            search_service = self._get_service("GoogleAdsService")
            
            # Build query
            if include_metrics:
                query = """
                    SELECT 
                        campaign_budget.id,
                        campaign_budget.name,
                        campaign_budget.amount_micros,
                        campaign_budget.delivery_method,
                        campaign_budget.status,
                        metrics.cost_micros
                    FROM campaign_budget
                    WHERE segments.date DURING LAST_30_DAYS
                """
            else:
                query = """
                    SELECT 
                        campaign_budget.id,
                        campaign_budget.name,
                        campaign_budget.amount_micros,
                        campaign_budget.delivery_method,
                        campaign_budget.status
                    FROM campaign_budget
                """
            
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            budgets = []
            for row in response:
                budget_data = {
                    "id": row.campaign_budget.id,
                    "name": row.campaign_budget.name,
                    "amount_micros": row.campaign_budget.amount_micros,
                    "amount_dollars": row.campaign_budget.amount_micros / 1_000_000,
                    "delivery_method": row.campaign_budget.delivery_method.name,
                    "status": row.campaign_budget.status.name
                }
                
                if include_metrics and hasattr(row, 'metrics'):
                    budget_data["spent_micros"] = row.metrics.cost_micros
                    budget_data["spent_dollars"] = row.metrics.cost_micros / 1_000_000
                    budget_data["utilization"] = (row.metrics.cost_micros / row.campaign_budget.amount_micros) * 100 if row.campaign_budget.amount_micros > 0 else 0
                
                budgets.append(budget_data)
            
            if not budgets:
                return "No budgets found."
            
            # Format output
            result = f"Found {len(budgets)} budgets:\n"
            result += "=" * 50 + "\n\n"
            
            for budget in budgets:
                result += f"Budget: {budget['name']} (ID: {budget['id']})\n"
                result += f"Amount: ${budget['amount_dollars']:.2f} ({budget['delivery_method'].lower()})\n"
                result += f"Status: {budget['status']}\n"
                
                if include_metrics and "spent_dollars" in budget:
                    result += f"Spent: ${budget['spent_dollars']:.2f} ({budget['utilization']:.1f}% utilized)\n"
                
                result += "-" * 50 + "\n"
            
            return result
            
        except Exception as e:
            return f"Failed to list budgets: {str(e)}"


class UpdateBudgetInput(GoogleAdsToolInput):
    """Input for updating budget amount."""
    budget_id: str = Field(description="Budget ID to update")
    amount_micros: int = Field(description="New budget amount in micros")


class UpdateBudgetTool(GoogleAdsBaseTool):
    """Tool to update budget amounts."""
    
    name: str = "update_budget"
    description: str = "Update the amount of an existing budget"
    args_schema: Type[BaseModel] = UpdateBudgetInput
    
    def execute(self, budget_id: str, amount_micros: int) -> str:
        """Update the budget amount."""
        
        try:
            budget_service = self._get_service("CampaignBudgetService")
            
            # Create the operation
            operation = self._get_service_operation("CampaignBudgetOperation")
            budget = operation.update
            
            # Handle resource name - check if it's already in full format or just an ID
            if budget_id.startswith("customers/"):
                # Already a full resource name
                budget.resource_name = budget_id
            elif budget_id.startswith("campaignBudgets/"):
                # Has prefix but not full format - extract ID only
                actual_id = budget_id.split("/")[-1]
                budget.resource_name = self._get_resource_name("campaign_budget", actual_id)
            else:
                # Just an ID
                budget.resource_name = self._get_resource_name("campaign_budget", budget_id)
            
            budget.amount_micros = amount_micros
            
            # Set the update mask
            operation.update_mask.paths.append("amount_micros")
            
            # Execute the operation
            response = budget_service.mutate_campaign_budgets(
                customer_id=self.customer_id,
                operations=[operation]
            )
            
            amount_dollars = amount_micros / 1_000_000
            return f"Successfully updated budget {budget_id} to ${amount_dollars:.2f}"
            
        except Exception as e:
            return f"Failed to update budget: {str(e)}"


class GetBudgetUtilizationInput(GoogleAdsToolInput):
    """Input for getting budget utilization."""
    date_range: str = Field(default="LAST_30_DAYS", description="Date range for analysis")
    threshold: float = Field(default=80.0, description="Utilization threshold percentage")


class GetBudgetUtilizationTool(GoogleAdsBaseTool):
    """Tool to analyze budget utilization and identify over/under-spending."""
    
    name: str = "get_budget_utilization"
    description: str = "Analyze budget utilization and identify spending patterns"
    args_schema: Type[BaseModel] = GetBudgetUtilizationInput
    
    def execute(self, date_range: str = "LAST_30_DAYS", threshold: float = 80.0) -> str:
        """Analyze budget utilization."""
        
        try:
            search_service = self._get_service("GoogleAdsService")
            
            # Get budget utilization data
            query = f"""
                SELECT 
                    campaign_budget.id,
                    campaign_budget.name,
                    campaign_budget.amount_micros,
                    campaign.id,
                    campaign.name,
                    metrics.cost_micros
                FROM campaign
                WHERE segments.date DURING {date_range}
            """
            
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            budget_data = {}
            for row in response:
                budget_id = row.campaign_budget.id
                if budget_id not in budget_data:
                    budget_data[budget_id] = {
                        "name": row.campaign_budget.name,
                        "amount_micros": row.campaign_budget.amount_micros,
                        "amount_dollars": row.campaign_budget.amount_micros / 1_000_000,
                        "spent_micros": 0,
                        "campaigns": []
                    }
                
                budget_data[budget_id]["spent_micros"] += row.metrics.cost_micros
                budget_data[budget_id]["campaigns"].append({
                    "id": row.campaign.id,
                    "name": row.campaign.name,
                    "spent": row.metrics.cost_micros / 1_000_000
                })
            
            if not budget_data:
                return "No budget data found for the specified period."
            
            # Analyze utilization
            over_budget = []
            under_budget = []
            normal_budget = []
            
            for budget_id, data in budget_data.items():
                data["spent_dollars"] = data["spent_micros"] / 1_000_000
                data["utilization"] = (data["spent_micros"] / data["amount_micros"]) * 100 if data["amount_micros"] > 0 else 0
                
                if data["utilization"] > 100:
                    over_budget.append((budget_id, data))
                elif data["utilization"] < threshold:
                    under_budget.append((budget_id, data))
                else:
                    normal_budget.append((budget_id, data))
            
            # Format output
            result = f"Budget Utilization Analysis ({date_range}):\n"
            result += "=" * 60 + "\n\n"
            
            if over_budget:
                result += f"🔴 OVER BUDGET ({len(over_budget)} budgets):\n"
                for budget_id, data in over_budget:
                    result += f"• {data['name']} (ID: {budget_id})\n"
                    result += f"  Budget: ${data['amount_dollars']:.2f} | Spent: ${data['spent_dollars']:.2f}\n"
                    result += f"  Utilization: {data['utilization']:.1f}% (${data['spent_dollars'] - data['amount_dollars']:.2f} over)\n"
                    result += f"  Campaigns: {len(data['campaigns'])}\n\n"
            
            if under_budget:
                result += f"🟡 UNDER-UTILIZED ({len(under_budget)} budgets, <{threshold}%):\n"
                for budget_id, data in under_budget:
                    result += f"• {data['name']} (ID: {budget_id})\n"
                    result += f"  Budget: ${data['amount_dollars']:.2f} | Spent: ${data['spent_dollars']:.2f}\n"
                    result += f"  Utilization: {data['utilization']:.1f}% (${data['amount_dollars'] - data['spent_dollars']:.2f} remaining)\n"
                    result += f"  Campaigns: {len(data['campaigns'])}\n\n"
            
            if normal_budget:
                result += f"🟢 NORMAL UTILIZATION ({len(normal_budget)} budgets):\n"
                for budget_id, data in normal_budget:
                    result += f"• {data['name']}: {data['utilization']:.1f}% (${data['spent_dollars']:.2f}/${data['amount_dollars']:.2f})\n"
            
            # Summary
            total_budgets = len(budget_data)
            total_budget_amount = sum(data["amount_dollars"] for data in budget_data.values())
            total_spent = sum(data["spent_dollars"] for data in budget_data.values())
            overall_utilization = (total_spent / total_budget_amount) * 100 if total_budget_amount > 0 else 0
            
            result += f"\n📊 SUMMARY:\n"
            result += f"Total Budgets: {total_budgets}\n"
            result += f"Total Budget Amount: ${total_budget_amount:.2f}\n"
            result += f"Total Spent: ${total_spent:.2f}\n"
            result += f"Overall Utilization: {overall_utilization:.1f}%\n"
            
            return result
            
        except Exception as e:
            return f"Failed to analyze budget utilization: {str(e)}"


class RecommendBudgetAdjustmentsInput(GoogleAdsToolInput):
    """Input for budget adjustment recommendations."""
    date_range: str = Field(default="LAST_30_DAYS", description="Date range for analysis")
    performance_metric: str = Field(default="cost_per_conversion", description="Metric to optimize for")


class RecommendBudgetAdjustmentsTool(GoogleAdsBaseTool):
    """Tool to recommend budget adjustments based on performance."""
    
    name: str = "recommend_budget_adjustments"
    description: str = "Recommend budget adjustments based on campaign performance"
    args_schema: Type[BaseModel] = RecommendBudgetAdjustmentsInput
    
    def execute(self, date_range: str = "LAST_30_DAYS", 
                performance_metric: str = "cost_per_conversion") -> str:
        """Recommend budget adjustments based on performance."""
        
        try:
            search_service = self._get_service("GoogleAdsService")
            
            # Get campaign performance data with budget info
            query = f"""
                SELECT 
                    campaign.id,
                    campaign.name,
                    campaign_budget.id,
                    campaign_budget.name,
                    campaign_budget.amount_micros,
                    metrics.cost_micros,
                    metrics.conversions,
                    metrics.cost_per_conversion,
                    metrics.clicks,
                    metrics.impressions,
                    metrics.ctr
                FROM campaign
                WHERE segments.date DURING {date_range}
                AND metrics.cost_micros > 0
                ORDER BY metrics.cost_micros DESC
            """
            
            response = search_service.search(customer_id=self.customer_id, query=query)
            
            campaigns = []
            for row in response:
                campaign_data = {
                    "id": row.campaign.id,
                    "name": row.campaign.name,
                    "budget_id": row.campaign_budget.id,
                    "budget_name": row.campaign_budget.name,
                    "budget_amount": row.campaign_budget.amount_micros / 1_000_000,
                    "cost": row.metrics.cost_micros / 1_000_000,
                    "conversions": row.metrics.conversions,
                    "cost_per_conversion": row.metrics.cost_per_conversion / 1_000_000,
                    "clicks": row.metrics.clicks,
                    "impressions": row.metrics.impressions,
                    "ctr": row.metrics.ctr * 100
                }
                campaigns.append(campaign_data)
            
            if not campaigns:
                return "No campaign performance data found for analysis."
            
            # Analyze performance and make recommendations
            recommendations = {
                "increase_budget": [],
                "decrease_budget": [],
                "maintain_budget": []
            }
            
            # Calculate performance benchmarks
            if performance_metric == "cost_per_conversion":
                # Find campaigns with good conversion efficiency
                valid_campaigns = [c for c in campaigns if c["conversions"] > 0]
                if valid_campaigns:
                    avg_cpc = sum(c["cost_per_conversion"] for c in valid_campaigns) / len(valid_campaigns)
                    
                    for campaign in valid_campaigns:
                        if campaign["cost_per_conversion"] < avg_cpc * 0.8:  # 20% better than average
                            recommendations["increase_budget"].append({
                                "campaign": campaign,
                                "reason": f"Low cost per conversion (${campaign['cost_per_conversion']:.2f} vs avg ${avg_cpc:.2f})",
                                "suggested_increase": "20-30%"
                            })
                        elif campaign["cost_per_conversion"] > avg_cpc * 1.5:  # 50% worse than average
                            recommendations["decrease_budget"].append({
                                "campaign": campaign,
                                "reason": f"High cost per conversion (${campaign['cost_per_conversion']:.2f} vs avg ${avg_cpc:.2f})",
                                "suggested_decrease": "15-25%"
                            })
                        else:
                            recommendations["maintain_budget"].append(campaign)
            
            # Budget utilization analysis
            budget_utilization = {}
            for campaign in campaigns:
                budget_id = campaign["budget_id"]
                if budget_id not in budget_utilization:
                    budget_utilization[budget_id] = {
                        "budget_name": campaign["budget_name"],
                        "amount": campaign["budget_amount"],
                        "spent": 0
                    }
                budget_utilization[budget_id]["spent"] += campaign["cost"]
            
            # Format recommendations
            result = f"Budget Adjustment Recommendations ({date_range}):\n"
            result += "=" * 70 + "\n\n"
            
            if recommendations["increase_budget"]:
                result += "💰 INCREASE BUDGET RECOMMENDATIONS:\n"
                for rec in recommendations["increase_budget"]:
                    campaign = rec["campaign"]
                    result += f"• {campaign['name']} (ID: {campaign['id']})\n"
                    result += f"  Current Budget: ${campaign['budget_amount']:.2f}\n"
                    result += f"  Reason: {rec['reason']}\n"
                    result += f"  Suggested Increase: {rec['suggested_increase']}\n"
                    result += f"  Performance: {campaign['conversions']} conversions, {campaign['ctr']:.2f}% CTR\n\n"
            
            if recommendations["decrease_budget"]:
                result += "📉 DECREASE BUDGET RECOMMENDATIONS:\n"
                for rec in recommendations["decrease_budget"]:
                    campaign = rec["campaign"]
                    result += f"• {campaign['name']} (ID: {campaign['id']})\n"
                    result += f"  Current Budget: ${campaign['budget_amount']:.2f}\n"
                    result += f"  Reason: {rec['reason']}\n"
                    result += f"  Suggested Decrease: {rec['suggested_decrease']}\n"
                    result += f"  Performance: {campaign['conversions']} conversions, {campaign['ctr']:.2f}% CTR\n\n"
            
            # Budget utilization insights
            result += "📊 BUDGET UTILIZATION INSIGHTS:\n"
            for budget_id, data in budget_utilization.items():
                utilization = (data["spent"] / data["amount"]) * 100 if data["amount"] > 0 else 0
                result += f"• {data['budget_name']}: {utilization:.1f}% utilized "
                result += f"(${data['spent']:.2f} / ${data['amount']:.2f})\n"
            
            result += f"\nAnalyzed {len(campaigns)} campaigns across {len(budget_utilization)} budgets."
            
            return result
            
        except Exception as e:
            return f"Failed to recommend budget adjustments: {str(e)}"
