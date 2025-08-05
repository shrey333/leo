#!/usr/bin/env python3
"""Interactive chatbot interface for Google Ads Agent with conversation history."""

import argparse
import sys
import os
from typing import List, Dict, Any
from src.agent import GoogleAdsReActAgent
from src.config import load_config


class GoogleAdsChatbot:
    """Interactive chatbot for Google Ads management with LangChain memory."""
    
    def __init__(self, config, verbose: bool = False):
        """Initialize the chatbot with agent and LangChain memory."""
        self.agent = GoogleAdsReActAgent(config)
        self.verbose = verbose
        self.session_id = "main_session"  # Single session for the chatbot
        
        # Welcome message
        print("🚀 Google Ads Agent Chatbot (with LangChain Memory)")
        print("=" * 60)
        print(f"✅ Agent initialized with {len(self.agent.tools)} tools")
        print("✅ Conversation memory enabled via LangChain")
        print("\n💡 Tips:")
        print("- Ask me anything about your Google Ads campaigns")
        print("- I can create campaigns, manage keywords, analyze performance, etc.")
        print("- I remember our conversation history automatically")
        print("- Type 'help' for available commands")
        print("- Type 'quit' or 'exit' to end the session")
        print("=" * 60)
    
    def add_to_history(self, user_message: str, ai_response: str):
        """Add interaction to LangChain memory (handled automatically)."""
        # LangChain RunnableWithMessageHistory handles this automatically
        # This method is kept for compatibility but does nothing
        pass
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get conversation history from LangChain memory."""
        try:
            history = self.agent.get_session_history(self.session_id)
            formatted_history = []
            
            for i in range(0, len(history.messages), 2):
                if i + 1 < len(history.messages):
                    user_msg = history.messages[i]
                    ai_msg = history.messages[i + 1]
                    formatted_history.append({
                        "user": user_msg.content,
                        "assistant": ai_msg.content,
                        "timestamp": self._get_timestamp()  # Approximation
                    })
            
            return formatted_history
        except Exception:
            return []
    
    def get_context_prompt(self, current_query: str) -> str:
        """Build context-aware prompt with conversation history."""
        if not self.conversation_history:
            return current_query
        
        # Build context from recent conversation
        context_parts = ["CONVERSATION CONTEXT (recent messages):"]
        
        for i, interaction in enumerate(self.conversation_history[-5:]):  # Last 5 interactions
            context_parts.append(f"\nUser: {interaction['user']}")
            context_parts.append(f"Assistant: {interaction['assistant']}")
        
        context_parts.append(f"\nCURRENT USER QUERY: {current_query}")
        context_parts.append("\nPlease respond to the current query, using the conversation context when relevant.")
        
        return "\n".join(context_parts)
    
    def handle_special_commands(self, user_input: str) -> bool:
        """Handle special commands like help, history, etc. Returns True if handled."""
        command = user_input.lower().strip()
        
        if command in ['help', '/help']:
            self.show_help()
            return True
        
        elif command in ['history', '/history']:
            self.show_history()
            return True
            
        elif command in ['tools', '/tools']:
            self.show_tools()
            return True
            
        elif command in ['clear', '/clear']:
            self.clear_history()
            return True
            
        elif command in ['quit', 'exit', '/quit', '/exit']:
            print("👋 Goodbye! Thanks for using Google Ads Agent!")
            return True
            
        return False
    
    def show_help(self):
        """Show help information."""
        print("\n📚 Available Commands:")
        print("  help     - Show this help message")
        print("  history  - Show conversation history")
        print("  tools    - Show available tools")
        print("  clear    - Clear conversation history")
        print("  quit     - Exit the chatbot")
        print("\n💡 Example queries:")
        print("  'Create a search campaign for Brand X'")
        print("  'Show me my campaign performance'")
        print("  'Add keywords to campaign 12345'")
        print("  'What's my budget utilization?'")
        print("  'Optimize my campaigns for better performance'")
    
    def show_history(self):
        """Show conversation history."""
        history = self.get_conversation_history()
        
        if not history:
            print("\n📝 No conversation history yet.")
            return
        
        print(f"\n📝 Conversation History ({len(history)} interactions):")
        print("-" * 50)
        
        for i, interaction in enumerate(history, 1):
            print(f"\n[{i}] {interaction['timestamp']}")
            print(f"👤 User: {interaction['user']}")
            print(f"🤖 Assistant: {interaction['assistant'][:200]}{'...' if len(interaction['assistant']) > 200 else ''}")
    
    def show_tools(self):
        """Show available tools."""
        tools = self.agent.get_available_tools()
        print(f"\n🛠️ Available Tools ({len(tools)}):")
        print("-" * 50)
        
        # Group tools by category
        categories = {
            'Campaign': [],
            'Ad Group': [],
            'Keyword': [],
            'Ad': [],
            'Budget': [],
            'Location': [],
            'Demographic': [],
            'Optimization': [],
            'Search': []
        }
        
        for tool in tools:
            name = tool['name']
            desc = tool['description']
            
            # Categorize tools
            if 'campaign' in name.lower():
                categories['Campaign'].append(f"  • {name}: {desc}")
            elif 'adgroup' in name.lower() or 'ad_group' in name.lower():
                categories['Ad Group'].append(f"  • {name}: {desc}")
            elif 'keyword' in name.lower():
                categories['Keyword'].append(f"  • {name}: {desc}")
            elif 'ad' in name.lower() and 'adgroup' not in name.lower():
                categories['Ad'].append(f"  • {name}: {desc}")
            elif 'budget' in name.lower():
                categories['Budget'].append(f"  • {name}: {desc}")
            elif 'location' in name.lower() or 'geo' in name.lower():
                categories['Location'].append(f"  • {name}: {desc}")
            elif 'demographic' in name.lower():
                categories['Demographic'].append(f"  • {name}: {desc}")
            elif 'optim' in name.lower():
                categories['Optimization'].append(f"  • {name}: {desc}")
            else:
                categories['Search'].append(f"  • {name}: {desc}")
        
        for category, tool_list in categories.items():
            if tool_list:
                print(f"\n{category} Tools:")
                for tool_desc in tool_list:
                    print(tool_desc)
    
    def clear_history(self):
        """Clear conversation history."""
        self.agent.get_session_history(self.session_id).clear()
        print("\n🗑️ Conversation history cleared.")
    
    def run(self):
        """Run the interactive chatbot loop."""
        try:
            while True:
                # Get user input
                try:
                    user_input = input("\n💬 You: ").strip()
                except (EOFError, KeyboardInterrupt):
                    print("\n\n👋 Goodbye!")
                    break
                
                if not user_input:
                    continue
                
                # Handle special commands
                if self.handle_special_commands(user_input):
                    if user_input.lower().strip() in ['quit', 'exit', '/quit', '/exit']:
                        break
                    continue
                
                # Process regular query with context
                print("\n🤖 Assistant: ", end="", flush=True)
                
                try:
                    if self.verbose:
                        history_count = len(self.agent.get_session_history(self.session_id).messages)
                        print(f"\n[DEBUG] Processing query with {history_count} messages in memory")
                    
                    # Get response from agent with LangChain memory
                    response = self.agent.query_with_memory(user_input, self.session_id)
                    
                    # Print response
                    print(response)
                    
                    # Memory is automatically handled by LangChain
                    
                except Exception as e:
                    error_msg = f"❌ Sorry, I encountered an error: {str(e)}"
                    print(error_msg)
                    
                    if self.verbose:
                        import traceback
                        traceback.print_exc()
                
        except Exception as e:
            print(f"\n❌ Chatbot error: {e}")
            if self.verbose:
                import traceback
                traceback.print_exc()


def main():
    """Main entry point for interactive chatbot."""
    parser = argparse.ArgumentParser(description="Google Ads Agent Interactive Chatbot")
    parser.add_argument(
        "--verbose", 
        action="store_true", 
        help="Enable verbose output and debugging"
    )
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        config = load_config()
        
        # Initialize and run chatbot
        chatbot = GoogleAdsChatbot(config, verbose=args.verbose)
        chatbot.run()
        
    except Exception as e:
        print(f"❌ Failed to start chatbot: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
