"""Model manager — list, pull, inspect, and delete local Ollama models."""

import streamlit as st
from utils import ollama_client as ollama

st.set_page_config(page_title="Models", page_icon="📦", layout="wide")

if not ollama.is_running():
    st.error("Ollama not reachable at `localhost:11434`. Start it with `ollama serve`.")
    st.stop()

st.title("📦 Models")

# ---------------------------------------------------------------------------
# Running models
# ---------------------------------------------------------------------------

try:
    running = ollama.list_running()
except Exception:
    running = []

if running:
    st.subheader("Currently loaded in memory")
    cols = st.columns(len(running))
    for col, m in zip(cols, running):
        size_gb = m.get("size", 0) / 1e9
        vram_gb = m.get("size_vram", 0) / 1e9
        with col:
            st.metric(m["name"], f"{size_gb:.1f} GB", f"VRAM: {vram_gb:.1f} GB")
    st.divider()

# ---------------------------------------------------------------------------
# Local models table
# ---------------------------------------------------------------------------

st.subheader("Installed models")

try:
    models = ollama.list_models()
except Exception as e:
    st.error(f"Could not fetch models: {e}")
    models = []

if not models:
    st.info("No models installed yet. Pull one below.")
else:
    # Build display rows
    rows = []
    for m in models:
        details = m.get("details", {})
        rows.append({
            "Name": m["name"],
            "Size": f"{m.get('size', 0) / 1e9:.2f} GB",
            "Family": details.get("family", "—"),
            "Parameters": details.get("parameter_size", "—"),
            "Quantization": details.get("quantization_level", "—"),
            "Modified": m.get("modified_at", "")[:10],
        })

    st.dataframe(rows, use_container_width=True, hide_index=True)

    # ---------------------------------------------------------------------------
    # Inspect model
    # ---------------------------------------------------------------------------

    st.subheader("Inspect model")
    model_names = [m["name"] for m in models]
    inspect_name = st.selectbox("Select a model to inspect", model_names, key="inspect_select")

    if st.button("Show details", key="btn_inspect"):
        with st.spinner("Fetching model info…"):
            try:
                info = ollama.show_model(inspect_name)
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**Modelfile**")
                    st.code(info.get("modelfile", "—"), language="text")
                with col2:
                    st.markdown("**Parameters**")
                    st.code(info.get("parameters", "—") or "—", language="text")
                    st.markdown("**Template**")
                    st.code(info.get("template", "—") or "—", language="text")
            except Exception as e:
                st.error(f"Could not fetch info: {e}")

    st.divider()

    # ---------------------------------------------------------------------------
    # Delete model
    # ---------------------------------------------------------------------------

    st.subheader("Delete model")
    delete_name = st.selectbox("Select a model to delete", model_names, key="delete_select")

    confirm = st.checkbox(f'I confirm I want to delete **{delete_name}**', key="delete_confirm")
    if st.button("🗑️ Delete", disabled=not confirm, type="primary", key="btn_delete"):
        with st.spinner(f"Deleting {delete_name}…"):
            try:
                ollama.delete_model(delete_name)
                st.success(f"`{delete_name}` deleted.")
                st.rerun()
            except Exception as e:
                st.error(f"Delete failed: {e}")

    st.divider()

# ---------------------------------------------------------------------------
# Pull a model
# ---------------------------------------------------------------------------

st.subheader("Pull a model")
st.caption("Enter any model name from [ollama.com/library](https://ollama.com/library), e.g. `llama3.2`, `mistral`, `phi3:mini`")

pull_name = st.text_input("Model name", placeholder="llama3.2")

if st.button("⬇️ Pull", disabled=not pull_name.strip(), type="primary", key="btn_pull"):
    name = pull_name.strip()
    status_box = st.empty()
    progress_bar = st.progress(0, text="Starting…")

    try:
        for chunk in ollama.pull_model(name):
            status = chunk.get("status", "")
            completed = chunk.get("completed", 0)
            total = chunk.get("total", 0)

            if total > 0:
                pct = completed / total
                mb_done = completed / 1e6
                mb_total = total / 1e6
                progress_bar.progress(pct, text=f"{status} — {mb_done:.0f} / {mb_total:.0f} MB")
            else:
                progress_bar.progress(0, text=status)

            status_box.caption(status)

        progress_bar.progress(1.0, text="Done!")
        st.success(f"`{name}` pulled successfully.")
        st.rerun()

    except Exception as e:
        st.error(f"Pull failed: {e}")
