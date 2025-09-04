#config/settings.py
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class DatabaseConfig:
    uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    username: str = os.getenv("NEO4J_USER", "neo4j")
    password: str = os.getenv("NEO4J_PASSWORD", "password")

@dataclass
class AppConfig:
    data_file_path: str = os.getenv("DATA_FILE", "data/data.json")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    max_recommendations: int = int(os.getenv("MAX_RECOMMENDATIONS", "20"))
    
class LLMConfig:
    model: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    api_key: str = os.getenv("GOOGLE_API_KEY", "your_api_key")
    temperature: float = float(os.getenv("LLM_TEMPERATURE", "1"))
    max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "1024"))
    # Application settings
    debug: bool = os.getenv("DEBUG", "False").lower() == "true"
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
class StreamlitConfig:
    theme: str = os.getenv("STREAMLIT_THEME", "light")
    port: int = int(os.getenv("STREAMLIT_PORT", "8501"))

# Global config instances
db_config = DatabaseConfig()
app_config = AppConfig()
llm_config = LLMConfig()
streamlit_config = StreamlitConfig()