import streamlit as st
from langchain_openai import ChatOpenAI

def get_chat_model():
    try:
        api_key = st.secrets["OPENAI_API_KEY"]
    except KeyError:
        raise RuntimeError(
            "OPENAI_API_KEY not found in .streamlit/secrets.toml"
        )

    return ChatOpenAI(
        api_key=api_key,
        model="gpt-4o-mini",
        temperature=0.3
    )
