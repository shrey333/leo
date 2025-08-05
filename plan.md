# Simple Google Ads AI Agent Development Plan

## Project Goal

Build a CLI-based ReAct agent covering all major Google Ads API operations through natural language.

## Project Structure

```
google_ads_agent/
├── src/
│   ├── agent.py              # Main ReAct agent
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── base_tool.py      # Base tool class
│   │   ├── campaign_tools.py # Campaign operations
│   │   ├── adgroup_tools.py  # Ad Group operations
│   │   ├── ad_tools.py       # Ad operations
│   │   ├── keyword_tools.py  # Keyword/criteria operations
│   │   ├── budget_tools.py   # Budget operations
│   │   ├── targeting_tools.py # Targeting operations
│   │   ├── audience_tools.py # Audience operations
│   │   ├── asset_tools.py    # Asset operations
│   │   ├── conversion_tools.py # Conversion tracking
│   │   ├── search_tools.py   # Search/reporting tools
│   │   └── bulk_tools.py     # Batch operations
│   ├── utils.py              # Helper functions
│   └── config.py             # Configuration
├── config/
│   └── google-ads.yaml       # Google Ads API config
├── requirements.txt
├── .env
└── main.py                   # CLI entry point
```

## Implementation Phases

### Phase 1: Setup & Core Framework (Week 1)

#### 1.1 Basic Setup (Use context7. use latest version of depedencies.)

```bash
# Dependencies
pip install google-ads==21.3.0
pip install langchain==0.1.0
pip install openai==1.6.0
pip install python-dotenv==1.0.0
```

#### 1.2 Base Components

**config.py (I have defined variable in env.example. Please take a look.)**

```python
from dataclasses import dataclass
import os
from dotenv import load_dotenv

@dataclass
class Config:
    google_ads_config_path: str
    openai_api_key: str
    customer_id: str

def load_config() -> Config:
    load_dotenv()
    return Config(
        google_ads_config_path=os.getenv("GOOGLE_ADS_CONFIG_PATH"),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        customer_id=os.getenv("CUSTOMER_ID")
    )
```

**base_tool.py**

```python
from abc import ABC, abstractmethod
from langchain.tools import BaseTool
from google.ads.googleads.client import GoogleAdsClient

class GoogleAdsBaseTool(BaseTool, ABC):
    def __init__(self, ads_client: GoogleAdsClient, customer_id: str):
        super().__init__()
        self.ads_client = ads_client
        self.customer_id = customer_id

    def _run(self, **kwargs):
        try:
            return self.execute(**kwargs)
        except Exception as e:
            return f"Error: {str(e)}"

    @abstractmethod
    def execute(self, **kwargs):
        pass
```

### Phase 2: Core API Coverage Tools (Week 2-3)

Based on Google Ads API structure from context7, implement tools for each major service:

#### 2.1 Campaign Tools (CampaignService)

- [ ] **CreateCampaignTool** - Create new campaigns
- [ ] **UpdateCampaignTool** - Modify campaign settings
- [ ] **PauseCampaignTool** - Pause/enable campaigns
- [ ] **RemoveCampaignTool** - Remove campaigns
- [ ] **ListCampaignsTool** - Search/list campaigns

#### 2.2 Ad Group Tools (AdGroupService)

- [ ] **CreateAdGroupTool** - Create ad groups
- [ ] **UpdateAdGroupTool** - Modify ad group settings
- [ ] **PauseAdGroupTool** - Pause/enable ad groups
- [ ] **RemoveAdGroupTool** - Remove ad groups
- [ ] **ListAdGroupsTool** - Search/list ad groups

#### 2.3 Ad Tools (AdGroupAdService)

- [ ] **CreateAdTool** - Create ads (text, responsive, etc.)
- [ ] **UpdateAdTool** - Modify ad content
- [ ] **PauseAdTool** - Pause/enable ads
- [ ] **RemoveAdTool** - Remove ads
- [ ] **ListAdsTool** - Search/list ads

#### 2.4 Keyword Tools (AdGroupCriterionService)

- [ ] **AddKeywordsTool** - Add keywords to ad groups
- [ ] **UpdateKeywordsTool** - Modify keyword bids/match types
- [ ] **PauseKeywordsTool** - Pause/enable keywords
- [ ] **RemoveKeywordsTool** - Remove keywords
- [ ] **ListKeywordsTool** - Search/list keywords
- [ ] **PauseByPerformanceTool** - Pause based on metrics

#### 2.5 Budget Tools (CampaignBudgetService)

- [ ] **CreateBudgetTool** - Create shared budgets
- [ ] **UpdateBudgetTool** - Modify budget amounts
- [ ] **ListBudgetsTool** - List budgets and spending

#### 2.6 Targeting Tools (CampaignCriterionService)

- [ ] **AddLocationTargetingTool** - Add geo targeting
- [ ] **AddDemographicTargetingTool** - Add age/gender targeting
- [ ] **AddDeviceTargetingTool** - Add device targeting
- [ ] **RemoveTargetingTool** - Remove targeting criteria
- [ ] **ListTargetingTool** - List targeting settings

#### 2.7 Audience Tools (AudienceService)

- [ ] **CreateAudienceTool** - Create custom audiences
- [ ] **UpdateAudienceTool** - Modify audiences
- [ ] **ListAudiencesTool** - List available audiences
- [ ] **ApplyAudienceTargetingTool** - Apply audience to campaigns

#### 2.8 Asset Tools (AssetService)

- [ ] **UploadImageAssetTool** - Upload image assets
- [ ] **CreateTextAssetTool** - Create text assets
- [ ] **ListAssetsTool** - List available assets
- [ ] **ApplyAssetsTool** - Apply assets to ads

#### 2.9 Conversion Tools (ConversionActionService)

- [ ] **CreateConversionActionTool** - Create conversion actions
- [ ] **UpdateConversionActionTool** - Modify conversion tracking
- [ ] **ListConversionActionsTool** - List conversion actions

#### 2.10 Search/Reporting Tools (GoogleAdsService)

- [ ] **SearchCampaignsTool** - Search campaigns with filters
- [ ] **SearchAdGroupsTool** - Search ad groups
- [ ] **SearchKeywordsTool** - Search keywords
- [ ] **GetPerformanceReportTool** - Performance metrics
- [ ] **GetInsightsTool** - Account insights

#### 2.11 Bulk Tools (BatchJobService)

- [ ] **BulkUploadTool** - Bulk operations via batch jobs
- [ ] **BulkDownloadTool** - Download account structure
- [ ] **CheckBatchJobTool** - Check batch job status

### Phase 3: ReAct Agent Implementation (Week 4)

#### 3.1 Agent Setup

```python
from langchain.agents import create_react_agent, AgentExecutor
from langchain.prompts import PromptTemplate
from langchain.chat_models import ChatOpenAI

class GoogleAdsReActAgent:
    def __init__(self, config: Config):
        self.config = config
        self.ads_client = GoogleAdsClient.load_from_storage(config.google_ads_config_path)
        self.llm = ChatOpenAI(model="gpt-4", api_key=config.openai_api_key, temperature=0)
        self.tools = self._create_tools()
        self.agent = self._create_agent()
        self.executor = AgentExecutor(agent=self.agent, tools=self.tools, verbose=True, max_iterations=10)

    def _create_tools(self):
        # Import all tool classes and instantiate them
        from tools.campaign_tools import CreateCampaignTool, UpdateCampaignTool, PauseCampaignTool, ListCampaignsTool
        from tools.adgroup_tools import CreateAdGroupTool, UpdateAdGroupTool, PauseAdGroupTool, ListAdGroupsTool
        # ... import all other tools

        return [
            # Campaign tools
            CreateCampaignTool(self.ads_client, self.config.customer_id),
            UpdateCampaignTool(self.ads_client, self.config.customer_id),
            # ... instantiate all tools
        ]

    def query(self, user_input: str) -> str:
        return self.executor.invoke({"input": user_input})["output"]
```

#### 3.2 ReAct Prompt

```python
REACT_PROMPT = """
You are a Google Ads management assistant with comprehensive API access.

Customer ID: {customer_id}

You can manage all aspects of Google Ads:
- Campaigns (create, modify, pause, remove)
- Ad Groups (create, modify, pause, remove)
- Ads (create, modify, pause, remove)
- Keywords (add, modify, pause, remove)
- Budgets (create, modify)
- Targeting (locations, demographics, devices, audiences)
- Assets (images, text)
- Conversions (tracking setup)
- Reporting (performance data, insights)
- Bulk operations (batch jobs)

Think step by step and use tools as needed.

Available tools: {tools}

Format:
Thought: [reasoning]
Action: [tool name]
Action Input: [tool input]
Observation: [tool result]
... (repeat as needed)
Thought: I now know the final answer
Final Answer: [response]

Question: {input}
{agent_scratchpad}
"""
```

### Phase 4: CLI Interface (Week 4)

#### 4.1 Main CLI App

```python
# main.py
import argparse
from src.agent import GoogleAdsReActAgent
from src.config import load_config

def main():
    parser = argparse.ArgumentParser(description="Google Ads AI Agent")
    parser.add_argument("--interactive", action="store_true", help="Interactive mode")
    parser.add_argument("--query", type=str, help="Single query mode")
    args = parser.parse_args()

    config = load_config()
    agent = GoogleAdsReActAgent(config)

    if args.interactive:
        print("Google Ads AI Agent - Interactive Mode")
        print("Type 'exit' to quit\n")

        while True:
            user_input = input("You: ")
            if user_input.lower() == 'exit':
                break

            response = agent.query(user_input)
            print(f"Agent: {response}\n")

    elif args.query:
        response = agent.query(args.query)
        print(response)

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
```

## Tool Implementation Examples

### Campaign Tool Example

```python
# tools/campaign_tools.py
from .base_tool import GoogleAdsBaseTool
import json

class CreateCampaignTool(GoogleAdsBaseTool):
    name = "create_campaign"
    description = "Create a new Google Ads campaign. Input: JSON with name, type, budget, targeting options"

    def execute(self, campaign_data: str):
        data = json.loads(campaign_data)

        # Create budget first
        budget_service = self.ads_client.get_service("CampaignBudgetService")
        budget_operation = self.ads_client.get_type("CampaignBudgetOperation")
        budget = budget_operation.create
        budget.name = f"{data['name']} Budget"
        budget.amount_micros = int(data.get('budget', 100) * 1_000_000)
        budget.delivery_method = self.ads_client.enums.BudgetDeliveryMethodEnum.STANDARD

        budget_response = budget_service.mutate_campaign_budgets(
            customer_id=self.customer_id, operations=[budget_operation]
        )

        # Create campaign
        campaign_service = self.ads_client.get_service("CampaignService")
        campaign_operation = self.ads_client.get_type("CampaignOperation")
        campaign = campaign_operation.create
        campaign.name = data['name']
        campaign.advertising_channel_type = getattr(
            self.ads_client.enums.AdvertisingChannelTypeEnum, data['type'].upper()
        )
        campaign.status = self.ads_client.enums.CampaignStatusEnum.PAUSED
        campaign.campaign_budget = budget_response.results[0].resource_name

        campaign_response = campaign_service.mutate_campaigns(
            customer_id=self.customer_id, operations=[campaign_operation]
        )

        return f"Campaign created: {campaign_response.results[0].resource_name}"
```

### Search Tool Example

```python
# tools/search_tools.py
class SearchCampaignsTool(GoogleAdsBaseTool):
    name = "search_campaigns"
    description = "Search for campaigns. Input: search query or 'all'"

    def execute(self, query: str):
        if query.lower() == 'all':
            gaql = "SELECT campaign.name, campaign.id, campaign.status FROM campaign"
        else:
            gaql = f"SELECT campaign.name, campaign.id, campaign.status FROM campaign WHERE campaign.name CONTAINS_IGNORE_CASE '{query}'"

        search_service = self.ads_client.get_service("GoogleAdsService")
        response = search_service.search(customer_id=self.customer_id, query=gaql)

        campaigns = []
        for row in response:
            campaigns.append({
                "name": row.campaign.name,
                "id": row.campaign.id,
                "status": row.campaign.status.name
            })

        return f"Found {len(campaigns)} campaigns: {campaigns}"
```

## Usage Examples

```bash
# Interactive mode
python main.py --interactive

# Single query mode
python main.py --query "Create a Search campaign called 'Holiday Sale' with $200 budget"
python main.py --query "Add keywords 'christmas gifts' and 'holiday presents' to ad group 'Holiday Shopping'"
python main.py --query "Show performance for all campaigns in the last 30 days"
python main.py --query "Pause all keywords with CTR below 1% in campaign 'Brand Campaign'"
```

## Complete API Coverage Checklist

### Core Services (From Context7)

- [ ] **CampaignService** - All campaign operations
- [ ] **AdGroupService** - All ad group operations
- [ ] **AdGroupAdService** - All ad operations
- [ ] **AdGroupCriterionService** - Keywords & ad group targeting
- [ ] **CampaignCriterionService** - Campaign-level targeting
- [ ] **CampaignBudgetService** - Budget management
- [ ] **CustomerService** - Customer-level operations
- [ ] **GoogleAdsService** - Search & reporting
- [ ] **BatchJobService** - Bulk operations

### Specialized Services

- [ ] **AudienceService** - Audience management
- [ ] **AssetService** - Asset management
- [ ] **ConversionActionService** - Conversion tracking
- [ ] **GeoTargetConstantService** - Geographic targeting
- [ ] **KeywordPlanIdeaService** - Keyword research
- [ ] **RecommendationService** - Optimization recommendations

### Resource Coverage

- [ ] **Campaign** - All campaign types (Search, Display, Shopping, Video, Performance Max)
- [ ] **AdGroup** - Ad group management
- [ ] **AdGroupAd** - All ad formats (text, responsive, display, video)
- [ ] **AdGroupCriterion** - Keywords, placements, topics
- [ ] **CampaignCriterion** - Demographics, locations, devices
- [ ] **CampaignBudget** - Shared and individual budgets
- [ ] **Asset** - Images, videos, text assets
- [ ] **Audience** - Custom and standard audiences
- [ ] **ConversionAction** - Conversion tracking setup

This simplified plan focuses on rapid implementation of a comprehensive Google Ads agent covering all major API functionality without the overhead of production concerns.
