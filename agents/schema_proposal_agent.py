# agents/schema_proposal_agent.py
"""
AGENT 3: Schema Proposal Agent
Designs the knowledge graph schema based on user goals and selected files
"""
from typing import Dict, Any, List
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.helpers import (
    ConversationManager, tool_success, tool_error,
    save_json_file, load_json_file, display_banner,
    sample_file_content
)
from config.settings import (
    APPROVED_USER_GOAL_FILE, APPROVED_FILES_FILE,
    APPROVED_SCHEMA_FILE, SAMPLE_DATA_DIR, settings
)


class SchemaProposalAgent:
    """Agent that designs the graph schema"""
    
    def __init__(self):
        self.conversation = ConversationManager()
        self.tools = self._define_tools()
        self.user_goal = load_json_file(APPROVED_USER_GOAL_FILE)
        self.selected_files = load_json_file(APPROVED_FILES_FILE)
        self._initialize_instructions()
    
    def _initialize_instructions(self):
        """Set up agent instructions"""
        
        goal_context = ""
        if self.user_goal:
            goal_context = f"""
USER'S GOAL:
- Type: {self.user_goal.get('kind_of_graph', 'Not specified')}
- Description: {self.user_goal.get('description', 'Not specified')}
"""
        
        files_context = ""
        if self.selected_files:
            files_list = [f["filename"] for f in self.selected_files.get("selected_files", [])]
            files_context = f"""
SELECTED FILES:
{json.dumps(files_list, indent=2)}
"""
        
        instruction = f"""
You are an expert at designing knowledge graph schemas for Neo4j.

{goal_context}
{files_context}

YOUR TASK:
Design a schema with:
1. NODE TYPES - entities to represent (Person, Skill, Project, etc.)
2. RELATIONSHIPS - connections between nodes
3. PROPERTIES - attributes for nodes and relationships

SCHEMA DESIGN PRINCIPLES:
- Each node type needs a unique identifier property
- Relationships should be directional and meaningful
- Include properties that enable validation (confidence scores, dates, sources)
- Design for the queries the user will run

MULTI-SOURCE VALIDATION PATTERN:
For expertise graphs, use this pattern:
- CLAIMS_SKILL: Low confidence (from resumes)
- WORKED_ON + REQUIRED: Medium confidence (project evidence)
- HAS_CERTIFICATION + CERTIFIES: High confidence (verified)

WORKFLOW:
1. Analyze the user's goal and selected files
2. Sample file contents to understand data structure
3. Propose node types with propose_node_type
4. Propose relationships with propose_relationship
5. Get user approval with approve_schema
"""
        self.conversation.add_system_message(instruction)
    
    def _define_tools(self) -> List[Dict]:
        """Define available tools"""
        return [
            {
                "type": "function",
                "function": {
                    "name": "sample_file",
                    "description": "Sample contents of a data file",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filename": {
                                "type": "string",
                                "description": "Name of file to sample"
                            }
                        },
                        "required": ["filename"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "propose_node_type",
                    "description": "Propose a node type for the schema",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "label": {
                                "type": "string",
                                "description": "Node label (e.g., Person, Skill)"
                            },
                            "unique_property": {
                                "type": "string",
                                "description": "Property that uniquely identifies nodes"
                            },
                            "properties": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of node properties"
                            },
                            "source_file": {
                                "type": "string",
                                "description": "File this node type comes from"
                            },
                            "description": {
                                "type": "string",
                                "description": "What this node represents"
                            }
                        },
                        "required": ["label", "unique_property", "properties", "description"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "propose_relationship",
                    "description": "Propose a relationship type",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "type": {
                                "type": "string",
                                "description": "Relationship type (e.g., CLAIMS_SKILL)"
                            },
                            "from_node": {
                                "type": "string",
                                "description": "Source node label"
                            },
                            "to_node": {
                                "type": "string",
                                "description": "Target node label"
                            },
                            "properties": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Relationship properties"
                            },
                            "description": {
                                "type": "string",
                                "description": "What this relationship represents"
                            }
                        },
                        "required": ["type", "from_node", "to_node", "description"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "approve_schema",
                    "description": "Approve and save the complete schema",
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }
        ]
    
    def sample_file(self, filename: str) -> Dict:
        """Sample file contents"""
        filepath = SAMPLE_DATA_DIR / filename
        if not filepath.exists():
            return tool_error(f"File not found: {filename}")
        
        content = sample_file_content(filepath)
        return tool_success("sample_file", {"filename": filename, "sample": content})
    
    def propose_node_type(self, label: str, unique_property: str, 
                          properties: List[str], description: str,
                          source_file: str = None) -> Dict:
        """Propose a node type"""
        nodes = self.conversation.get_state_value("proposed_nodes", {})
        nodes[label] = {
            "label": label,
            "unique_property": unique_property,
            "properties": properties,
            "source_file": source_file,
            "description": description
        }
        self.conversation.set_state_value("proposed_nodes", nodes)
        
        return tool_success("propose_node_type", {
            "message": f"Node type '{label}' added",
            "total_nodes": len(nodes)
        })
    
    def propose_relationship(self, type: str, from_node: str, to_node: str,
                            description: str, properties: List[str] = None) -> Dict:
        """Propose a relationship type"""
        relationships = self.conversation.get_state_value("proposed_relationships", {})
        relationships[type] = {
            "type": type,
            "from_node": from_node,
            "to_node": to_node,
            "properties": properties or [],
            "description": description
        }
        self.conversation.set_state_value("proposed_relationships", relationships)
        
        return tool_success("propose_relationship", {
            "message": f"Relationship '{type}' added",
            "total_relationships": len(relationships)
        })
    
    def approve_schema(self) -> Dict:
        """Approve and save the schema"""
        nodes = self.conversation.get_state_value("proposed_nodes", {})
        relationships = self.conversation.get_state_value("proposed_relationships", {})
        
        if not nodes:
            return tool_error("No nodes have been proposed yet")
        
        schema = {
            "nodes": nodes,
            "relationships": relationships
        }
        
        self.conversation.set_state_value("approved_schema", schema)
        save_json_file(APPROVED_SCHEMA_FILE, schema)
        
        return tool_success("approve_schema", {
            "message": "Schema approved and saved!",
            "file": str(APPROVED_SCHEMA_FILE),
            "summary": {
                "node_types": len(nodes),
                "relationship_types": len(relationships)
            }
        })
    
    def _execute_tool_call(self, tool_call) -> Dict:
        """Execute a tool call"""
        function_name = tool_call.function.name
        arguments = json.loads(tool_call.function.arguments)
        
        print(f"\n🔧 Tool: {function_name}")
        
        if function_name == "sample_file":
            return self.sample_file(**arguments)
        elif function_name == "propose_node_type":
            return self.propose_node_type(**arguments)
        elif function_name == "propose_relationship":
            return self.propose_relationship(**arguments)
        elif function_name == "approve_schema":
            return self.approve_schema()
        else:
            return tool_error(f"Unknown tool: {function_name}")
    
    def chat(self, user_message: str) -> str:
        """Process user message"""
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
    
    def is_schema_approved(self) -> bool:
        """Check if schema has been approved"""
        return self.conversation.get_state_value("approved_schema") is not None


def main():
    """Interactive session with Schema Proposal Agent"""
    display_banner("AGENT 3: SCHEMA DESIGN")
    
    # Check prerequisites
    if not APPROVED_USER_GOAL_FILE.exists():
        print("❌ Please run Agent 1 (User Intent) first.")
        return
    if not APPROVED_FILES_FILE.exists():
        print("❌ Please run Agent 2 (File Selection) first.")
        return
    
    print("🤖 I'll design a schema for your knowledge graph.")
    print("   Type 'quit' to exit.\n")
    
    agent = SchemaProposalAgent()
    
    response = agent.chat("Please design a schema based on my goal and selected files.")
    print(f"\n🤖 Agent: {response}\n")
    
    while not agent.is_schema_approved():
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
    
    if agent.is_schema_approved():
        print("\n" + "=" * 50)
        print("✅ SCHEMA APPROVED!")
        print("=" * 50)
        print(f"Saved to: {APPROVED_SCHEMA_FILE}")


if __name__ == "__main__":
    main()
