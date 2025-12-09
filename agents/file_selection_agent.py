# agents/file_selection_agent.py
"""
AGENT 2: File Selection Agent
Identifies and selects relevant data files for the knowledge graph
"""
from typing import Dict, Any, List
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.helpers import (
    ConversationManager, tool_success, tool_error,
    save_json_file, load_json_file, display_banner,
    sample_file_content, scan_directory
)
from config.settings import (
    APPROVED_USER_GOAL_FILE, APPROVED_FILES_FILE,
    SAMPLE_DATA_DIR, settings
)


class FileSelectionAgent:
    """Agent that selects appropriate data files"""
    
    def __init__(self):
        self.conversation = ConversationManager()
        self.tools = self._define_tools()
        self.user_goal = load_json_file(APPROVED_USER_GOAL_FILE)
        self._initialize_instructions()
    
    def _initialize_instructions(self):
        """Set up agent instructions"""
        
        goal_context = ""
        if self.user_goal:
            goal_context = f"""
USER'S APPROVED GOAL:
- Type: {self.user_goal.get('kind_of_graph', 'Not specified')}
- Description: {self.user_goal.get('description', 'Not specified')}
"""
        
        instruction = f"""
You are an expert at analyzing data files and selecting relevant ones for knowledge graphs.

{goal_context}

YOUR WORKFLOW:
1. First, scan the data directory to see available files
2. Sample file contents to understand their structure
3. Based on the user's goal, propose which files to use
4. Explain why each file is relevant
5. Get user approval before finalizing

AVAILABLE TOOLS:
- scan_data_directory: List all available data files
- sample_file: Preview contents of a specific file
- propose_file_selection: Propose files to use with explanations
- approve_file_selection: Finalize the file selection

Be thorough in examining files before making recommendations.
Ask the user if they want to see specific file samples.
"""
        self.conversation.add_system_message(instruction)
    
    def _define_tools(self) -> List[Dict]:
        """Define available tools"""
        return [
            {
                "type": "function",
                "function": {
                    "name": "scan_data_directory",
                    "description": "Scan the data directory for available files",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "sample_file",
                    "description": "Get a sample of file contents",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filename": {
                                "type": "string",
                                "description": "Name of the file to sample"
                            }
                        },
                        "required": ["filename"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "propose_file_selection",
                    "description": "Propose files to use for the knowledge graph",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "selected_files": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "filename": {"type": "string"},
                                        "purpose": {"type": "string"},
                                        "node_types": {
                                            "type": "array",
                                            "items": {"type": "string"}
                                        }
                                    }
                                },
                                "description": "List of files with their purposes"
                            },
                            "reasoning": {
                                "type": "string",
                                "description": "Explanation of why these files were selected"
                            }
                        },
                        "required": ["selected_files", "reasoning"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "approve_file_selection",
                    "description": "Approve and save the file selection",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
        ]
    
    def scan_data_directory(self) -> Dict:
        """Scan for available data files"""
        files = scan_directory(SAMPLE_DATA_DIR)
        self.conversation.set_state_value("available_files", files)
        
        return tool_success("scan_data_directory", {
            "file_count": len(files),
            "files": files
        })
    
    def sample_file(self, filename: str) -> Dict:
        """Sample contents of a file"""
        filepath = SAMPLE_DATA_DIR / filename
        if not filepath.exists():
            return tool_error(f"File not found: {filename}")
        
        content = sample_file_content(filepath)
        return tool_success("sample_file", {
            "filename": filename,
            "sample": content
        })
    
    def propose_file_selection(self, selected_files: List[Dict], reasoning: str) -> Dict:
        """Propose file selection"""
        proposal = {
            "selected_files": selected_files,
            "reasoning": reasoning
        }
        self.conversation.set_state_value("proposed_selection", proposal)
        
        return tool_success("propose_file_selection", {
            "message": "Selection proposed. Please confirm with user.",
            "proposal": proposal
        })
    
    def approve_file_selection(self) -> Dict:
        """Approve and save file selection"""
        proposal = self.conversation.get_state_value("proposed_selection")
        if not proposal:
            return tool_error("No selection has been proposed yet")
        
        self.conversation.set_state_value("approved_selection", proposal)
        save_json_file(APPROVED_FILES_FILE, proposal)
        
        return tool_success("approve_file_selection", {
            "message": "File selection approved and saved!",
            "file": str(APPROVED_FILES_FILE)
        })
    
    def _execute_tool_call(self, tool_call) -> Dict:
        """Execute a tool call"""
        function_name = tool_call.function.name
        arguments = json.loads(tool_call.function.arguments)
        
        print(f"\n🔧 Tool: {function_name}")
        
        if function_name == "scan_data_directory":
            return self.scan_data_directory()
        elif function_name == "sample_file":
            return self.sample_file(**arguments)
        elif function_name == "propose_file_selection":
            return self.propose_file_selection(**arguments)
        elif function_name == "approve_file_selection":
            return self.approve_file_selection()
        else:
            return tool_error(f"Unknown tool: {function_name}")
    
    def chat(self, user_message: str) -> str:
        """Process user message and return response"""
        self.conversation.add_user_message(user_message)
        
        for _ in range(settings.MAX_ITERATIONS):
            response = self.conversation.call_llm(tools=self.tools)
            message = response.choices[0].message
            
            if message.tool_calls:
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
                if message.content:
                    self.conversation.add_assistant_message(message.content)
                    return message.content
        
        return "I couldn't complete the request. Please try again."
    
    def is_selection_approved(self) -> bool:
        """Check if selection has been approved"""
        return self.conversation.get_state_value("approved_selection") is not None


def main():
    """Interactive session with File Selection Agent"""
    display_banner("AGENT 2: FILE SELECTION")
    
    # Check prerequisites
    if not APPROVED_USER_GOAL_FILE.exists():
        print("❌ Please run Agent 1 (User Intent) first.")
        return
    
    print("🤖 I'll help you select data files for your knowledge graph.")
    print("   Type 'quit' to exit.\n")
    
    agent = FileSelectionAgent()
    
    # Initial prompt
    response = agent.chat("Please scan the data directory and help me select files.")
    print(f"\n🤖 Agent: {response}\n")
    
    while not agent.is_selection_approved():
        try:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit']:
                break
            
            if not user_input:
                continue
            
            response = agent.chat(user_input)
            print(f"\n🤖 Agent: {response}\n")
        
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"\nError: {e}\n")
    
    if agent.is_selection_approved():
        print("\n" + "=" * 50)
        print("✅ FILE SELECTION APPROVED!")
        print("=" * 50)
        print(f"Saved to: {APPROVED_FILES_FILE}")


if __name__ == "__main__":
    main()
