# Enable generative answers

The project contains the integration. Model weights and personal credentials are separate. Use the local option on your laptop or configure the hosted option in the public deployment. The dashboard and saved reports work independently of AI.

## Local Windows setup with Ollama

1. Start the Ollama desktop app. Run `ollama list` and look for `qwen3:8b`. If needed, run `ollama pull qwen3:8b` once. This downloads a multi-gigabyte model. If the desktop app is unavailable, run `ollama serve` in a separate terminal.
2. From the extracted project folder, use PowerShell. The commands reuse the previous review environment.

~~~powershell
$python = "$HOME\zippto-release-review\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
$env:ZIPPTO_AI = "ollama"
& $python -m src.check_ai
& $python -m streamlit run app.py
~~~

If your machine is slow, try `ollama pull qwen3:4b` and set `$env:ZIPPTO_OLLAMA_MODEL = "qwen3:4b"` before starting. To create a new Python 3.12 environment instead, run `py -3.12 -m venv .venv` and use `$python = ".\.venv\Scripts\python.exe"`.

With no configuration the app checks the local Ollama model list on 127.0.0.1:11434. Detection is cached for 30 seconds. Restart Streamlit if you start Ollama afterwards. There is no automatic switch to a cloud service. Never expose your local Ollama port to the internet.

## Hosted Streamlit deployment

A public Streamlit server cannot use Ollama on your laptop. For the hosted dashboard, [create a private OpenRouter key](https://openrouter.ai/settings/keys). In Streamlit Community Cloud, open Advanced settings → Secrets and enter these two lines with your own key. Keep the key out of Git, chat and screenshots.

~~~toml
ZIPPTO_AI = "openrouter"
OPENROUTER_API_KEY = "replace-with-your-own-key"
~~~

The server requests only `openrouter/free`. OpenRouter selects an available free model. It and the selected provider receive the prompt and summaries. Model availability, context size and quality vary. Check [request limits](https://openrouter.ai/docs/api/reference/limits). A question can use two requests when the model asks for a recalculation. If the key is missing, the app uses analytics alone. If the request fails, it keeps the computed result. No automatic switch to another service.

## Alternative hosted provider

To use Gemini instead, create a key for an eligible free-tier project in [Google AI Studio](https://aistudio.google.com/apikey). Check [pricing and data use](https://ai.google.dev/gemini-api/docs/pricing) and the account’s limits. Free capacity depends on project eligibility and quota. A billing-enabled project may incur charges. The app cannot determine your billing status.

Set these values in the app's Streamlit Cloud Secrets settings. Replace the placeholder privately. Avoid placing the real key in Git, chat, browser code or screenshots.

~~~toml
ZIPPTO_AI = "gemini"
GEMINI_API_KEY = "replace-with-your-own-key"
ZIPPTO_GEMINI_MODEL = "gemini-3.1-flash-lite"
~~~

For local testing the same values can go in .streamlit/secrets.toml, which Git ignores. Environment variables take precedence. Remove a temporary PowerShell override with `Remove-Item Env:ZIPPTO_AI -ErrorAction SilentlyContinue`. To disable all providers set ZIPPTO_AI to "off". Keep the deployed server on Python 3.12.

## How to verify

- Open the floating icon and check the provider label. An available provider label indicates configuration or local model detection. A successful live response shows **AI interpretation** beneath a data card.
- Ask “Q6” and verify the night figure of −₹21.52 and the SQL. Then try “How would you advise the finance chief?” or “Why can night orders be on time more often but still take longer?”.
- Turn off Use AI and ask “Night orders”. The analytics engine should return 29,343. Turn it back on to restore generation. Help and table browsing always work directly.
- When an answer shows **Interpreted as**, check that the rewritten question and scope match the request. For missing facts, narrow the question. Only the fee waiver was randomized.
- A provider outage, rejected output or exhausted quota leaves the analytic result or a clarification. The initial local model load can be slow. The request budget is about 45 seconds locally or 18 seconds hosted. No automatic paid fallback is used.

## Privacy and design

The backend first computes a deterministic result. When AI is enabled, the provider gets the question, public study facts, a short result preview and the previous card’s metric, value and scope, if present. The hosted provider may process those inputs under its terms. Avoid entering private information. Turn off Use AI before sending a question to keep it on the analytics server. A simple sensitive-text filter is an extra precaution, not reliable redaction.

The model can request one rephrased question. The existing Python engine calculates that result and shows its interpretation. Model output never executes as SQL or Python. Generated commentary is separate from exact figures and SQL, and prose containing numerical digits is rejected. This does not guarantee a correct interpretation. A model can still misread language or explain a correlation incorrectly. Validate the displayed scope and underlying evidence.

Run `python -m pytest -q` with the analysis dependencies to check the simulated provider integrations, original calculations and app. Run `python -m src.check_ai` separately to check the live provider. The automatic tests make no requests to a paid model.
