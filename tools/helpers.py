# tools/helpers.py
"""
Helper utilities for the Agentic Knowledge Graph system
"""
from typing import Dict, Any, List, Optional
from openai import OpenAI
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config.settings import settings


class ConversationManager:
    """Manages conversation history for agent interactions"""
    
    def __init__(self):
        self.messages: List[Dict[str, Any]] = []
        self.state: Dict[str, Any] = {}
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
    
    def add_system_message(self, content: str):
        """Add system message"""
        self.messages.append({
            "role": "system",
            "content": content
        })
    
    def add_user_message(self, content: str):
        """Add user message"""
        self.messages.append({
            "role": "user",
            "content": content
        })
    
    def add_assistant_message(self, content: str):
        """Add assistant message"""
        self.messages.append({
            "role": "assistant",
            "content": content
        })
    
    def add_tool_call(self, tool_call_id: str, tool_calls: list):
        """Add assistant message with tool calls"""
        self.messages.append({
            "role": "assistant",
            "content": None,
            "tool_calls": tool_calls
        })
    
    def add_tool_result(self, tool_call_id: str, result: str):
        """Add tool result message"""
        self.messages.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": result
        })
    
    def call_llm(self, tools: List[Dict] = None, temperature: float = None):
        """Call LLM with current message history"""
        params = {
            "model": settings.OPENAI_MODEL,
            "messages": self.messages,
            "temperature": temperature or settings.TEMPERATURE
        }
        
        if tools:
            params["tools"] = tools
            params["tool_choice"] = "auto"
        
        return self.client.chat.completions.create(**params)
    
    def set_state_value(self, key: str, value: Any):
        """Set a state value"""
        self.state[key] = value
    
    def get_state_value(self, key: str, default=None):
        """Get a state value"""
        return self.state.get(key, default)
    
    def get_state(self) -> Dict[str, Any]:
        """Get full state"""
        return self.state.copy()


def tool_success(tool_name: str, data: Any) -> Dict[str, Any]:
    """Format successful tool response"""
    return {
        "status": "success",
        "tool": tool_name,
        "data": data
    }


def tool_error(error_message: str) -> Dict[str, Any]:
    """Format error tool response"""
    return {
        "status": "error",
        "error": error_message
    }


def save_json_file(filepath: Path, data: Dict) -> bool:
    """Save data to JSON file"""
    try:
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving {filepath}: {e}")
        return False


def load_json_file(filepath: Path) -> Optional[Dict]:
    """Load data from JSON file"""
    try:
        if filepath.exists():
            with open(filepath, 'r') as f:
                return json.load(f)
        return None
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return None


def display_banner(title: str):
    """Display a formatted banner"""
    print("\n" + "=" * 70)
    print(f" {title}")
    print("=" * 70 + "\n")


def sample_file_content(filepath: Path, max_lines: int = 20) -> str:
    """Sample content from a file"""
    try:
        if filepath.suffix == '.json':
            with open(filepath, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return json.dumps(data[:3], indent=2)
                return json.dumps(data, indent=2)[:1000]
        elif filepath.suffix == '.csv':
            with open(filepath, 'r') as f:
                lines = f.readlines()[:max_lines]
                return ''.join(lines)
        else:
            with open(filepath, 'r') as f:
                return f.read()[:1000]
    except Exception as e:
        return f"Error reading file: {e}"


def scan_directory(directory: Path, extensions: List[str] = None) -> List[Dict]:
    """Scan directory for files"""
    if extensions is None:
        extensions = ['.csv', '.json', '.txt']
    
    files = []
    if directory.exists():
        for ext in extensions:
            for f in directory.glob(f'**/*{ext}'):
                files.append({
                    "name": f.name,
                    "path": str(f),
                    "size": f.stat().st_size,
                    "extension": ext
                })
    return files
