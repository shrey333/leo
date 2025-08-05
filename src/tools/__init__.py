"""Tools package for Google Ads API operations."""

from .campaign_tools import (
    CreateCampaignTool,
    ListCampaignsTool,
    UpdateCampaignTool,
    PauseCampaignTool,
    EnableCampaignTool
)

from .adgroup_tools import (
    CreateAdGroupTool,
    ListAdGroupsTool,
    UpdateAdGroupTool,
    PauseAdGroupTool,
    EnableAdGroupTool
)

from .keyword_tools import (
    AddKeywordsTool,
    ListKeywordsTool,
    UpdateKeywordTool,
    PauseKeywordsByPerformanceTool,
    RemoveKeywordTool
)

from .ad_tools import (
    CreateResponsiveSearchAdTool,
    ListAdsTool,
    UpdateAdStatusTool,
    GetAdPerformanceTool,
    PauseUnderperformingAdsTool
)

from .search_tools import (
    GetPerformanceReportTool,
    SearchAccountStructureTool,
    GetAccountInsightsTool
)

from .location_tools import (
    AddLocationTargetingTool,
    RemoveLocationTargetingTool,
    ListLocationTargetingTool,
    SearchGeoTargetsTool
)

from .optimization_tools import (
    OptimizeBudgetTool,
    GetBudgetRecommendationsTool,
    SetBudgetStrategyTool
)

from .demographic_tools import (
    AddDemographicTargetingTool,
    RemoveDemographicTargetingTool,
    ListDemographicTargetingTool,
    GetDemographicConstantsTool
)

__all__ = [
    # Campaign tools
    "CreateCampaignTool",
    "ListCampaignsTool", 
    "UpdateCampaignTool",
    "PauseCampaignTool",
    "EnableCampaignTool",
    
    # Ad group tools
    "CreateAdGroupTool",
    "ListAdGroupsTool",
    "UpdateAdGroupTool", 
    "PauseAdGroupTool",
    "EnableAdGroupTool",
    
    # Keyword tools
    "AddKeywordsTool",
    "ListKeywordsTool",
    "UpdateKeywordTool",
    "PauseKeywordsByPerformanceTool",
    "RemoveKeywordTool",
    
    # Ad tools
    "CreateResponsiveSearchAdTool",
    "ListAdsTool",
    "UpdateAdStatusTool",
    "GetAdPerformanceTool",
    "PauseUnderperformingAdsTool",
    
    # Search and reporting tools
    "GetPerformanceReportTool",
    "SearchAccountStructureTool",
    "GetAccountInsightsTool",
    
    # Location targeting tools
    "AddLocationTargetingTool",
    "RemoveLocationTargetingTool", 
    "ListLocationTargetingTool",
    "SearchGeoTargetsTool",
    
    # Optimization tools
    "OptimizeBudgetTool",
    "GetBudgetRecommendationsTool",
    "SetBudgetStrategyTool",
    
    # Demographic targeting tools
    "AddDemographicTargetingTool",
    "RemoveDemographicTargetingTool",
    "ListDemographicTargetingTool",
    "GetDemographicConstantsTool"
]
