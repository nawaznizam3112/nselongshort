import os
from dotenv import load_dotenv

load_dotenv()

def get_secret(key: str, default: str = "") -> str:
    # 1. Check Streamlit Community Cloud secrets if running inside Streamlit
    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    # 2. Fallback to environment variables / .env
    return os.getenv(key, default)

KITE_API_KEY = get_secret("KITE_API_KEY")
KITE_API_SECRET = get_secret("KITE_API_SECRET")
KITE_ACCESS_TOKEN = get_secret("KITE_ACCESS_TOKEN")
GEMINI_API_KEY = get_secret("GEMINI_API_KEY")
TELEGRAM_BOT_TOKEN = get_secret("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = get_secret("TELEGRAM_CHAT_ID")
NEWSAPI_KEY = get_secret("NEWSAPI_KEY")
