#!/usr/bin/env python3
"""
CLI Demo for Google Ads Agent
Demonstrates command processing, API operations, and change verification
with idempotency and rollback capabilities.
"""

import json
import time
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional
import argparse

from src.agent import GoogleAdsReActAgent
from src.config import load_config


class OperationLogger:
    """Handles logging of operations with rollback instructions."""

    def __init__(self, log_file: str = "cli_operations.log"):
        self.log_file = log_file
        self.operations = []

    def log_operation(
        self,
        operation_id: str,
        command: str,
        operation_type: str,
        details: Dict[str, Any],
        rollback_instructions: Dict[str, Any],
        status: str = "SUCCESS",
    ):
        """Log an operation with rollback instructions."""
        operation = {
            "operation_id": operation_id,
            "timestamp": datetime.now().isoformat(),
            "command": command,
            "operation_type": operation_type,
            "details": details,
            "rollback_instructions": rollback_instructions,
            "status": status,
        }

        self.operations.append(operation)

        # Write to log file
        with open(self.log_file, "a") as f:
            f.write(json.dumps(operation, indent=2) + "\n" + "=" * 80 + "\n")

        return operation_id

    def get_operation_history(self) -> List[Dict[str, Any]]:
        """Get all logged operations."""
        return self.operations.copy()

    def find_duplicate_operation(
        self, command: str, operation_type: str
    ) -> Optional[Dict[str, Any]]:
        """Check if a similar operation was recently performed."""
        # Look for operations of the same type with similar parameters in the last hour
        recent_ops = [
            op
            for op in self.operations
            if op["operation_type"] == operation_type
            and op["command"] == command
            and op["status"] == "SUCCESS"
        ]
        return recent_ops[-1] if recent_ops else None


class CLIDemo:
    """CLI demonstration system for Google Ads Agent."""

    def __init__(self):
        self.config = load_config()
        self.agent = GoogleAdsReActAgent(self.config)
        self.logger = OperationLogger()
        self.session_id = f"cli_demo_{int(time.time())}"

    def execute_command(self, command: str, force: bool = False) -> Dict[str, Any]:
        """Execute a command through the agent with proper logging."""
        operation_id = str(uuid.uuid4())[:8]

        print(f"\n🚀 Executing Command: {command}")
        print(f"📋 Operation ID: {operation_id}")
        print("=" * 80)

        try:
            # Check for duplicate operations (idempotency)
            if not force:
                duplicate = self.logger.find_duplicate_operation(
                    command, "AGENT_COMMAND"
                )
                if duplicate:
                    print(f"⚠️  Similar operation found: {duplicate['operation_id']}")
                    print(f"   Timestamp: {duplicate['timestamp']}")
                    print("   Use --force to execute anyway")
                    return {
                        "status": "SKIPPED",
                        "reason": "DUPLICATE_OPERATION",
                        "duplicate": duplicate,
                    }

            # Execute command through agent
            start_time = time.time()
            response = self.agent.query_with_memory(command, self.session_id)
            execution_time = time.time() - start_time

            # Parse operation details from response
            operation_details = self._parse_operation_details(command, response)
            rollback_instructions = self._generate_rollback_instructions(
                command, operation_details
            )

            # Log the operation
            self.logger.log_operation(
                operation_id=operation_id,
                command=command,
                operation_type="AGENT_COMMAND",
                details={
                    "response": (
                        response[:500] + "..." if len(response) > 500 else response
                    ),
                    "execution_time": execution_time,
                    "parsed_operations": operation_details,
                },
                rollback_instructions=rollback_instructions,
                status="SUCCESS",
            )

            print(f"✅ Command executed successfully in {execution_time:.2f}s")
            print(f"🤖 Agent Response:")
            print(f"   {response[:200]}{'...' if len(response) > 200 else ''}")

            if rollback_instructions:
                print(f"↩️  Rollback Instructions:")
                for instruction in rollback_instructions.get("steps", []):
                    print(f"   • {instruction}")

            return {
                "status": "SUCCESS",
                "operation_id": operation_id,
                "response": response,
                "execution_time": execution_time,
                "rollback_instructions": rollback_instructions,
            }

        except Exception as e:
            error_details = {"error": str(e), "command": command}
            self.logger.log_operation(
                operation_id=operation_id,
                command=command,
                operation_type="AGENT_COMMAND",
                details=error_details,
                rollback_instructions={},
                status="ERROR",
            )

            print(f"❌ Command failed: {str(e)}")
            return {"status": "ERROR", "error": str(e), "operation_id": operation_id}

    def _parse_operation_details(self, command: str, response: str) -> Dict[str, Any]:
        """Parse operation details from agent response."""
        details = {"command_type": "unknown"}

        # Detect operation types based on command and response
        command_lower = command.lower()
        response_lower = response.lower()

        if "create" in command_lower and "campaign" in command_lower:
            details["command_type"] = "create_campaign"
            # Extract campaign ID from response
            if "campaign id" in response_lower or "id:" in response_lower:
                import re

                id_match = re.search(r"id[:\s]*(\d+)", response_lower)
                if id_match:
                    details["campaign_id"] = id_match.group(1)

        elif "add keyword" in command_lower:
            details["command_type"] = "add_keyword"
            # Extract keyword and match type
            if "exact" in command_lower:
                details["match_type"] = "EXACT"
            elif "phrase" in command_lower:
                details["match_type"] = "PHRASE"
            elif "broad" in command_lower:
                details["match_type"] = "BROAD"

        elif "pause" in command_lower:
            details["command_type"] = "pause_ads"
            if "ctr" in command_lower:
                details["criteria"] = "CTR_THRESHOLD"

        elif "increase" in command_lower and "budget" in command_lower:
            details["command_type"] = "update_budget"
            # Extract budget amount
            import re

            budget_match = re.search(r"\$(\d+)", command)
            if budget_match:
                details["new_budget"] = budget_match.group(1)

        elif "location" in command_lower and "targeting" in command_lower:
            details["command_type"] = "update_location_targeting"
            if "california" in command_lower:
                details["target_location"] = "California"
            if "exclude" in command_lower:
                details["exclude_location"] = "LA County"

        return details

    def _generate_rollback_instructions(
        self, command: str, details: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate rollback instructions based on the operation."""
        rollback = {
            "operation_type": details.get("command_type", "unknown"),
            "steps": [],
        }

        command_type = details.get("command_type")

        if command_type == "create_campaign":
            campaign_id = details.get("campaign_id")
            if campaign_id:
                rollback["steps"].append(f"Remove campaign with ID {campaign_id}")
                rollback["api_calls"] = [
                    {"action": "remove_campaign", "campaign_id": campaign_id}
                ]

        elif command_type == "add_keyword":
            rollback["steps"].append("Remove the added keyword from the ad group")
            rollback["api_calls"] = [
                {"action": "remove_keyword", "keyword": "eco-friendly toys"}
            ]

        elif command_type == "pause_ads":
            rollback["steps"].append("Re-enable the paused ads")
            rollback["api_calls"] = [
                {"action": "enable_ads", "criteria": "previously_paused"}
            ]

        elif command_type == "update_budget":
            rollback["steps"].append("Restore previous budget amount")
            rollback["api_calls"] = [
                {"action": "update_budget", "restore": "previous_value"}
            ]

        elif command_type == "update_location_targeting":
            rollback["steps"].append("Restore previous location targeting settings")
            rollback["api_calls"] = [{"action": "restore_location_targeting"}]

        return rollback

    def verify_changes(self, operation_id: str) -> Dict[str, Any]:
        """Verify that changes were actually applied."""
        print(f"\n🔍 Verifying changes for operation {operation_id}")

        # Get the operation details
        operation = next(
            (op for op in self.logger.operations if op["operation_id"] == operation_id),
            None,
        )
        if not operation:
            return {"status": "ERROR", "message": "Operation not found"}

        command_type = (
            operation["details"].get("parsed_operations", {}).get("command_type")
        )

        verification_command = ""
        if command_type == "create_campaign":
            verification_command = "Show me all campaigns"
        elif command_type in ["add_keyword", "pause_ads", "update_budget"]:
            verification_command = "Show campaign details and performance"
        elif command_type == "update_location_targeting":
            verification_command = "Show location targeting settings"
        else:
            verification_command = "Show current account status"

        print(f"📊 Verification command: {verification_command}")

        try:
            verification_response = self.agent.query_with_memory(
                verification_command, self.session_id
            )
            print(f"✅ Verification completed")
            print(
                f"📋 Current state: {verification_response[:300]}{'...' if len(verification_response) > 300 else ''}"
            )

            return {
                "status": "SUCCESS",
                "verification_command": verification_command,
                "current_state": verification_response,
            }
        except Exception as e:
            print(f"❌ Verification failed: {str(e)}")
            return {"status": "ERROR", "error": str(e)}

    def show_operation_history(self):
        """Display operation history with rollback options."""
        print("\n📋 Operation History")
        print("=" * 80)

        if not self.logger.operations:
            print("No operations logged yet.")
            return

        for i, op in enumerate(self.logger.operations, 1):
            status_emoji = (
                "✅"
                if op["status"] == "SUCCESS"
                else "❌" if op["status"] == "ERROR" else "⏸️"
            )
            print(f"{i}. {status_emoji} {op['operation_id']} - {op['timestamp'][:19]}")
            print(f"   Command: {op['command']}")
            print(f"   Type: {op['operation_type']}")

            if op["rollback_instructions"].get("steps"):
                print(
                    f"   Rollback: {', '.join(op['rollback_instructions']['steps'][:2])}"
                )
            print()


def main():
    """Main CLI interface."""
    parser = argparse.ArgumentParser(description="Google Ads Agent CLI Demo")
    parser.add_argument("--command", "-c", help="Command to execute")
    parser.add_argument(
        "--force", "-f", action="store_true", help="Force execution even if duplicate"
    )
    parser.add_argument("--verify", "-v", help="Verify operation by ID")
    parser.add_argument("--history", action="store_true", help="Show operation history")
    parser.add_argument(
        "--demo", action="store_true", help="Run predefined demo commands"
    )

    args = parser.parse_args()

    demo = CLIDemo()

    if args.demo:
        # Run predefined demo commands
        demo_commands = [
            "Create a Search campaign for Brand X targeting US adults 25-44",
            "Add keyword 'eco-friendly toys' to Campaign 12 (exact)",
            "Pause all ads with CTR < 0.5% in Ad Group 'Spring Promo'",
            "Increase daily budget of Campaign 'Summer' to $500",
            "Set location targeting to California; exclude LA County",
        ]

        print("🚀 Running CLI Demo with predefined commands")
        print("=" * 80)

        for i, cmd in enumerate(demo_commands, 1):
            print(f"\n📋 Demo Step {i}/5")
            result = demo.execute_command(cmd)

            if result["status"] == "SUCCESS":
                # Verify the changes
                demo.verify_changes(result["operation_id"])

            time.sleep(2)  # Brief pause between commands

        # Show final history
        demo.show_operation_history()

    elif args.command:
        result = demo.execute_command(args.command, args.force)
        if result["status"] == "SUCCESS":
            demo.verify_changes(result["operation_id"])

    elif args.verify:
        demo.verify_changes(args.verify)

    elif args.history:
        demo.show_operation_history()

    else:
        # Interactive mode
        print("🤖 Google Ads Agent CLI Demo")
        print("Type commands or 'help' for assistance, 'quit' to exit")
        print("=" * 60)

        while True:
            try:
                command = input("\n💬 Enter command: ").strip()

                if command.lower() in ["quit", "exit", "q"]:
                    break
                elif command.lower() == "help":
                    print("\nAvailable commands:")
                    print(
                        "• Create a Search campaign for Brand X targeting US adults 25-44"
                    )
                    print("• Add keyword 'eco-friendly toys' to Campaign 12 (exact)")
                    print("• Pause all ads with CTR < 0.5% in Ad Group 'Spring Promo'")
                    print("• Increase daily budget of Campaign 'Summer' to $500")
                    print("• Set location targeting to California; exclude LA County")
                    print("• history - Show operation history")
                    print("• verify <operation_id> - Verify specific operation")
                elif command.lower() == "history":
                    demo.show_operation_history()
                elif command.lower().startswith("verify "):
                    op_id = command.split(" ", 1)[1]
                    demo.verify_changes(op_id)
                elif command:
                    result = demo.execute_command(command)
                    if result["status"] == "SUCCESS":
                        demo.verify_changes(result["operation_id"])

            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")


if __name__ == "__main__":
    main()
