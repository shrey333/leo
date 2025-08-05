"""
Google Ads API Demographic Targeting Tools

This module provides tools for managing demographic targeting in Google Ads campaigns,
including age range, gender, parental status, and income range targeting.

Based on Google Ads API documentation:
- AgeRangeInfo: Target specific age ranges (default: all ages included)
- GenderInfo: Target specific genders (default: all genders included)  
- ParentalStatusInfo: Target parental status (default: all included)
- IncomeRangeInfo: Target income ranges (default: all included)

Important targeting rules:
- Campaign level: ALL demographics only support NEGATIVE targeting (exclusion)
- Ad group level: All demographics can be positive or negative targeting
- For positive demographic targeting, must target at ad group level
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from google.ads.googleads.v20.enums import (
    AgeRangeTypeEnum,
    GenderTypeEnum,
    ParentalStatusTypeEnum,
    IncomeRangeTypeEnum,
    CriterionTypeEnum,
)
from .base_tool import GoogleAdsBaseTool


class AddDemographicTargetingInput(BaseModel):
    """Input for AddDemographicTargetingTool."""

    campaign_id: str = Field(description="Campaign ID to add demographic targeting to")
    ad_group_id: Optional[str] = Field(
        default=None, description="Ad group ID (optional, for ad group level targeting)"
    )
    age_ranges: Optional[List[str]] = Field(
        default=None,
        description="List of age ranges (e.g., AGE_RANGE_25_34, AGE_RANGE_35_44)",
    )
    genders: Optional[List[str]] = Field(
        default=None, description="List of genders (MALE, FEMALE, UNDETERMINED)"
    )
    parental_statuses: Optional[List[str]] = Field(
        default=None,
        description="List of parental statuses (PARENT, NOT_A_PARENT, UNDETERMINED)",
    )
    income_ranges: Optional[List[str]] = Field(
        default=None,
        description="List of income ranges (e.g., INCOME_RANGE_0_50, INCOME_RANGE_50_60)",
    )
    bid_modifier: float = Field(
        default=1.0, description="Bid modifier (only for ad group level, 0.1 to 10.0)"
    )
    negative: bool = Field(
        default=False, description="Whether this is negative targeting (exclusion)"
    )


class AddDemographicTargetingTool(GoogleAdsBaseTool):
    """Add demographic targeting to a campaign or ad group."""

    name: str = "add_demographic_targeting"
    description: str = (
        "Add demographic targeting (age, gender, parental status, income) to a campaign or ad group"
    )
    args_schema: type[BaseModel] = AddDemographicTargetingInput

    def execute(
        self,
        campaign_id: str,
        ad_group_id: Optional[str] = None,
        age_ranges: Optional[List[str]] = None,
        genders: Optional[List[str]] = None,
        parental_statuses: Optional[List[str]] = None,
        income_ranges: Optional[List[str]] = None,
        bid_modifier: float = 1.0,
        negative: bool = False,
    ) -> str:
        """Add demographic targeting criteria."""
        try:
            # Validate inputs
            if not campaign_id:
                return "Error: campaign_id is required"

            if not any([age_ranges, genders, parental_statuses, income_ranges]):
                return "Error: At least one demographic criteria must be specified"

            if bid_modifier != 1.0 and not (0.1 <= bid_modifier <= 10.0):
                return "Error: bid_modifier must be between 0.1 and 10.0"

            operations = []
            results = []

            # Determine if targeting campaign or ad group level
            is_ad_group_level = ad_group_id is not None

            # Campaign level targeting rules validation and auto-adjustment
            if not is_ad_group_level and not negative:
                # At campaign level, ALL demographics only support negative targeting
                # For positive targeting, must use ad group level
                if age_ranges or genders or parental_statuses or income_ranges:
                    # Try to find an ad group in this campaign to use instead
                    ad_groups = self._get_campaign_ad_groups(campaign_id)
                    if ad_groups:
                        # Use the first available ad group
                        ad_group_id = ad_groups[0]["id"]
                        is_ad_group_level = True
                        results.append(
                            f"Note: Automatically targeting ad group {ad_group_id} instead of campaign level for positive demographic targeting (campaign level only supports negative/exclusion targeting)"
                        )
                    else:
                        return "Error: At campaign level, only negative targeting is supported for all demographics. Use negative=True for exclusion or specify ad_group_id for positive targeting. No ad groups found in campaign to auto-target."

            # Age range targeting (can be positive at both levels)
            if age_ranges:
                for age_range in age_ranges:
                    operation = self._create_demographic_operation(
                        campaign_id,
                        ad_group_id if is_ad_group_level else None,
                        "age_range",
                        age_range,
                        bid_modifier,
                        negative,
                        is_ad_group_level,
                    )
                    if operation:
                        operations.append(operation)
                        results.append(f"Age range: {age_range}")

            # Gender targeting
            if genders:
                for gender in genders:
                    operation = self._create_demographic_operation(
                        campaign_id,
                        ad_group_id if is_ad_group_level else None,
                        "gender",
                        gender,
                        bid_modifier,
                        negative,
                        is_ad_group_level,
                    )
                    if operation:
                        operations.append(operation)
                        results.append(f"Gender: {gender}")

            # Parental status targeting
            if parental_statuses:
                for parental_status in parental_statuses:
                    operation = self._create_demographic_operation(
                        campaign_id,
                        ad_group_id if is_ad_group_level else None,
                        "parental_status",
                        parental_status,
                        bid_modifier,
                        negative,
                        is_ad_group_level,
                    )
                    if operation:
                        operations.append(operation)
                        results.append(f"Parental status: {parental_status}")

            # Income range targeting
            if income_ranges:
                for income_range in income_ranges:
                    operation = self._create_demographic_operation(
                        campaign_id,
                        ad_group_id if is_ad_group_level else None,
                        "income_range",
                        income_range,
                        bid_modifier,
                        negative,
                        is_ad_group_level,
                    )
                    if operation:
                        operations.append(operation)
                        results.append(f"Income range: {income_range}")

            if not operations:
                return "Error: No valid demographic criteria operations created"
            
            # Execute operations
            if is_ad_group_level:
                service = self.ads_client.get_service("AdGroupCriterionService")
                response = service.mutate_ad_group_criteria(
                    customer_id=self.customer_id, operations=operations
                )
                target_level = f"ad group {ad_group_id if ad_group_id else 'auto-selected'}"
            else:
                service = self.ads_client.get_service("CampaignCriterionService")
                response = service.mutate_campaign_criteria(
                    customer_id=self.customer_id, operations=operations
                )
                target_level = f"campaign {campaign_id}"
            
            targeting_type = "negative" if negative else "positive"
            return f"Successfully added {len(response.results)} {targeting_type} demographic criteria to {target_level}: {', '.join(results)}"

        except Exception as e:
            error_msg = str(e)
            if "DUPLICATE_CRITERION" in error_msg:
                return f"Error: Some demographic criteria already exist"
            elif "INVALID_CAMPAIGN_ID" in error_msg:
                return f"Error: Campaign {campaign_id} not found"
            elif "INVALID_ADGROUP_ID" in error_msg:
                return f"Error: Ad group {ad_group_id} not found"
            else:
                return f"Failed to add demographic targeting: {error_msg}"

    def _create_demographic_operation(
        self,
        campaign_id: str,
        ad_group_id: Optional[str],
        demo_type: str,
        demo_value: str,
        bid_modifier: float,
        negative: bool,
        is_ad_group_level: bool,
    ):
        """Create a demographic targeting operation."""
        try:
            if is_ad_group_level:
                operation = self.ads_client.get_type("AdGroupCriterionOperation")
                criterion = operation.create

                # Set ad group
                ad_group_service = self.ads_client.get_service("AdGroupService")
                criterion.ad_group = ad_group_service.ad_group_path(
                    self.customer_id, ad_group_id
                )
            else:
                operation = self.ads_client.get_type("CampaignCriterionOperation")
                criterion = operation.create

                # Set campaign
                campaign_service = self.ads_client.get_service("CampaignService")
                criterion.campaign = campaign_service.campaign_path(
                    self.customer_id, campaign_id
                )

            # Set negative targeting only if it's negative
            # For positive targeting, don't set the negative field at all
            if negative:
                criterion.negative = True

            # Set bid modifier only for positive ad group level targeting
            if is_ad_group_level and not negative and bid_modifier != 1.0:
                criterion.bid_modifier = bid_modifier

            # Set the appropriate demographic criterion
            if demo_type == "age_range":
                criterion.age_range.type_ = getattr(
                    AgeRangeTypeEnum.AgeRangeType, demo_value
                )
                criterion.type_ = CriterionTypeEnum.CriterionType.AGE_RANGE
            elif demo_type == "gender":
                criterion.gender.type_ = getattr(GenderTypeEnum.GenderType, demo_value)
                criterion.type_ = CriterionTypeEnum.CriterionType.GENDER
            elif demo_type == "parental_status":
                criterion.parental_status.type_ = getattr(
                    ParentalStatusTypeEnum.ParentalStatusType, demo_value
                )
                criterion.type_ = CriterionTypeEnum.CriterionType.PARENTAL_STATUS
            elif demo_type == "income_range":
                criterion.income_range.type_ = getattr(
                    IncomeRangeTypeEnum.IncomeRangeType, demo_value
                )
                criterion.type_ = CriterionTypeEnum.CriterionType.INCOME_RANGE
            else:
                return None

            return operation

        except AttributeError:
            # Invalid enum value
            return None
        except Exception:
            return None

    def _get_campaign_ad_groups(self, campaign_id: str):
        """Get ad groups for a campaign."""
        try:
            search_service = self.ads_client.get_service("GoogleAdsService")
            query = f"""
                SELECT 
                    ad_group.id,
                    ad_group.name,
                    ad_group.status
                FROM ad_group 
                WHERE campaign.id = {campaign_id}
                AND ad_group.status IN ('ENABLED', 'PAUSED')
                LIMIT 10
            """

            search_request = self.ads_client.get_type("SearchGoogleAdsRequest")
            search_request.customer_id = self.customer_id
            search_request.query = query

            response = search_service.search(request=search_request)

            ad_groups = []
            for row in response:
                ad_groups.append(
                    {
                        "id": str(row.ad_group.id),
                        "name": row.ad_group.name,
                        "status": row.ad_group.status.name,
                    }
                )

            return ad_groups
        except Exception:
            return []


class RemoveDemographicTargetingInput(BaseModel):
    """Input for RemoveDemographicTargetingTool."""

    campaign_id: str = Field(
        description="Campaign ID to remove demographic targeting from"
    )
    ad_group_id: Optional[str] = Field(
        default=None, description="Ad group ID (optional, for ad group level targeting)"
    )
    criterion_ids: List[str] = Field(description="List of criterion IDs to remove")


class RemoveDemographicTargetingTool(GoogleAdsBaseTool):
    """Remove demographic targeting from a campaign or ad group."""

    name: str = "remove_demographic_targeting"
    description: str = (
        "Remove demographic targeting criteria from a campaign or ad group"
    )
    args_schema: type[BaseModel] = RemoveDemographicTargetingInput

    def execute(
        self,
        campaign_id: str,
        criterion_ids: List[str],
        ad_group_id: Optional[str] = None,
    ) -> str:
        """Remove demographic targeting criteria."""
        try:
            if not campaign_id:
                return "Error: campaign_id is required"

            if not criterion_ids:
                return "Error: criterion_ids list cannot be empty"

            is_ad_group_level = ad_group_id is not None
            operations = []

            for criterion_id in criterion_ids:
                if is_ad_group_level:
                    operation = self.ads_client.get_type("AdGroupCriterionOperation")
                    ad_group_service = self.ads_client.get_service("AdGroupService")
                    ad_group_criterion_service = self.ads_client.get_service(
                        "AdGroupCriterionService"
                    )
                    operation.remove = (
                        ad_group_criterion_service.ad_group_criterion_path(
                            self.customer_id, ad_group_id, criterion_id
                        )
                    )
                else:
                    operation = self.ads_client.get_type("CampaignCriterionOperation")
                    campaign_service = self.ads_client.get_service("CampaignService")
                    campaign_criterion_service = self.ads_client.get_service(
                        "CampaignCriterionService"
                    )
                    operation.remove = (
                        campaign_criterion_service.campaign_criterion_path(
                            self.customer_id, campaign_id, criterion_id
                        )
                    )

                operations.append(operation)

            # Execute operations
            if is_ad_group_level:
                service = self.ads_client.get_service("AdGroupCriterionService")
                response = service.mutate_ad_group_criteria(
                    customer_id=self.customer_id, operations=operations
                )
                target_level = f"ad group {ad_group_id}"
            else:
                service = self.ads_client.get_service("CampaignCriterionService")
                response = service.mutate_campaign_criteria(
                    customer_id=self.customer_id, operations=operations
                )
                target_level = f"campaign {campaign_id}"

            return f"Successfully removed {len(response.results)} demographic criteria from {target_level}"

        except Exception as e:
            error_msg = str(e)
            if "INVALID_CAMPAIGN_ID" in error_msg:
                return f"Error: Campaign {campaign_id} not found"
            elif "INVALID_ADGROUP_ID" in error_msg:
                return f"Error: Ad group {ad_group_id} not found"
            elif "CRITERION_ID_NOT_FOUND" in error_msg:
                return f"Error: Some criterion IDs not found"
            else:
                return f"Failed to remove demographic targeting: {error_msg}"


class ListDemographicTargetingInput(BaseModel):
    """Input for ListDemographicTargetingTool."""

    campaign_id: str = Field(
        description="Campaign ID to list demographic targeting for"
    )
    ad_group_id: Optional[str] = Field(
        default=None, description="Ad group ID (optional, for ad group level targeting)"
    )


class ListDemographicTargetingTool(GoogleAdsBaseTool):
    """List current demographic targeting for a campaign or ad group."""

    name: str = "list_demographic_targeting"
    description: str = (
        "List current demographic targeting criteria for a campaign or ad group"
    )
    args_schema: type[BaseModel] = ListDemographicTargetingInput

    def execute(self, campaign_id: str, ad_group_id: Optional[str] = None) -> str:
        """List demographic targeting criteria."""
        try:
            if not campaign_id:
                return "Error: campaign_id is required"

            is_ad_group_level = ad_group_id is not None

            # Build GAQL query
            if is_ad_group_level:
                query = f"""
                    SELECT
                        ad_group_criterion.criterion_id,
                        ad_group_criterion.type,
                        ad_group_criterion.negative,
                        ad_group_criterion.bid_modifier,
                        ad_group_criterion.status,
                        ad_group_criterion.age_range.type,
                        ad_group_criterion.gender.type,
                        ad_group_criterion.parental_status.type,
                        ad_group_criterion.income_range.type
                    FROM ad_group_criterion
                    WHERE ad_group.id = {ad_group_id}
                    AND campaign.id = {campaign_id}
                    AND ad_group_criterion.type IN ('AGE_RANGE', 'GENDER', 'PARENTAL_STATUS', 'INCOME_RANGE')
                """
            else:
                query = f"""
                    SELECT
                        campaign_criterion.criterion_id,
                        campaign_criterion.type,
                        campaign_criterion.negative,
                        campaign_criterion.status,
                        campaign_criterion.age_range.type,
                        campaign_criterion.gender.type,
                        campaign_criterion.parental_status.type,
                        campaign_criterion.income_range.type
                    FROM campaign_criterion
                    WHERE campaign.id = {campaign_id}
                    AND campaign_criterion.type IN ('AGE_RANGE', 'GENDER', 'PARENTAL_STATUS', 'INCOME_RANGE')
                """

            # Execute query
            search_service = self.ads_client.get_service("GoogleAdsService")
            search_request = self.ads_client.get_type("SearchGoogleAdsRequest")
            search_request.customer_id = self.customer_id
            search_request.query = query

            response = search_service.search(request=search_request)

            # Process results
            positive_demographics = []
            negative_demographics = []

            for row in response:
                if is_ad_group_level:
                    criterion = row.ad_group_criterion
                else:
                    criterion = row.campaign_criterion

                # Determine demographic type and value
                demo_type = ""
                demo_value = ""

                if criterion.type.name == "AGE_RANGE":
                    demo_type = "Age Range"
                    demo_value = criterion.age_range.type.name
                elif criterion.type.name == "GENDER":
                    demo_type = "Gender"
                    demo_value = criterion.gender.type.name
                elif criterion.type.name == "PARENTAL_STATUS":
                    demo_type = "Parental Status"
                    demo_value = criterion.parental_status.type.name
                elif criterion.type.name == "INCOME_RANGE":
                    demo_type = "Income Range"
                    demo_value = criterion.income_range.type.name

                demo_info = {
                    "type": demo_type,
                    "value": demo_value,
                    "criterion_id": criterion.criterion_id,
                    "status": criterion.status.name,
                }

                if is_ad_group_level:
                    demo_info["bid_modifier"] = criterion.bid_modifier

                if criterion.negative:
                    negative_demographics.append(demo_info)
                else:
                    positive_demographics.append(demo_info)

            # Format results
            target_level = (
                f"ad group {ad_group_id}"
                if is_ad_group_level
                else f"campaign {campaign_id}"
            )
            result_lines = [f"Demographic targeting for {target_level}:"]

            if positive_demographics:
                result_lines.append("\nPositive targeting (included demographics):")
                for demo in positive_demographics:
                    line = f"  • {demo['type']}: {demo['value']} (ID: {demo['criterion_id']}, Status: {demo['status']})"
                    if is_ad_group_level and demo.get("bid_modifier") != 1.0:
                        line += f", Bid Modifier: {demo['bid_modifier']}"
                    result_lines.append(line)

            if negative_demographics:
                result_lines.append("\nNegative targeting (excluded demographics):")
                for demo in negative_demographics:
                    result_lines.append(
                        f"  • {demo['type']}: {demo['value']} "
                        f"(ID: {demo['criterion_id']}, Status: {demo['status']})"
                    )

            if not positive_demographics and not negative_demographics:
                result_lines.append("\nNo demographic targeting configured.")

            return "\n".join(result_lines)

        except Exception as e:
            error_msg = str(e)
            if "INVALID_CAMPAIGN_ID" in error_msg:
                return f"Error: Campaign {campaign_id} not found"
            elif "INVALID_ADGROUP_ID" in error_msg:
                return f"Error: Ad group {ad_group_id} not found"
            else:
                return f"Failed to list demographic targeting: {error_msg}"


class GetDemographicConstantsInput(BaseModel):
    """Input for GetDemographicConstantsTool."""

    demographic_type: str = Field(
        description="Type of demographic constants to get (age_range, gender, parental_status, income_range)"
    )


class GetDemographicConstantsTool(GoogleAdsBaseTool):
    """Get available demographic constants for targeting."""

    name: str = "get_demographic_constants"
    description: str = (
        "Get available demographic constants for targeting (age ranges, genders, parental statuses, income ranges)"
    )
    args_schema: type[BaseModel] = GetDemographicConstantsInput

    def execute(self, demographic_type: str) -> str:
        """Get available demographic constants."""
        try:
            if demographic_type not in [
                "age_range",
                "gender",
                "parental_status",
                "income_range",
            ]:
                return "Error: demographic_type must be one of: age_range, gender, parental_status, income_range"

            result_lines = [
                f"Available {demographic_type.replace('_', ' ')} constants:"
            ]

            if demographic_type == "age_range":
                age_ranges = [
                    "AGE_RANGE_18_24",
                    "AGE_RANGE_25_34",
                    "AGE_RANGE_35_44",
                    "AGE_RANGE_45_54",
                    "AGE_RANGE_55_64",
                    "AGE_RANGE_65_UP",
                    "AGE_RANGE_UNDETERMINED",
                ]
                for age_range in age_ranges:
                    result_lines.append(f"  • {age_range}")

            elif demographic_type == "gender":
                genders = ["MALE", "FEMALE", "UNDETERMINED"]
                for gender in genders:
                    result_lines.append(f"  • {gender}")

            elif demographic_type == "parental_status":
                statuses = ["PARENT", "NOT_A_PARENT", "UNDETERMINED"]
                for status in statuses:
                    result_lines.append(f"  • {status}")

            elif demographic_type == "income_range":
                income_ranges = [
                    "INCOME_RANGE_0_50",
                    "INCOME_RANGE_50_60",
                    "INCOME_RANGE_60_70",
                    "INCOME_RANGE_70_80",
                    "INCOME_RANGE_80_90",
                    "INCOME_RANGE_90_UP",
                    "INCOME_RANGE_UNDETERMINED",
                ]
                for income_range in income_ranges:
                    result_lines.append(f"  • {income_range}")

            return "\n".join(result_lines)

        except Exception as e:
            return f"Failed to get demographic constants: {str(e)}"
