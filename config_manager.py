#!/usr/bin/env python3
"""
Configuration Manager for PaperScreener
Handles loading configuration from config.json and environment variables
"""

import os
import sys
import json
from typing import Dict, Any, Optional
from dotenv import load_dotenv, dotenv_values


class ConfigManager:
    """Manages configuration loading from files and environment variables"""
    
    def __init__(self, config_path: str = "./config.json", env_path: str = "./.env"):
        """
        Initialize configuration manager
        
        Args:
            config_path: Path to config.json file
            env_path: Path to .env file
        """
        self.config_path = config_path
        self.env_path = env_path
        self._config = None
        self._load_config()
    
    def _load_config(self):
        """Load configuration from files and environment variables"""
        # Load environment variables from .env file
        if os.path.exists(self.env_path):
            load_dotenv(self.env_path)
        
        # Load JSON configuration
        if not os.path.exists(self.config_path):
            print(f"❌ Config file not found: {self.config_path}")
            sys.exit(1)
        
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                self._config = json.load(f)
        except Exception as e:
            print(f"❌ Failed to parse config.json: {e}")
            sys.exit(1)
    
    def _get_env_or_dotenv(self, key: str) -> Optional[str]:
        """Return value from environment first, then fallback to .env file"""
        val = os.getenv(key)
        if val:
            return val
        if os.path.exists(self.env_path):
            try:
                values = dotenv_values(self.env_path)
                return values.get(key)
            except Exception:
                return None
        return None
    
    def get_config(self) -> Dict[str, Any]:
        """Get the loaded configuration dictionary"""
        return self._config.copy()
    
    def get_llm_api_key(self) -> str:
        """Get LLM API key from environment variables, fallback to .env"""
        api_key = self._get_env_or_dotenv("LLM_API_KEY")
        if not api_key:
            print("❌ LLM_API_KEY not found in environment or .env")
            print("Please set LLM_API_KEY in your .env file or environment")
            sys.exit(1)
        return api_key
    
    def get_llm_base_url(self) -> str:
        """Get LLM base URL from environment variables, fallback to .env"""
        base_url = self._get_env_or_dotenv("LLM_BASE_URL")
        if not base_url:
            print("❌ LLM_BASE_URL not found in environment or .env")
            print("Please set LLM_BASE_URL in your .env file or environment")
            sys.exit(1)
        return base_url
    
    def get_semantic_scholar_api_key(self) -> Optional[str]:
        """Get Semantic Scholar API key from environment variables (optional), fallback to .env"""
        return self._get_env_or_dotenv("SEMANTIC_SCHOLAR_API_KEY")
    
    def get_tavily_api_key(self) -> Optional[str]:
        """Get Tavily API key from environment variables (optional), fallback to .env"""
        api_key = self._get_env_or_dotenv("TAVILY_API_KEY")
        if not api_key:
            print("⚠️ TAVILY_API_KEY not found in environment or .env")
            print("Web crawling will be used as fallback instead of Tavily API")
        return api_key
    
    def get_llm_model(self) -> str:
        """Get LLM model name from config"""
        return self._config.get("llm_model", "Qwen/Qwen3-30B-A3B-Instruct-2507")
    
    def get_llm_max_tokens(self) -> int:
        """Get LLM max tokens from config"""
        return self._config.get("llm_max_tokens", 100)
    
    def get_llm_temperature(self) -> float:
        """Get LLM temperature from config"""
        return self._config.get("llm_temperature", 0.7)
    
    def get_conferences(self) -> list:
        """Get conferences list from config"""
        return self._config.get("conferences", [])
    
    def get_year(self):
        """Get year(s) from config - can be int or list of ints"""
        year = self._config.get("year", 2024)
        if isinstance(year, list):
            return year
        else:
            return year
    
    def get_years_list(self) -> list:
        """Get year(s) as a list - always returns a list"""
        year = self.get_year()
        if isinstance(year, list):
            return year
        else:
            return [year]
    
    def get_topics(self) -> list:
        """Get topics list from config"""
        return self._config.get("topics", [])
    
    def get_interests(self) -> list:
        """Get interests list from config"""
        return self._config.get("interests", [])
    
    def get_semantic_scholar_result_limit(self) -> int:
        """Get Semantic Scholar result limit from config"""
        return self._config.get("semantic_scholar_result_limit", 1)


# Global config manager instance
config_manager = None


def get_config_manager(config_path: str = "./config.json") -> ConfigManager:
    """Get or create global config manager instance"""
    global config_manager
    if config_manager is None or config_manager.config_path != config_path:
        config_manager = ConfigManager(config_path)
    return config_manager