from google import genai
from google.genai import types
from typing import Dict, Any, Optional
import json
import logging
from config.settings import app_config,llm_config
import os

from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class GeminiClient:
    def __init__(self):
        if not llm_config.api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")

        self.client = genai.Client(api_key=llm_config.api_key)
        
        self.model = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0")),
            google_api_key=llm_config.api_key
        )
    
    def get_model(self):
        return self.model



