"""Prompt playground — compare two Ollama models side-by-side."""

import time
import threading
import streamlit as st
from utils import ollama_client as ollama
from utils import settings_manager as sm

st.set_page_config(page_title="Playground", page_icon="🧪", layout="wide")

if not ollama.is_running():
    st.error("Ollama not reachable at `localhost:11434`. Go to **Settings** to start the server.")
    st.stop()

try:
    models = ollama.list_models()
    model_names = [m["name"] for m in models]
except Exception:
    model_names = []

if len(model_names) < 1:
    st.warning("No models installed. Pull one in the **Models** page.")
    st.stop()

# ---------------------------------------------------------------------------
# Load settings
# ---------------------------------------------------------------------------

settings = sm.load()
gen = settings["generation"]
ui = settings["ui"]

# ---------------------------------------------------------------------------
# Sidebar — generation options (pre-filled from settings)
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("🧪 Generation options")
    st.caption("Applied to both models.")
    st.divider()

    temperature    = st.slider("Temperature",    0.0, 2.0,  float(gen["temperature"]),  0.05)
    top_p          = st.slider("Top-p",          0.0, 1.0,  float(gen["top_p"]),        0.05)
    top_k          = st.slider("Top-k",          1,   100,  int(gen["top_k"]))
    num_predict    = st.number_input("Max tokens (−1 = unlimited)", min_value=-1,
                                     value=int(gen["num_predict"]), step=64)
    repeat_penalty = st.slider("Repeat penalty", 0.5, 2.0,  float(gen["repeat_penalty"]), 0.05)
    num_ctx        = st.number_input("Context window", min_value=512,
                                     value=int(gen["num_ctx"]), step=512)
    seed           = st.number_input("Seed (0 = random)", min_value=0,
                                     value=int(gen["seed"]), step=1)

    st.divider()
    streaming_on = st.toggle("Streaming", value=ui["streaming"])
    show_stats   = st.toggle("Show token stats", value=ui["show_token_stats"])

    system_prompt = st.text_area("System prompt",
                                 value=settings["defaults"]["system_prompt"], height=100)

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
# Model selectors
# ---------------------------------------------------------------------------

st.title("🧪 Playground")
st.caption("Run the same prompt on two models simultaneously and compare results.")

default_idx = 0
if settings["defaults"]["model"] in model_names:
    default_idx = model_names.index(settings["defaults"]["model"])

col_a, col_b = st.columns(2)
with col_a:
    model_a = st.selectbox("Model A", model_names, index=default_idx, key="model_a")
with col_b:
    model_b = st.selectbox("Model B", model_names,
                            index=min(default_idx + 1, len(model_names) - 1), key="model_b")

st.divider()

prompt = st.text_area("Prompt", placeholder="Enter your prompt here…", height=120)
run = st.button("▶ Run", type="primary", disabled=not prompt.strip())

# ---------------------------------------------------------------------------
# Response columns
# ---------------------------------------------------------------------------

resp_col_a, resp_col_b = st.columns(2)

with resp_col_a:
    st.markdown(f"### {model_a}")
    placeholder_a = st.empty()
    stats_a = st.empty()

with resp_col_b:
    st.markdown(f"### {model_b}")
    placeholder_b = st.empty()
    stats_b = st.empty()

# ---------------------------------------------------------------------------
# Streaming helpers
# ---------------------------------------------------------------------------

def stream_model(model: str, messages: list, opts: dict, do_stream: bool, result: dict, key: str):
    result[key] = {"text": "", "done": False, "error": None, "stats": {}}
    try:
        for chunk in ollama.chat_stream(model, messages, opts, stream=do_stream):
            if chunk.get("done"):
                eval_count = chunk.get("eval_count", 0)
                eval_ns    = chunk.get("eval_duration", 1)
                total_ns   = chunk.get("total_duration", 1)
                result[key]["stats"] = {
                    "tokens":      eval_count,
                    "tok_per_sec": eval_count / (eval_ns / 1e9) if eval_ns else 0,
                    "total_sec":   total_ns / 1e9,
                }
                break
            if do_stream:
                result[key]["text"] += chunk.get("message", {}).get("content", "")
            else:
                result[key]["text"] = chunk.get("message", {}).get("content", "")
    except Exception as e:
        result[key]["error"] = str(e)
    result[key]["done"] = True


if run and prompt.strip():
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": prompt.strip()},
    ]

    result = {}
    thread_a = threading.Thread(
        target=stream_model, args=(model_a, messages, options, streaming_on, result, "a"))
    thread_b = threading.Thread(
        target=stream_model, args=(model_b, messages, options, streaming_on, result, "b"))
    thread_a.start()
    thread_b.start()

    if streaming_on:
        while thread_a.is_alive() or thread_b.is_alive():
            time.sleep(0.08)
            for key, ph, _ in [("a", placeholder_a, stats_a), ("b", placeholder_b, stats_b)]:
                if key in result:
                    done = result[key]["done"]
                    ph.markdown(result[key]["text"] + ("" if done else "▌"))
    else:
        with st.spinner("Waiting for both models…"):
            thread_a.join()
            thread_b.join()

    thread_a.join()
    thread_b.join()

    # Final render
    for key, ph, stats_ph, model_name in [
        ("a", placeholder_a, stats_a, model_a),
        ("b", placeholder_b, stats_b, model_b),
    ]:
        if key not in result:
            continue
        if result[key].get("error"):
            ph.error(result[key]["error"])
        else:
            ph.markdown(result[key]["text"])
            s = result[key].get("stats", {})
            if s and show_stats:
                stats_ph.caption(
                    f"tokens: {s['tokens']} · "
                    f"speed: {s['tok_per_sec']:.1f} tok/s · "
                    f"total: {s['total_sec']:.2f}s"
                )

    # Winner banner
    sa = result.get("a", {}).get("stats", {})
    sb = result.get("b", {}).get("stats", {})
    if sa and sb and show_stats:
        st.divider()
        spd_a, spd_b = sa["tok_per_sec"], sb["tok_per_sec"]
        faster     = model_a if spd_a >= spd_b else model_b
        faster_spd = max(spd_a, spd_b)
        slower_spd = min(spd_a, spd_b)
        diff_pct   = ((faster_spd - slower_spd) / slower_spd * 100) if slower_spd else 0
        st.info(
            f"⚡ **{faster}** was {diff_pct:.0f}% faster "
            f"({faster_spd:.1f} tok/s vs {slower_spd:.1f} tok/s)"
        )
