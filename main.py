#!/usr/bin/env python3
"""Main CLI entry point for Google Ads AI Agent."""

import argparse
import sys
import logging
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.agent import GoogleAdsReActAgent
from src.config import load_config

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def print_banner():
    """Print the application banner."""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                    Google Ads AI Agent                       ║
    ║              Intelligent Campaign Management                  ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def interactive_mode(agent: GoogleAdsReActAgent):
    """Run the agent in interactive mode."""
    print("Google Ads AI Agent - Interactive Mode")
    print("Type 'help' for available commands, 'tools' to see available tools, or 'exit' to quit")
    print("-" * 80)
    
    while True:
        try:
            user_input = input("\n🎯 You: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ['exit', 'quit', 'q']:
                print("\n👋 Goodbye!")
                break
            
            if user_input.lower() == 'help':
                show_help()
                continue
            
            if user_input.lower() == 'tools':
                show_tools(agent)
                continue
            
            if user_input.lower() == 'clear':
                import os
                os.system('clear' if os.name == 'posix' else 'cls')
                print_banner()
                continue
            
            print("\n🤖 Agent: Processing your request...")
            response = agent.query(user_input)
            print(f"\n🤖 Agent: {response}")
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            logger.error(f"Error in interactive mode: {e}")
            print(f"\n❌ Error: {str(e)}")


def show_help():
    """Show help information."""
    help_text = """
    📚 Available Commands:
    
    • help     - Show this help message
    • tools    - List available tools
    • clear    - Clear the screen
    • exit     - Exit the application
    
    📝 Example Queries:
    
    • "List all my campaigns"
    • "Create a new search campaign called 'Holiday Sale' with $100 daily budget"
    • "Pause campaign with ID 123456789"
    • "Show me campaigns with 'brand' in the name"
    • "Update campaign 123456789 to enabled status"
    
    💡 Tips:
    
    • Be specific with your requests
    • Include relevant details like campaign IDs, names, or budgets
    • The agent will ask for clarification if needed
    """
    print(help_text)


def show_tools(agent: GoogleAdsReActAgent):
    """Show available tools."""
    tools = agent.get_available_tools()
    print("\n🔧 Available Tools:\n")
    
    for i, tool in enumerate(tools, 1):
        print(f"{i:2d}. {tool['name']}")
        print(f"     {tool['description']}")
        print()


def single_query_mode(agent: GoogleAdsReActAgent, query: str):
    """Run a single query and exit."""
    print(f"Query: {query}\n")
    response = agent.query(query)
    print(f"Response: {response}")


def validate_config(config):
    """Validate the configuration."""
    try:
        # This will raise ValueError if any required field is missing
        return True
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        print(f"\n❌ Configuration Error: {e}")
        print("\n💡 Please check your .env file and ensure all required variables are set:")
        print("   - GOOGLE_ADS_DEVELOPER_TOKEN")
        print("   - GOOGLE_ADS_CUSTOMER_ID")
        print("   - CLIENT_ID")
        print("   - CLIENT_SECRET")
        print("   - GOOGLE_REFRESH_TOKEN")
        print("   - GOOGLE_AI_API_KEY")
        return False


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(
        description="Google Ads AI Agent - Intelligent Campaign Management",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --interactive                    # Start interactive mode
  %(prog)s --query "List all campaigns"     # Run single query
  %(prog)s --help                          # Show this help
        """
    )
    
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Run in interactive mode"
    )
    
    parser.add_argument(
        "--query", "-q",
        type=str,
        help="Run a single query and exit"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Show banner
    print_banner()
    
    # Load configuration
    try:
        config = load_config()
        if not validate_config(config):
            sys.exit(1)
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        print(f"\n❌ Failed to load configuration: {e}")
        sys.exit(1)
    
    # Initialize agent
    try:
        print("🚀 Initializing Google Ads AI Agent...")
        agent = GoogleAdsReActAgent(config)
        print("✅ Agent initialized successfully!")
    except Exception as e:
        logger.error(f"Failed to initialize agent: {e}")
        print(f"\n❌ Failed to initialize agent: {e}")
        print("\n💡 Please check your Google Ads API credentials and permissions.")
        sys.exit(1)
    
    # Run based on mode
    if args.interactive:
        interactive_mode(agent)
    elif args.query:
        single_query_mode(agent, args.query)
    else:
        # Default to interactive mode
        interactive_mode(agent)


if __name__ == "__main__":
    main()
