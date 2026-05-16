"""
Application configuration – loads environment variables from .env
"""
import os
import pathlib
from dotenv import load_dotenv

# Load .env from project root
BASE_DIR = pathlib.Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')

INSTANCE_DIR = BASE_DIR / 'instance'
INSTANCE_DIR.mkdir(exist_ok=True)


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dqg-secret-key-2024')
    UPLOAD_FOLDER = str(BASE_DIR / 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

    # MongoDB Atlas
    MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/dqg_db')
    MONGODB_DB_NAME = os.getenv('MONGODB_DB_NAME', 'dqg_db')

    # AI API keys
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')

    # Model names
    GEMINI_MODEL_NAME = os.getenv('GEMINI_MODEL_NAME', 'gemini-2.0-flash')
    OPENAI_MODEL_NAME = os.getenv('OPENAI_MODEL_NAME', 'gpt-4o-mini')
