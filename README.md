# Local Web Analyzer

A small Streamlit app that downloads a webpage, extracts its readable text, and asks a local Ollama model to summarize the site's mission or vision, features, and value proposition. You can then ask follow-up questions grounded in the same page text.

Each assistant response also has **Read aloud** and **Stop** controls. Speech uses the browser's built-in text-to-speech voice.

## Requirements

- Python 3.10 or newer
- [Ollama](https://ollama.com/download) installed and running locally
- The `deepseek-r1:latest` model (or another model available in your Ollama installation)

## Run it

From this directory, create and activate a virtual environment, then install the Python packages:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

If Ollama is not already running, start its local service. Then download the default model:

```bash
ollama serve
# In another terminal:
ollama pull deepseek-r1:latest
```

Launch Streamlit:

```bash
streamlit run main.py
```

Open the local address printed by Streamlit, enter an `http://` or `https://` URL, and select **Analyze website**. Use the sidebar to change the Ollama host, model, or maximum scraped text length. You can also set `OLLAMA_HOST` and `OLLAMA_MODEL` environment variables before starting the app.

The scraper uses requests and BeautifulSoup, so pages whose main content is rendered only by JavaScript may not provide enough text for analysis.

## Project layout

- `main.py` — Streamlit UI and session state
- `scraper.py` — URL validation, HTML fetching, and text extraction
- `llm.py` — Ollama prompts and chat responses
- `speech.py` — browser text-to-speech controls
- `requirements.txt` — Python dependencies
