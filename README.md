# Ollama UI

A local web interface for [Ollama](https://ollama.com) built with Streamlit.

**Features**
- 💬 **Chat** — multi-turn streaming conversations with any local model
- 📦 **Models** — list, pull, inspect, and delete models with a live progress bar
- 🧪 **Playground** — run the same prompt on two models side-by-side and compare speed
- ⚙️ **Settings** — start/stop the Ollama server, configure generation defaults, connection URL

---

## Requirements

- Python 3.10 or newer
- [Ollama](https://ollama.com/download) installed on the same machine (or accessible on your network)

---

## Installation

### macOS

```bash
# 1. Install Ollama (skip if already installed)
brew install ollama
# or download the .dmg from https://ollama.com/download

# 2. Clone the repo
git clone https://github.com/MichaelDuchateau/ollama-ui.git
cd ollama-ui

# 3. Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 4. Run
streamlit run app.py
```

---

### Linux (Ubuntu / Debian / Arch)

```bash
# 1. Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 2. Clone the repo
git clone https://github.com/MichaelDuchateau/ollama-ui.git
cd ollama-ui

# 3. Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 4. Run
streamlit run app.py
```

> The Settings page can start/stop `ollama serve` for you. Alternatively start it
> manually in a separate terminal with `ollama serve` before opening the UI.

---

### Windows

**Option A — Native (PowerShell)**

```powershell
# 1. Install Ollama
# Download and run the installer from https://ollama.com/download/windows

# 2. Clone the repo
git clone https://github.com/MichaelDuchateau/ollama-ui.git
cd ollama-ui

# 3. Create a virtual environment and install dependencies
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 4. Run
streamlit run app.py
```

> On Windows, the Start/Stop buttons in Settings use `SIGTERM` which may not work
> in all cases. If the server doesn't stop, kill it from Task Manager or run
> `taskkill /IM ollama.exe /F` in PowerShell.

**Option B — WSL 2 (recommended for best compatibility)**

```bash
# Inside your WSL terminal, follow the Linux instructions above.
# Streamlit will print a local URL — open it in your Windows browser.
```

---

### Docker (any OS)

```bash
# 1. Build the image
docker build -t ollama-ui .

# 2. Run (connects to Ollama on the host)
docker run -p 8501:8501 ollama-ui
```

Then open `http://localhost:8501` in your browser.

> You will need to set the Ollama base URL in Settings to `http://host.docker.internal:11434`
> so the container can reach Ollama running on your host machine.

*(A `Dockerfile` is not yet included — contributions welcome.)*

---

## First run

1. Open `http://localhost:8501` in your browser.
2. Go to **⚙️ Settings** and click **▶ Start** if Ollama is not already running.
3. Go to **📦 Models** and pull a model, e.g. `llama3.2` or `mistral`.
4. Go to **💬 Chat** and start talking.

---

## Configuration

All settings are saved to `settings.json` in the project root (gitignored).

| Setting | Default | Description |
|---------|---------|-------------|
| Ollama base URL | `http://localhost:11434` | Change this to reach a remote Ollama instance |
| Timeout | `30s` | HTTP request timeout |
| Default model | *(first installed)* | Pre-selected in Chat and Playground |
| Temperature | `0.8` | Randomness of responses |
| Top-p | `0.9` | Nucleus sampling threshold |
| Top-k | `40` | Top-k sampling |
| Max tokens | `512` | Set to `-1` for unlimited |
| Context window | `2048` | `num_ctx` passed to Ollama |
| Streaming | `on` | Toggle for all pages |
| Token stats | `on` | Show speed and token count after responses |

---

## Project structure

```
ollama-ui/
├── app.py                  # Entry point — home page and sidebar health check
├── requirements.txt
├── pages/
│   ├── 1_Chat.py           # Multi-turn chat
│   ├── 2_Models.py         # Model manager
│   ├── 3_Playground.py     # Side-by-side comparison
│   └── 4_Settings.py       # Server control + settings
└── utils/
    ├── ollama_client.py    # Ollama REST API wrapper
    └── settings_manager.py # Load/save settings.json
```

---

## Connecting to a remote Ollama instance

If Ollama is running on another machine on your network:

1. On the remote machine, start Ollama so it listens on all interfaces:
   ```bash
   OLLAMA_HOST=0.0.0.0 ollama serve
   ```
2. In the UI, go to **Settings** → **Ollama base URL** and enter
   `http://<remote-ip>:11434`, then save.

---

## License

MIT
