"""
Google Ads API Location Targeting Tools

This module provides tools for managing geographic targeting in Google Ads campaigns,
including adding, removing, listing, and searching for location targets.

Based on Google Ads API documentation for LocationInfo criteria.
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from google.ads.googleads.v20.enums import CriterionTypeEnum
from .base_tool import GoogleAdsBaseTool


class AddLocationTargetingInput(BaseModel):
    """Input schema for AddLocationTargetingTool."""
    campaign_id: str = Field(description="Campaign ID to add location targeting to")
    location_ids: List[str] = Field(description="List of geo target constant IDs")
    bid_modifier: float = Field(default=1.0, description="Bid modifier for location targeting (0.1 to 10.0)")
    negative: bool = Field(default=False, description="Whether this is negative targeting (exclusion)")


class AddLocationTargetingTool(GoogleAdsBaseTool):
    """Tool for adding location targeting to campaigns."""

    name: str = "add_location_targeting"
    description: str = "Add location targeting to a Google Ads campaign"
    args_schema: type[BaseModel] = AddLocationTargetingInput

    def execute(
        self, campaign_id: str, location_ids: List[str], bid_modifier: float = 1.0, negative: bool = False
    ) -> str:
        """Add location targeting to a campaign."""
        try:
            # Validate inputs
            if not campaign_id or not location_ids:
                return "Error: campaign_id and location_ids are required"
            
            if not (0.1 <= bid_modifier <= 10.0):
                return "Error: bid_modifier must be between 0.1 and 10.0"
            
            operations = []

            for location_id in location_ids:
                operation = self.ads_client.get_type("CampaignCriterionOperation")
                criterion = operation.create

                # Set campaign resource name
                campaign_service = self.ads_client.get_service("CampaignService")
                criterion.campaign = campaign_service.campaign_path(self.customer_id, campaign_id)

                # Set location targeting
                geo_service = self.ads_client.get_service("GeoTargetConstantService")
                criterion.location.geo_target_constant = geo_service.geo_target_constant_path(location_id)

                # Set criterion type (use enum value directly)
                criterion.type_ = CriterionTypeEnum.CriterionType.LOCATION

                # Set negative targeting if specified
                criterion.negative = negative

                # Set bid modifier only for positive targeting
                if not negative and bid_modifier != 1.0:
                    criterion.bid_modifier = bid_modifier

                operations.append(operation)

            # Execute the operations
            campaign_criterion_service = self.ads_client.get_service("CampaignCriterionService")
            response = campaign_criterion_service.mutate_campaign_criteria(
                customer_id=self.customer_id, operations=operations
            )

            targeting_type = "negative" if negative else "positive"
            results = [f"{result.resource_name}" for result in response.results]
            
            return f"Successfully added {len(results)} {targeting_type} location targets to campaign {campaign_id}. Resource names: {', '.join(results)}"

        except Exception as e:
            error_msg = str(e)
            if "DUPLICATE_CRITERION" in error_msg:
                return f"Error: Some location criteria already exist for campaign {campaign_id}"
            elif "INVALID_CAMPAIGN_ID" in error_msg:
                return f"Error: Campaign {campaign_id} not found"
            elif "INVALID_GEO_TARGET_CONSTANT" in error_msg:
                return f"Error: Invalid location IDs provided: {location_ids}"
            else:
                return f"Failed to add location targeting: {error_msg}"


class RemoveLocationTargetingInput(BaseModel):
    """Input schema for RemoveLocationTargetingTool."""
    campaign_id: str = Field(description="Campaign ID to remove location targeting from")
    location_ids: List[str] = Field(description="List of geo target constant IDs to remove")


class RemoveLocationTargetingTool(GoogleAdsBaseTool):
    """Tool for removing location targeting from campaigns."""

    name: str = "remove_location_targeting"
    description: str = "Remove location targeting from a Google Ads campaign"
    args_schema: type[BaseModel] = RemoveLocationTargetingInput

    def execute(self, campaign_id: str, location_ids: List[str]) -> str:
        """Remove location targeting from a campaign."""
        try:
            # Validate inputs
            if not campaign_id or not location_ids:
                return "Error: campaign_id and location_ids are required"
            
            # First, get existing campaign criteria to find the correct resource names
            ga_service = self.ads_client.get_service("GoogleAdsService")

            # Build query to find location criteria
            campaign_resource_name = f"customers/{self.customer_id}/campaigns/{campaign_id}"
            
            query = f"""
                SELECT 
                    campaign_criterion.resource_name,
                    campaign_criterion.criterion_id,
                    campaign_criterion.location.geo_target_constant
                FROM campaign_criterion 
                WHERE campaign_criterion.campaign = '{campaign_resource_name}'
                AND campaign_criterion.type = LOCATION
                AND campaign_criterion.status != REMOVED
            """

            try:
                response = ga_service.search(customer_id=self.customer_id, query=query)
            except Exception as query_error:
                return f"Error querying campaign criteria: {str(query_error)}"

            # Find criteria matching the location IDs to remove
            criteria_to_remove = []
            found_location_ids = []
            
            for row in response:
                criterion = row.campaign_criterion
                if criterion.location and criterion.location.geo_target_constant:
                    # Extract location ID from resource name (format: geoTargetConstants/{id})
                    geo_constant_parts = criterion.location.geo_target_constant.split("/")
                    if len(geo_constant_parts) >= 2:
                        current_location_id = geo_constant_parts[-1]
                        if current_location_id in location_ids:
                            criteria_to_remove.append(criterion.resource_name)
                            found_location_ids.append(current_location_id)

            if not criteria_to_remove:
                return f"No location targeting found for location IDs: {', '.join(location_ids)} in campaign {campaign_id}"

            # Create remove operations
            operations = []
            for resource_name in criteria_to_remove:
                operation = self.ads_client.get_type("CampaignCriterionOperation")
                operation.remove = resource_name
                operations.append(operation)

            # Execute the operations
            campaign_criterion_service = self.ads_client.get_service("CampaignCriterionService")
            response = campaign_criterion_service.mutate_campaign_criteria(
                customer_id=self.customer_id, operations=operations
            )

            removed_count = len(response.results)
            return f"Successfully removed {removed_count} location targets (location IDs: {', '.join(found_location_ids)}) from campaign {campaign_id}"

        except Exception as e:
            error_msg = str(e)
            if "INVALID_CAMPAIGN_ID" in error_msg:
                return f"Error: Campaign {campaign_id} not found"
            elif "CRITERION_ID_AND_TYPE_MISMATCH" in error_msg:
                return f"Error: Invalid criterion type or ID mismatch"
            else:
                return f"Failed to remove location targeting: {error_msg}"


class ListLocationTargetingInput(BaseModel):
    """Input schema for ListLocationTargetingTool."""
    campaign_id: str = Field(description="Campaign ID to list location targeting for")


class ListLocationTargetingTool(GoogleAdsBaseTool):
    """Tool for listing location targeting for campaigns."""

    name: str = "list_location_targeting"
    description: str = "List location targeting for a Google Ads campaign"
    args_schema: type[BaseModel] = ListLocationTargetingInput

    def execute(self, campaign_id: str) -> str:
        """List location targeting for a campaign."""
        try:
            # Validate input
            if not campaign_id:
                return "Error: campaign_id is required"
            
            ga_service = self.ads_client.get_service("GoogleAdsService")

            # Build resource name and query
            campaign_resource_name = f"customers/{self.customer_id}/campaigns/{campaign_id}"
            
            query = f"""
                SELECT 
                    campaign_criterion.campaign,
                    campaign_criterion.criterion_id,
                    campaign_criterion.location.geo_target_constant,
                    campaign_criterion.bid_modifier,
                    campaign_criterion.negative,
                    campaign_criterion.status
                FROM campaign_criterion 
                WHERE campaign_criterion.campaign = '{campaign_resource_name}'
                AND campaign_criterion.type = LOCATION
                AND campaign_criterion.status != REMOVED
            """

            try:
                response = ga_service.search(customer_id=self.customer_id, query=query)
            except Exception as query_error:
                return f"Error querying campaign criteria: {str(query_error)}"

            locations = []
            for row in response:
                criterion = row.campaign_criterion

                # Extract location ID from geo_target_constant
                location_id = "Unknown"
                if criterion.location and criterion.location.geo_target_constant:
                    geo_constant_parts = criterion.location.geo_target_constant.split("/")
                    if len(geo_constant_parts) >= 2:
                        location_id = geo_constant_parts[-1]

                location_info = {
                    "location_id": location_id,
                    "criterion_id": criterion.criterion_id,
                    "bid_modifier": criterion.bid_modifier,
                    "negative": criterion.negative,
                    "status": criterion.status.name,
                }
                locations.append(location_info)

            if not locations:
                return f"No location targeting found for campaign {campaign_id}"

            # Group by positive and negative
            positive_locations = [loc for loc in locations if not loc["negative"]]
            negative_locations = [loc for loc in locations if loc["negative"]]

            result_lines = [f"Location targeting for campaign {campaign_id}:"]
            
            if positive_locations:
                result_lines.append("\nPositive targeting (included locations):")
                for loc in positive_locations:
                    result_lines.append(
                        f"  • Location ID: {loc['location_id']}, "
                        f"Criterion ID: {loc['criterion_id']}, "
                        f"Bid Modifier: {loc['bid_modifier']}, "
                        f"Status: {loc['status']}"
                    )
            
            if negative_locations:
                result_lines.append("\nNegative targeting (excluded locations):")
                for loc in negative_locations:
                    result_lines.append(
                        f"  • Location ID: {loc['location_id']}, "
                        f"Criterion ID: {loc['criterion_id']}, "
                        f"Status: {loc['status']}"
                    )

            return "\n".join(result_lines)

        except Exception as e:
            error_msg = str(e)
            if "INVALID_CAMPAIGN_ID" in error_msg:
                return f"Error: Campaign {campaign_id} not found"
            else:
                return f"Failed to list location targeting: {error_msg}"


class SearchGeoTargetsInput(BaseModel):
    """Input schema for SearchGeoTargetsTool."""
    query: str = Field(description="Search query for geo targets (location name)")
    country_code: str = Field(default="US", description="Country code to filter results (e.g., US, CA, GB)")
    max_results: int = Field(default=20, description="Maximum number of results to return")


class SearchGeoTargetsTool(GoogleAdsBaseTool):
    """Tool for searching geo target constants."""

    name: str = "search_geo_targets"
    description: str = "Search for geo target constants by name or location"
    args_schema: type[BaseModel] = SearchGeoTargetsInput

    def execute(self, query: str, country_code: str = "US", max_results: int = 20) -> str:
        """Search for geo target constants."""
        try:
            # Validate inputs
            if not query or not query.strip():
                return "Error: search query is required"
            
            if max_results <= 0 or max_results > 100:
                return "Error: max_results must be between 1 and 100"
            
            # Use the GeoTargetConstantService to suggest geo targets
            geo_service = self.ads_client.get_service("GeoTargetConstantService")
            
            request = self.ads_client.get_type("SuggestGeoTargetConstantsRequest")
            request.locale = "en"
            request.country_code = country_code.upper()
            
            # Create location names suggestion
            location_names = request.location_names
            location_names.names.append(query.strip())

            try:
                response = geo_service.suggest_geo_target_constants(request=request)
            except Exception as api_error:
                return f"Error calling geo target service: {str(api_error)}"

            results = []
            count = 0

            for suggestion in response.geo_target_constant_suggestions:
                if count >= max_results:
                    break

                geo_constant = suggestion.geo_target_constant

                # Extract ID from resource name
                geo_id = "Unknown"
                if geo_constant.resource_name:
                    parts = geo_constant.resource_name.split("/")
                    if len(parts) >= 2:
                        geo_id = parts[-1]

                # Build result line with available information
                result_parts = [
                    f"Name: {geo_constant.name}",
                    f"ID: {geo_id}",
                    f"Country: {geo_constant.country_code}",
                    f"Type: {geo_constant.target_type}"
                ]
                
                # Add canonical name if different from name
                if hasattr(geo_constant, 'canonical_name') and geo_constant.canonical_name != geo_constant.name:
                    result_parts.append(f"Canonical: {geo_constant.canonical_name}")
                
                result_line = f"• {' | '.join(result_parts)}"
                results.append(result_line)
                count += 1

            if not results:
                return f"No geo targets found for query: '{query}' in country: {country_code}"

            header = f"Found {len(results)} geo targets for '{query}' in {country_code}:"
            return f"{header}\n" + "\n".join(results)

        except Exception as e:
            error_msg = str(e)
            if "INVALID_COUNTRY_CODE" in error_msg:
                return f"Error: Invalid country code '{country_code}'. Use ISO 2-letter codes (e.g., US, CA, GB)"
            elif "INVALID_LOCALE" in error_msg:
                return f"Error: Invalid locale. Using 'en' as default"
            else:
                return f"Failed to search geo targets: {error_msg}"
