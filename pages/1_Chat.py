"""Chat page — multi-turn streaming conversation with a local Ollama model."""

import time
import json
import streamlit as st
from utils import ollama_client as ollama

st.set_page_config(page_title="Chat", page_icon="💬", layout="wide")

# ---------------------------------------------------------------------------
# Sidebar controls
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("💬 Chat settings")
    st.divider()

    # Health guard
    if not ollama.is_running():
        st.error("Ollama not reachable.")
        st.stop()

    # Model selector
    try:
        models = ollama.list_models()
        model_names = [m["name"] for m in models]
    except Exception:
        model_names = []

    if not model_names:
        st.warning("No models installed. Pull one in the **Models** page.")
        st.stop()

    selected_model = st.selectbox("Model", model_names)

    st.divider()

    # System prompt
    system_prompt = st.text_area(
        "System prompt",
        value="You are a helpful assistant.",
        height=120,
    )

    st.divider()

    if st.button("🗑️ Clear conversation", use_container_width=True):
        st.session_state.chat_messages = []
        st.session_state.chat_stats = []
        st.rerun()

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

if "chat_stats" not in st.session_state:
    st.session_state.chat_stats = []

# ---------------------------------------------------------------------------
# Render existing messages
# ---------------------------------------------------------------------------

st.title("💬 Chat")

for i, msg in enumerate(st.session_state.chat_messages):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        # Show stats below assistant messages
        if msg["role"] == "assistant" and i // 2 < len(st.session_state.chat_stats):
            stat_idx = sum(1 for m in st.session_state.chat_messages[:i] if m["role"] == "assistant") - 1
            if 0 <= stat_idx < len(st.session_state.chat_stats):
                s = st.session_state.chat_stats[stat_idx]
                st.caption(
                    f"tokens: {s['eval_count']} · "
                    f"speed: {s['tokens_per_sec']:.1f} tok/s · "
                    f"total: {s['total_sec']:.2f}s"
                )

# ---------------------------------------------------------------------------
# Chat input
# ---------------------------------------------------------------------------

if prompt := st.chat_input("Message…"):
    # Append user message
    st.session_state.chat_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Build messages list (system + history)
    messages = [{"role": "system", "content": system_prompt}] + st.session_state.chat_messages

    # Stream assistant response
    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""
        final_chunk = {}
        start = time.time()

        try:
            for chunk in ollama.chat_stream(selected_model, messages):
                if chunk.get("done"):
                    final_chunk = chunk
                    break
                delta = chunk.get("message", {}).get("content", "")
                full_response += delta
                placeholder.markdown(full_response + "▌")

            placeholder.markdown(full_response)

        except Exception as e:
            st.error(f"Error: {e}")
            full_response = ""

    if full_response:
        st.session_state.chat_messages.append({"role": "assistant", "content": full_response})

        # Compute stats
        eval_count = final_chunk.get("eval_count", 0)
        eval_duration_ns = final_chunk.get("eval_duration", 1)
        total_duration_ns = final_chunk.get("total_duration", 1)
        tokens_per_sec = eval_count / (eval_duration_ns / 1e9) if eval_duration_ns else 0
        total_sec = total_duration_ns / 1e9

        st.session_state.chat_stats.append({
            "eval_count": eval_count,
            "tokens_per_sec": tokens_per_sec,
            "total_sec": total_sec,
        })

        st.rerun()
