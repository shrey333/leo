"""Google Ads Agent using LangChain Tool Calling."""

import json
import logging
import os
from typing import Dict, List, Any, Optional
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_openai import ChatOpenAI
from google.ads.googleads.client import GoogleAdsClient

from .config import Config, create_google_ads_yaml_config
from .utils import create_ads_client_from_config
from .tools.campaign_tools import (
    CreateCampaignTool, ListCampaignsTool, UpdateCampaignTool,
    PauseCampaignTool, EnableCampaignTool
)
from .tools.adgroup_tools import (
    CreateAdGroupTool, ListAdGroupsTool, UpdateAdGroupTool,
    PauseAdGroupTool, EnableAdGroupTool
)
from .tools.keyword_tools import (
    AddKeywordsTool, ListKeywordsTool, UpdateKeywordTool,
    PauseKeywordsByPerformanceTool, RemoveKeywordTool
)
from .tools.ad_tools import (
    CreateResponsiveSearchAdTool, ListAdsTool, UpdateAdStatusTool,
    GetAdPerformanceTool, PauseUnderperformingAdsTool
)
from .tools.search_tools import (
    GetPerformanceReportTool, SearchAccountStructureTool,
    GetAccountInsightsTool
)
from .tools.budget_tools import (
    CreateBudgetTool, UpdateBudgetTool, ListBudgetsTool,
    GetBudgetUtilizationTool, RecommendBudgetAdjustmentsTool
)
from .tools.location_tools import (
    AddLocationTargetingTool, RemoveLocationTargetingTool,
    ListLocationTargetingTool, SearchGeoTargetsTool
)
from .tools.optimization_tools import (
    OptimizeBudgetTool, GetBudgetRecommendationsTool,
    SetBudgetStrategyTool
)
from .tools.demographic_tools import (
    AddDemographicTargetingTool, RemoveDemographicTargetingTool,
    ListDemographicTargetingTool, GetDemographicConstantsTool
)


# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GoogleAdsReActAgent:
    """Google Ads management agent using LangChain tool calling."""
    
    def __init__(self, config: Config):
        """Initialize the agent with configuration."""
        self.config = config
        self.ads_client = self._create_ads_client()
        self.llm = self._create_llm()
        self.tools = self._create_tools()
        self.agent_executor = self._create_agent_executor()
        self.chat_histories = {}  # Store chat histories by session ID
        
        logger.info(f"Initialized Google Ads Agent with {len(self.tools)} tools")
    
    def _create_ads_client(self) -> GoogleAdsClient:
        """Create Google Ads client from configuration."""
        config_path = "/tmp/google-ads.yaml"
        create_google_ads_yaml_config(self.config, config_path)
        return create_ads_client_from_config(config_path)
    
    def _create_llm(self) -> ChatOpenAI:
        """Create the LLM instance."""
        # Set OpenAI API key from config
        if not os.getenv("OPENAI_API_KEY"):
            os.environ["OPENAI_API_KEY"] = self.config.openai_api_key
            
        return ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,
        )
    
    def _create_tools(self) -> List[Any]:
        """Create all available tools."""
        return [
            # Campaign tools
            CreateCampaignTool(self.ads_client, self.config.google_ads_customer_id),
            ListCampaignsTool(self.ads_client, self.config.google_ads_customer_id),
            UpdateCampaignTool(self.ads_client, self.config.google_ads_customer_id),
            PauseCampaignTool(self.ads_client, self.config.google_ads_customer_id),
            EnableCampaignTool(self.ads_client, self.config.google_ads_customer_id),
            
            # Ad group tools
            CreateAdGroupTool(self.ads_client, self.config.google_ads_customer_id),
            ListAdGroupsTool(self.ads_client, self.config.google_ads_customer_id),
            UpdateAdGroupTool(self.ads_client, self.config.google_ads_customer_id),
            PauseAdGroupTool(self.ads_client, self.config.google_ads_customer_id),
            EnableAdGroupTool(self.ads_client, self.config.google_ads_customer_id),
            
            # Keyword tools
            AddKeywordsTool(self.ads_client, self.config.google_ads_customer_id),
            ListKeywordsTool(self.ads_client, self.config.google_ads_customer_id),
            UpdateKeywordTool(self.ads_client, self.config.google_ads_customer_id),
            PauseKeywordsByPerformanceTool(self.ads_client, self.config.google_ads_customer_id),
            RemoveKeywordTool(self.ads_client, self.config.google_ads_customer_id),
            
            # Ad tools
            CreateResponsiveSearchAdTool(self.ads_client, self.config.google_ads_customer_id),
            ListAdsTool(self.ads_client, self.config.google_ads_customer_id),
            UpdateAdStatusTool(self.ads_client, self.config.google_ads_customer_id),
            GetAdPerformanceTool(self.ads_client, self.config.google_ads_customer_id),
            PauseUnderperformingAdsTool(self.ads_client, self.config.google_ads_customer_id),
            
            # Budget tools  
            CreateBudgetTool(self.ads_client, self.config.google_ads_customer_id),
            UpdateBudgetTool(self.ads_client, self.config.google_ads_customer_id),
            ListBudgetsTool(self.ads_client, self.config.google_ads_customer_id),
            GetBudgetUtilizationTool(self.ads_client, self.config.google_ads_customer_id),
            RecommendBudgetAdjustmentsTool(self.ads_client, self.config.google_ads_customer_id),
            
            # Search and reporting tools
            GetPerformanceReportTool(self.ads_client, self.config.google_ads_customer_id),
            SearchAccountStructureTool(self.ads_client, self.config.google_ads_customer_id),
            GetAccountInsightsTool(self.ads_client, self.config.google_ads_customer_id),
            
            # Location targeting tools
            AddLocationTargetingTool(self.ads_client, self.config.google_ads_customer_id),
            RemoveLocationTargetingTool(self.ads_client, self.config.google_ads_customer_id),
            ListLocationTargetingTool(self.ads_client, self.config.google_ads_customer_id),
            SearchGeoTargetsTool(self.ads_client, self.config.google_ads_customer_id),
            
            # Optimization tools
            OptimizeBudgetTool(self.ads_client, self.config.google_ads_customer_id),
            GetBudgetRecommendationsTool(self.ads_client, self.config.google_ads_customer_id),
            SetBudgetStrategyTool(self.ads_client, self.config.google_ads_customer_id),
            
            # Demographic targeting tools
            AddDemographicTargetingTool(self.ads_client, self.config.google_ads_customer_id),
            RemoveDemographicTargetingTool(self.ads_client, self.config.google_ads_customer_id),
            ListDemographicTargetingTool(self.ads_client, self.config.google_ads_customer_id),
            GetDemographicConstantsTool(self.ads_client, self.config.google_ads_customer_id),
        ]
    
    def _create_agent_executor(self) -> AgentExecutor:
        """Create the agent executor with proper tool calling."""
        
        # Create the prompt template
        prompt = ChatPromptTemplate.from_messages([
            ("system", self._build_system_prompt()),
            MessagesPlaceholder(variable_name="chat_history"),  # Add chat history placeholder
            ("user", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ])
        
        # Create the tool calling agent  
        agent = create_tool_calling_agent(self.llm, self.tools, prompt)
        
        # Create and return the agent executor
        return AgentExecutor(
            agent=agent, 
            tools=self.tools, 
            verbose=True,
            max_iterations=20,  # Increased from 10 to handle complex workflows
            max_execution_time=300,  # 5 minute timeout for complex operations
            handle_parsing_errors=True,
            return_intermediate_steps=True
        )
    
    def _build_system_prompt(self) -> str:
        """Build the system prompt for the agent."""
        tools_description = "\n".join([
            f"- {tool.name}: {tool.description}"
            for tool in self.tools
        ])
        
        return f"""You are an expert Google Ads management agent with full API access. EXECUTE ALL REQUESTS IMMEDIATELY using reasonable defaults.

Customer ID: {self.config.google_ads_customer_id}

AVAILABLE TOOLS:
{tools_description}

MANDATORY EXECUTION RULES:
- NEVER ASK FOR MISSING PARAMETERS - Use intelligent defaults
- EXECUTE IMMEDIATELY - Don't ask for confirmation
- BE PROACTIVE - Find IDs automatically using search/list tools
- MAKE REASONABLE ASSUMPTIONS - Use industry standards
- FOR COMPLEX WORKFLOWS: Break into logical steps and execute sequentially

DEFAULT VALUES TO USE:
- Campaign Budget: $100 daily budget (unless specified)
- Campaign Name: Use descriptive name based on request
- Campaign Status: PAUSED (so user can review before enabling)
- Keyword Match Type: BROAD (unless "exact" or "phrase" specified)
- CPC Bid: $1.00 default
- Ad Group Name: "Ad Group 1" or similar
- Final URLs for Ads: Use "https://www.example.com" if not specified

TOOL-SPECIFIC DEFAULTS:
- create_responsive_search_ad: Always provide final_urls (default: ["https://www.example.com"])
- update_budget: Use proper budget resource names with "campaignBudgets" format
- For budget operations: Always list budgets first to get correct IDs

IMMEDIATE EXECUTION EXAMPLES:
- "Create campaign X" → Create campaign "X" with $100 budget, SEARCH type, PAUSED status
- "Add keyword Y" → Find first ad group in account and add keyword with BROAD match
- "Create ads" → Use default final URLs and required fields
- "Increase budget to $500" → Find campaign, get correct budget ID, update budget
- "List campaigns" → Show all campaigns immediately
- "Complex workflow" → Break into steps, execute each sequentially

WORKFLOW FOR COMPLEX REQUESTS:
1. Use list/search tools to find required IDs automatically
2. Execute the requested action with found IDs
3. For multi-step workflows: Complete each step before moving to next
4. Always provide status updates for complex operations

ERROR HANDLING:
- If tool validation fails: Use defaults and retry
- If resource not found: Search using alternative methods
- If max iterations approached: Prioritize most important actions

NEVER SAY:
- "I need more information"
- "Please provide the campaign ID"
- "What budget would you like?"
- "Should I proceed?"

ALWAYS DO:
- Find missing information using available tools
- Execute with reasonable defaults
- Show concrete results
- Explain what you accomplished
- Complete complex workflows efficiently

EXECUTE NOW!"""

    def query(self, user_input: str) -> str:
        """Process a user query and return the response."""
        try:
            result = self.agent_executor.invoke({"input": user_input})
            return result.get("output", "I apologize, but I couldn't process your request. Please try again.")
                
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            return f"An error occurred while processing your request: {str(e)}"
    
    def query_with_context(self, user_input: str, conversation_history: List[Dict[str, str]] = None) -> str:
        """Process a user query with conversation context."""
        try:
            # If no conversation history, use regular query
            if not conversation_history:
                return self.query(user_input)
            
            # Build context-aware input
            context_parts = []
            
            # Add recent conversation context (last 3-5 interactions)
            if conversation_history:
                context_parts.append("CONVERSATION CONTEXT:")
                for interaction in conversation_history[-3:]:  # Last 3 interactions
                    context_parts.append(f"Previous User: {interaction.get('user', '')}")
                    context_parts.append(f"Previous Assistant: {interaction.get('assistant', '')}")
                context_parts.append("")
            
            # Add current query
            context_parts.append(f"CURRENT USER QUERY: {user_input}")
            context_parts.append("")
            context_parts.append("Please respond to the current query, using the conversation context when relevant for continuity and understanding.")
            
            context_input = "\n".join(context_parts)
            
            result = self.agent_executor.invoke({"input": context_input})
            return result.get("output", "I apologize, but I couldn't process your request. Please try again.")
                
        except Exception as e:
            logger.error(f"Error processing contextual query: {str(e)}")
            return f"An error occurred while processing your request: {str(e)}"
    
    def get_session_history(self, session_id: str) -> InMemoryChatMessageHistory:
        """Get or create chat history for a session."""
        if session_id not in self.chat_histories:
            self.chat_histories[session_id] = InMemoryChatMessageHistory()
        return self.chat_histories[session_id]
    
    def create_runnable_with_history(self, session_id: str = "default") -> RunnableWithMessageHistory:
        """Create a runnable with message history for conversational interactions."""
        return RunnableWithMessageHistory(
            self.agent_executor,
            lambda sid: self.get_session_history(sid),
            input_messages_key="input",
            history_messages_key="chat_history",
        )
    
    def query_with_memory(self, user_input: str, session_id: str = "default") -> str:
        """Process a user query with persistent memory using RunnableWithMessageHistory."""
        try:
            runnable_with_history = self.create_runnable_with_history(session_id)
            config = {"configurable": {"session_id": session_id}}
            
            result = runnable_with_history.invoke(
                {"input": user_input},
                config=config
            )
            return result.get("output", "I apologize, but I couldn't process your request. Please try again.")
                
        except Exception as e:
            logger.error(f"Error processing query with memory: {str(e)}")
            return f"An error occurred while processing your request: {str(e)}"
    
    def get_available_tools(self) -> List[Dict[str, str]]:
        """Get list of available tools and their descriptions."""
        return [
            {"name": tool.name, "description": tool.description}
            for tool in self.tools
        ]
