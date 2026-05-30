import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

APP_TITLE = "Supervisory Ratio Compliance Risk"


def get_secret_or_env(name: str, default: str = "") -> str:
    """Safely read Streamlit secrets, then fall back to environment variables."""
    try:
        return st.secrets.get(name, os.getenv(name, default))
    except Exception:
        return os.getenv(name, default)


def load_page_config() -> None:
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
