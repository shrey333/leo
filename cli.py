#!/usr/bin/env python3
"""CLI interface for Google Ads ReAct Agent."""

import argparse
import sys
from src.agent import GoogleAdsReActAgent
from src.config import load_config


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(description="Google Ads ReAct Agent CLI")
    parser.add_argument(
        "--query", 
        required=True, 
        help="Natural language query for the agent"
    )
    parser.add_argument(
        "--verbose", 
        action="store_true", 
        help="Enable verbose output"
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize the agent
        config = load_config()
        agent = GoogleAdsReActAgent(config)
        
        if args.verbose:
            print(f"🚀 Agent initialized with {len(agent.tools)} tools")
        
        # Process the query
        print(f"🤔 Query: {args.query}")
        print("=" * 50)
        
        result = agent.query(args.query)
        
        print("=" * 50)
        print(f"✅ Result: {result}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
