"""Configuration settings for the Recursive AI Teacher application."""
import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict, Any, Optional, List, Union
import json

# Load environment variables from .env file
load_dotenv()

# Base directory of the project
BASE_DIR = Path(__file__).parent.parent.parent

class Config:
    """Base configuration class."""
    # Application settings
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Database settings (PostgreSQL)
    DB_USER: str = os.getenv('POSTGRES_USER', 'postgres')
    DB_PASSWORD: str = os.getenv('POSTGRES_PASSWORD', 'postgres')
    DB_HOST: str = os.getenv('POSTGRES_HOST', 'localhost')
    DB_PORT: str = os.getenv('POSTGRES_PORT', '5432')
    DB_NAME: str = os.getenv('POSTGRES_DB', 'recursive_ai_teacher')
    
    # Construct database URI
    SQLALCHEMY_DATABASE_URI: str = os.getenv(
        'DATABASE_URL',
        f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
    )
    
    # For backward compatibility
    DATABASE_URI: str = SQLALCHEMY_DATABASE_URI
    
    # AI Model settings
    OPENAI_API_KEY: str = os.getenv('OPENAI_API_KEY', '')
    MODEL_NAME: str = os.getenv('MODEL_NAME', 'gpt-4')
    EMBEDDING_MODEL: str = os.getenv('EMBEDDING_MODEL', 'all-MiniLM-L6-v2')
    
    # JWT settings
    JWT_SECRET_KEY: str = os.getenv('JWT_SECRET_KEY', 'dev-jwt-secret-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES: int = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 86400))  # 24 hours
    JWT_REFRESH_TOKEN_EXPIRES: int = int(os.getenv('JWT_REFRESH_TOKEN_EXPIRES', 2592000))  # 30 days
    
    # Learning parameters
    DEFAULT_LEARNING_RATE: float = float(os.getenv('DEFAULT_LEARNING_RATE', '0.1'))
    MAX_ATTEMPTS_PER_PROBLEM: int = int(os.getenv('MAX_ATTEMPTS_PER_PROBLEM', '3'))
    
    # Paths
    DATA_DIR: Path = BASE_DIR / 'data'
    KNOWLEDGE_GRAPH_PATH: Path = DATA_DIR / 'knowledge_graph.json'
    
    # CORS settings
    CORS_ORIGINS: List[str] = os.getenv('CORS_ORIGINS', 'http://localhost:8501').split(',')
    
    # File upload settings
    UPLOAD_FOLDER: Path = DATA_DIR / 'uploads'
    MAX_CONTENT_LENGTH: int = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS: List[str] = ['png', 'jpg', 'jpeg', 'gif', 'pdf', 'txt']
    
    # Email settings
    MAIL_SERVER: str = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT: int = int(os.getenv('MAIL_PORT', 587))
    MAIL_USE_TLS: bool = os.getenv('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USERNAME: str = os.getenv('MAIL_USERNAME', '')
    MAIL_PASSWORD: str = os.getenv('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER: str = os.getenv('MAIL_DEFAULT_SENDER', 'noreply@recursive-ai-teacher.com')
    
    # Cache settings
    CACHE_TYPE: str = os.getenv('CACHE_TYPE', 'simple')
    CACHE_DEFAULT_TIMEOUT: int = int(os.getenv('CACHE_DEFAULT_TIMEOUT', 300))  # 5 minutes
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Convert config to dictionary."""
        return {
            'DEBUG': cls.DEBUG,
            'DATABASE_URI': cls.DATABASE_URI,
            'MODEL_NAME': cls.MODEL_NAME,
            'EMBEDDING_MODEL': cls.EMBEDDING_MODEL,
            'DEFAULT_LEARNING_RATE': cls.DEFAULT_LEARNING_RATE,
            'MAX_ATTEMPTS_PER_PROBLEM': cls.MAX_ATTEMPTS_PER_PROBLEM,
            'DATA_DIR': str(cls.DATA_DIR),
            'KNOWLEDGE_GRAPH_PATH': str(cls.KNOWLEDGE_GRAPH_PATH)
        }
    
    @classmethod
    def ensure_directories_exist(cls) -> None:
        """Ensure all required directories exist."""
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)

# Initialize config
Config.ensure_directories_exist()

# Create .env.example if it doesn't exist
ENV_EXAMPLE = """# Application Settings
DEBUG=True
SECRET_KEY=your-secret-key-here

# Database Settings
DATABASE_URI=sqlite:///./data/recursive_ai_teacher.db

# AI Model Settings
MODEL_NAME=gpt-4
EMBEDDING_MODEL=all-MiniLM-L6-v2

# Learning Parameters
DEFAULT_LEARNING_RATE=0.1
MAX_ATTEMPTS_PER_PROBLEM=3
"""

def create_env_example() -> None:
    """Create .env.example file if it doesn't exist."""
    env_example_path = BASE_DIR / '.env.example'
    if not env_example_path.exists():
        with open(env_example_path, 'w') as f:
            f.write(ENV_EXAMPLE)

# Create .env.example if it doesn't exist
create_env_example()
