"""Ollama UI — main entry point."""

import streamlit as st
from utils import ollama_client as ollama

st.set_page_config(
    page_title="Ollama UI",
    page_icon="🦙",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("🦙 Ollama UI")
    st.divider()

    # Health check
    if ollama.is_running():
        version = ollama.get_version()
        st.success(f"Ollama running — v{version}")
    else:
        st.error("Ollama not reachable at `localhost:11434`")
        st.info("Start Ollama with: `ollama serve`")
        st.stop()

    # Model list
    st.subheader("Available models")
    try:
        models = ollama.list_models()
        if models:
            for m in models:
                size_gb = m.get("size", 0) / 1e9
                st.caption(f"• {m['name']} — {size_gb:.1f} GB")
        else:
            st.caption("No models installed yet.")
            st.info("Pull a model in the **Models** page.")
    except Exception as e:
        st.warning(f"Could not fetch models: {e}")

    st.divider()
    st.caption("Navigate using the pages above.")

# ---------------------------------------------------------------------------
# Home page
# ---------------------------------------------------------------------------

st.title("Welcome to Ollama UI")
st.markdown(
    """
Use the sidebar pages to get started:

| Page | What it does |
|------|-------------|
| 💬 **Chat** | Multi-turn conversation with any local model |
| 📦 **Models** | List, pull, inspect, and delete models |
| 🧪 **Playground** | Compare two models side-by-side on the same prompt |
"""
)

if ollama.is_running():
    running = ollama.list_running()
    if running:
        st.subheader("Currently loaded in memory")
        for m in running:
            st.write(f"- `{m['name']}`")
