# config/settings.py
"""
Configuration settings for the Agentic Knowledge Graph system
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
SAMPLE_DATA_DIR = BASE_DIR / "sample_data"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)

# Output files
APPROVED_USER_GOAL_FILE = DATA_DIR / "approved_user_goal.json"
APPROVED_FILES_FILE = DATA_DIR / "approved_files.json"
APPROVED_SCHEMA_FILE = DATA_DIR / "approved_schema.json"


class Settings:
    """Configuration settings"""
    
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
    
    # Neo4j Configuration
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
    
    # Agent Configuration
    MAX_ITERATIONS = 5
    TEMPERATURE = 0.7
    
    @classmethod
    def validate(cls):
        """Validate required settings"""
        errors = []
        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY not set")
        if not cls.NEO4J_PASSWORD:
            errors.append("NEO4J_PASSWORD not set")
        
        if errors:
            print("⚠️  Configuration warnings:")
            for e in errors:
                print(f"   - {e}")
            return False
        
        print("✓ Configuration validated")
        return True


settings = Settings()
