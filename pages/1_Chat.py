"""Chat page — multi-turn streaming conversation with a local Ollama model."""

import time
import streamlit as st
from utils import ollama_client as ollama
from utils import settings_manager as sm

st.set_page_config(page_title="Chat", page_icon="💬", layout="wide")

# ---------------------------------------------------------------------------
# Load settings
# ---------------------------------------------------------------------------

settings = sm.load()
gen = settings["generation"]
ui = settings["ui"]

# ---------------------------------------------------------------------------
# Sidebar controls
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("💬 Chat settings")
    st.divider()

    if not ollama.is_running():
        st.error("Ollama not reachable. Go to **Settings** to start the server.")
        st.stop()

    try:
        models = ollama.list_models()
        model_names = [m["name"] for m in models]
    except Exception:
        model_names = []

    if not model_names:
        st.warning("No models installed. Pull one in the **Models** page.")
        st.stop()

    # Default model from settings
    default_idx = 0
    if settings["defaults"]["model"] in model_names:
        default_idx = model_names.index(settings["defaults"]["model"])

    selected_model = st.selectbox("Model", model_names, index=default_idx)

    st.divider()

    system_prompt = st.text_area(
        "System prompt",
        value=settings["defaults"]["system_prompt"],
        height=100,
    )

    with st.expander("Generation options", expanded=False):
        temperature  = st.slider("Temperature",    0.0, 2.0,  float(gen["temperature"]),  0.05)
        top_p        = st.slider("Top-p",          0.0, 1.0,  float(gen["top_p"]),        0.05)
        top_k        = st.slider("Top-k",          1,   100,  int(gen["top_k"]))
        num_predict  = st.number_input("Max tokens (−1 = unlimited)", min_value=-1,
                                       value=int(gen["num_predict"]), step=64)
        repeat_penalty = st.slider("Repeat penalty", 0.5, 2.0, float(gen["repeat_penalty"]), 0.05)
        num_ctx      = st.number_input("Context window", min_value=512,
                                       value=int(gen["num_ctx"]), step=512)
        seed         = st.number_input("Seed (0 = random)", min_value=0,
                                       value=int(gen["seed"]), step=1)

    streaming_on = st.toggle("Streaming", value=ui["streaming"])
    show_stats   = st.toggle("Show token stats", value=ui["show_token_stats"])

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

options = {
    "temperature":    temperature,
    "top_p":          top_p,
    "top_k":          int(top_k),
    "num_predict":    int(num_predict),
    "repeat_penalty": repeat_penalty,
    "num_ctx":        int(num_ctx),
}
if seed > 0:
    options["seed"] = int(seed)

# ---------------------------------------------------------------------------
# Render existing messages
# ---------------------------------------------------------------------------

st.title("💬 Chat")

assistant_count = 0
for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant":
            if show_stats and assistant_count < len(st.session_state.chat_stats):
                s = st.session_state.chat_stats[assistant_count]
                st.caption(
                    f"tokens: {s['eval_count']} · "
                    f"speed: {s['tokens_per_sec']:.1f} tok/s · "
                    f"total: {s['total_sec']:.2f}s"
                )
            assistant_count += 1

# ---------------------------------------------------------------------------
# Chat input
# ---------------------------------------------------------------------------

if prompt := st.chat_input("Message…"):
    st.session_state.chat_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    messages = [{"role": "system", "content": system_prompt}] + st.session_state.chat_messages

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""
        final_chunk = {}

        try:
            if streaming_on:
                for chunk in ollama.chat_stream(selected_model, messages, options, stream=True):
                    if chunk.get("done"):
                        final_chunk = chunk
                        break
                    full_response += chunk.get("message", {}).get("content", "")
                    placeholder.markdown(full_response + "▌")
                placeholder.markdown(full_response)
            else:
                with st.spinner("Thinking…"):
                    for chunk in ollama.chat_stream(selected_model, messages, options, stream=False):
                        full_response = chunk.get("message", {}).get("content", "")
                        final_chunk = chunk
                placeholder.markdown(full_response)

        except Exception as e:
            st.error(f"Error: {e}")
            full_response = ""

    if full_response:
        st.session_state.chat_messages.append({"role": "assistant", "content": full_response})

        eval_count     = final_chunk.get("eval_count", 0)
        eval_ns        = final_chunk.get("eval_duration", 1)
        total_ns       = final_chunk.get("total_duration", 1)
        tokens_per_sec = eval_count / (eval_ns / 1e9) if eval_ns else 0

        st.session_state.chat_stats.append({
            "eval_count":    eval_count,
            "tokens_per_sec": tokens_per_sec,
            "total_sec":     total_ns / 1e9,
        })

        st.rerun()
