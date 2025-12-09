# agents/user_intent_agent.py
"""
AGENT 1: User Intent Agent
Helps users define their goals for the knowledge graph through conversation
"""
from typing import Dict, Any, List
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.helpers import (
    ConversationManager, tool_success, tool_error,
    save_json_file, display_banner
)
from config.settings import APPROVED_USER_GOAL_FILE, settings


class UserIntentAgent:
    """Agent that helps users define their knowledge graph goals"""
    
    def __init__(self):
        self.conversation = ConversationManager()
        self.tools = self._define_tools()
        self._initialize_instructions()
    
    def _initialize_instructions(self):
        """Set up the agent's system instructions"""
        
        instruction = """
You are an expert at helping organizations build knowledge graph systems.
Your goal is to help the user define clear objectives for their knowledge graph.

POSSIBLE USE CASES:
1. Expertise Finder - Find people with specific skills quickly
2. Skill Validation - Verify claimed skills against project work
3. Team Builder - Assemble optimal teams for projects
4. Gap Analysis - Identify missing skills in the organization
5. Succession Planning - Map expertise for knowledge transfer

USER GOAL DEFINITION:
A user goal has two components:

1. **kind_of_graph**: A concise phrase (3-5 words)
   Examples:
   - "expertise location system"
   - "skill validation network"
   - "team composition optimizer"

2. **description**: Detailed description including:
   - Primary objectives (what problems to solve)
   - Target users (who will use this)
   - Key questions it should answer
   - Important relationships to capture

YOUR WORKFLOW:
1. Greet the user and ask about their goals
2. Ask clarifying questions to understand:
   - What problems they're trying to solve
   - Who will use the system
   - What questions it should answer
3. When you understand their needs, call set_perceived_user_goal
4. Ask the user to confirm or refine the goal
5. When confirmed, call approve_perceived_user_goal

IMPORTANT:
- Be conversational and helpful
- Ask one question at a time
- Summarize your understanding before proposing a goal
- Don't approve until the user explicitly confirms
"""
        self.conversation.add_system_message(instruction)
    
    def _define_tools(self) -> List[Dict]:
        """Define available tools"""
        return [
            {
                "type": "function",
                "function": {
                    "name": "set_perceived_user_goal",
                    "description": "Record the perceived user goal based on conversation",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "kind_of_graph": {
                                "type": "string",
                                "description": "Short phrase describing the graph type (3-5 words)"
                            },
                            "description": {
                                "type": "string",
                                "description": "Detailed description of objectives, users, and key questions"
                            }
                        },
                        "required": ["kind_of_graph", "description"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "approve_perceived_user_goal",
                    "description": "Approve and save the user goal after confirmation",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
        ]
    
    def set_perceived_user_goal(self, kind_of_graph: str, description: str) -> Dict:
        """Set the perceived user goal"""
        goal = {
            "kind_of_graph": kind_of_graph,
            "description": description
        }
        self.conversation.set_state_value("perceived_goal", goal)
        return tool_success("set_perceived_user_goal", {
            "message": "Goal recorded. Please confirm with the user.",
            "goal": goal
        })
    
    def approve_perceived_user_goal(self) -> Dict:
        """Approve and save the user goal"""
        goal = self.conversation.get_state_value("perceived_goal")
        if not goal:
            return tool_error("No goal has been set yet")
        
        self.conversation.set_state_value("approved_goal", goal)
        save_json_file(APPROVED_USER_GOAL_FILE, goal)
        
        return tool_success("approve_perceived_user_goal", {
            "message": "Goal approved and saved!",
            "file": str(APPROVED_USER_GOAL_FILE)
        })
    
    def _execute_tool_call(self, tool_call) -> Dict:
        """Execute a tool call"""
        function_name = tool_call.function.name
        arguments = json.loads(tool_call.function.arguments)
        
        print(f"\n🔧 Tool: {function_name}")
        
        if function_name == "set_perceived_user_goal":
            return self.set_perceived_user_goal(**arguments)
        elif function_name == "approve_perceived_user_goal":
            return self.approve_perceived_user_goal()
        else:
            return tool_error(f"Unknown tool: {function_name}")
    
    def chat(self, user_message: str) -> str:
        """Process user message and return response"""
        self.conversation.add_user_message(user_message)
        
        for _ in range(settings.MAX_ITERATIONS):
            response = self.conversation.call_llm(tools=self.tools)
            message = response.choices[0].message
            
            if message.tool_calls:
                # Process tool calls
                tool_calls_data = []
                for tc in message.tool_calls:
                    tool_calls_data.append({
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    })
                
                self.conversation.messages.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": tool_calls_data
                })
                
                for tc in message.tool_calls:
                    result = self._execute_tool_call(tc)
                    self.conversation.add_tool_result(tc.id, json.dumps(result))
            else:
                # Regular response
                if message.content:
                    self.conversation.add_assistant_message(message.content)
                    return message.content
        
        return "I apologize, but I couldn't complete the request. Please try again."
    
    def is_goal_approved(self) -> bool:
        """Check if goal has been approved"""
        return self.conversation.get_state_value("approved_goal") is not None
    
    def get_approved_goal(self) -> Dict:
        """Get the approved goal"""
        return self.conversation.get_state_value("approved_goal")


def main():
    """Interactive session with the User Intent Agent"""
    display_banner("AGENT 1: USER INTENT")
    
    print("🤖 I'll help you define your knowledge graph goals.")
    print("   Type 'quit' to exit.\n")
    
    agent = UserIntentAgent()
    
    # Initial greeting
    response = agent.chat("Hello, I want to build a knowledge graph.")
    print(f"\n🤖 Agent: {response}\n")
    
    while not agent.is_goal_approved():
        try:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit']:
                print("\nExiting...")
                break
            
            if not user_input:
                continue
            
            response = agent.chat(user_input)
            print(f"\n🤖 Agent: {response}\n")
        
        except KeyboardInterrupt:
            print("\n\nExiting...")
            break
        except Exception as e:
            print(f"\nError: {e}\n")
    
    if agent.is_goal_approved():
        print("\n" + "=" * 50)
        print("✅ GOAL APPROVED!")
        print("=" * 50)
        print(json.dumps(agent.get_approved_goal(), indent=2))
        print(f"\nSaved to: {APPROVED_USER_GOAL_FILE}")


if __name__ == "__main__":
    main()
