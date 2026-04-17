"""Settings — server control, connection, generation defaults, UI preferences."""

import os
import shutil
import signal
import subprocess
import threading
import time

import streamlit as st
from utils import settings_manager as sm
from utils import ollama_client as ollama

st.set_page_config(page_title="Settings", page_icon="⚙️", layout="wide")

# ---------------------------------------------------------------------------
# Session state init
# ---------------------------------------------------------------------------

if "ollama_proc" not in st.session_state:
    st.session_state.ollama_proc = None   # Popen handle if we started it

if "ollama_logs" not in st.session_state:
    st.session_state.ollama_logs = []     # list of log lines

if "log_thread" not in st.session_state:
    st.session_state.log_thread = None


def _tail_logs(proc: subprocess.Popen) -> None:
    """Background thread: read stdout lines from the managed process."""
    for line in iter(proc.stdout.readline, b""):
        st.session_state.ollama_logs.append(line.decode(errors="replace").rstrip())
        if len(st.session_state.ollama_logs) > 200:
            st.session_state.ollama_logs = st.session_state.ollama_logs[-200:]


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

st.title("⚙️ Settings")

settings = sm.load()

# ===========================================================================
# SECTION 1 — Server control
# ===========================================================================

st.header("🖥️ Server control")

ollama_bin = shutil.which("ollama")
running = ollama.is_running()
managed = st.session_state.ollama_proc is not None

# Check if our managed process died
if managed and st.session_state.ollama_proc.poll() is not None:
    st.session_state.ollama_proc = None
    st.session_state.log_thread = None
    managed = False

# Status row
status_col, ver_col, pid_col = st.columns(3)
with status_col:
    if running:
        st.success("● Running")
    else:
        st.error("● Stopped")

with ver_col:
    if running:
        try:
            st.metric("Version", ollama.get_version())
        except Exception:
            st.metric("Version", "—")
    else:
        st.metric("Version", "—")

with pid_col:
    if managed and st.session_state.ollama_proc:
        st.metric("PID (managed)", st.session_state.ollama_proc.pid)
    elif running:
        st.metric("PID", "external")
    else:
        st.metric("PID", "—")

st.divider()

if not ollama_bin:
    st.warning("`ollama` binary not found on PATH. Install Ollama first: https://ollama.com/download")
else:
    btn_col1, btn_col2, btn_col3 = st.columns([1, 1, 4])

    with btn_col1:
        start_disabled = running
        if st.button("▶ Start", disabled=start_disabled, use_container_width=True, type="primary"):
            try:
                proc = subprocess.Popen(
                    [ollama_bin, "serve"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    env={**os.environ},
                )
                st.session_state.ollama_proc = proc
                st.session_state.ollama_logs = []
                t = threading.Thread(target=_tail_logs, args=(proc,), daemon=True)
                t.start()
                st.session_state.log_thread = t
                time.sleep(1)  # give it a moment to boot
                st.rerun()
            except Exception as e:
                st.error(f"Failed to start: {e}")

    with btn_col2:
        stop_disabled = not running or not managed
        if st.button("⏹ Stop", disabled=stop_disabled, use_container_width=True):
            proc = st.session_state.ollama_proc
            if proc:
                proc.send_signal(signal.SIGTERM)
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                st.session_state.ollama_proc = None
                st.session_state.log_thread = None
                st.rerun()

    if running and not managed:
        st.caption("⚠️ Ollama is running but was not started from this UI — Stop is disabled.")

    # Live logs
    if st.session_state.ollama_logs:
        with st.expander("📋 Server logs", expanded=False):
            st.code("\n".join(st.session_state.ollama_logs[-100:]), language="text")
            if st.button("🔄 Refresh logs"):
                st.rerun()

st.divider()

# ===========================================================================
# SECTION 2 — Settings form
# ===========================================================================

with st.form("settings_form"):

    # -----------------------------------------------------------------------
    # Connection
    # -----------------------------------------------------------------------
    st.subheader("🔌 Connection")
    c1, c2 = st.columns([3, 1])
    with c1:
        base_url = st.text_input("Ollama base URL", value=settings["connection"]["base_url"])
    with c2:
        timeout = st.number_input("Timeout (s)", min_value=1, max_value=300,
                                  value=settings["connection"]["timeout"])

    st.divider()

    # -----------------------------------------------------------------------
    # Model defaults
    # -----------------------------------------------------------------------
    st.subheader("🤖 Model defaults")

    try:
        model_names = [m["name"] for m in ollama.list_models()]
    except Exception:
        model_names = []

    default_model_idx = 0
    if settings["defaults"]["model"] in model_names:
        default_model_idx = model_names.index(settings["defaults"]["model"])

    if model_names:
        default_model = st.selectbox("Default model", model_names, index=default_model_idx)
    else:
        default_model = st.text_input("Default model", value=settings["defaults"]["model"],
                                      placeholder="No models installed yet")

    default_system = st.text_area("Default system prompt",
                                  value=settings["defaults"]["system_prompt"], height=100)

    st.divider()

    # -----------------------------------------------------------------------
    # Generation parameters
    # -----------------------------------------------------------------------
    st.subheader("🎛️ Generation parameters")
    st.caption("Used as defaults in Chat and Playground. Each page can override locally.")

    g = settings["generation"]
    ga, gb = st.columns(2)
    with ga:
        temperature  = st.slider("Temperature",    0.0,  2.0,  float(g["temperature"]),  0.05)
        top_p        = st.slider("Top-p",          0.0,  1.0,  float(g["top_p"]),        0.05)
        top_k        = st.slider("Top-k",          1,    100,  int(g["top_k"]))
        repeat_penalty = st.slider("Repeat penalty", 0.5, 2.0, float(g["repeat_penalty"]), 0.05)
    with gb:
        num_predict  = st.number_input("Max tokens (−1 = unlimited)", min_value=-1,
                                       value=int(g["num_predict"]), step=64)
        num_ctx      = st.number_input("Context window (num_ctx)",    min_value=512,
                                       value=int(g["num_ctx"]),     step=512)
        seed         = st.number_input("Seed (0 = random)",           min_value=0,
                                       value=int(g["seed"]),        step=1)

    st.divider()

    # -----------------------------------------------------------------------
    # UI preferences
    # -----------------------------------------------------------------------
    st.subheader("🖼️ UI preferences")
    p1, p2 = st.columns(2)
    with p1:
        show_token_stats = st.toggle("Show token stats", value=settings["ui"]["show_token_stats"])
    with p2:
        streaming = st.toggle("Streaming responses", value=settings["ui"]["streaming"])

    st.divider()

    # -----------------------------------------------------------------------
    # Submit / Reset
    # -----------------------------------------------------------------------
    save_col, reset_col = st.columns([1, 5])
    with save_col:
        submitted = st.form_submit_button("💾 Save settings", type="primary", use_container_width=True)
    with reset_col:
        reset_clicked = st.form_submit_button("↺ Reset to defaults", use_container_width=False)

if submitted:
    new_settings = {
        "connection": {"base_url": base_url, "timeout": int(timeout)},
        "defaults":   {"model": default_model, "system_prompt": default_system},
        "generation": {
            "temperature":    temperature,
            "top_p":          top_p,
            "top_k":          int(top_k),
            "num_predict":    int(num_predict),
            "seed":           int(seed),
            "repeat_penalty": repeat_penalty,
            "num_ctx":        int(num_ctx),
        },
        "ui": {
            "show_token_stats": show_token_stats,
            "streaming":        streaming,
        },
    }
    sm.save(new_settings)
    st.success("Settings saved to `settings.json`.")

if reset_clicked:
    sm.reset()
    st.success("Settings reset to defaults.")
    st.rerun()
