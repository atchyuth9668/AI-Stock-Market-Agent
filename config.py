import os

from dotenv import load_dotenv

load_dotenv()


def get_secret(name):
    value = os.getenv(name)
    if value:
        return value

    try:
        import streamlit as st

        return st.secrets.get(name)
    except Exception:
        return None


GEMINI_API_KEY = get_secret("GEMINI_API_KEY")
