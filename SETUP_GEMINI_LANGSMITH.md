# 🚀 Setup Guide: Gemini + LangSmith

This project is configured to use **Google Gemini** for LLM calls and **LangSmith** for distributed tracing and monitoring.

## Step 1: Get Your Google API Key

1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Click **"Create API Key"** (in a new project or existing one)
3. Copy the key

```bash
# Add to .env
GOOGLE_API_KEY=<your_key_here>
```

## Step 2: Get Your LangSmith API Key

1. Go to [LangSmith](https://smith.langchain.com)
2. Sign up or log in
3. Go to **Settings** → **API Keys**
4. Create a new API key
5. Copy it

```bash
# Add to .env
LANGCHAIN_API_KEY=<your_key_here>
LANGCHAIN_PROJECT=cryptobros-poc
```

## Step 3: Set Up Your `.env` File

```bash
# Copy the example
cp .env.example .env

# Edit .env with your tokens
cat .env
```

Your `.env` should look like:

```env
# Google Gemini
GOOGLE_API_KEY=AIza...
GOOGLE_MODEL=gemini-1.5-flash

# LangSmith Tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...
LANGCHAIN_PROJECT=cryptobros-poc

# Optional
TAVILY_API_KEY=tvly-...
DB_PATH=cryptobros.db
```

## Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `langchain-google-genai` — Gemini integration
- `langgraph` — Agent orchestration
- `langchain-community` — Tools (news, utilities)
- All other dependencies

## Step 5: Run with Full Tracing

```bash
# Basic run
python main.py

# With live dashboard
python main.py --verbose

# Save output to file
python main.py --save

# Analyze specific assets only
python main.py --symbols BTC ETH
```

## Step 6: Monitor in LangSmith

1. Open your LangSmith project dashboard
2. Click **"Runs"** to see real-time execution traces
3. Click any run to see:
   - Full state at each node
   - LLM prompts and responses
   - Token usage
   - Latency metrics
   - Error details

## Models Available

**Gemini 1.5 Flash** (default, faster, cheaper):
```env
GOOGLE_MODEL=gemini-1.5-flash
```

**Gemini 1.5 Pro** (higher quality reasoning):
```env
GOOGLE_MODEL=gemini-1.5-pro
```

**Gemini 2.0 Flash** (latest, experimental):
```env
GOOGLE_MODEL=gemini-2.0-flash
```

## Pricing (Gemini 1.5 Flash)

- **Input:** $0.075 per 1M tokens
- **Output:** $0.30 per 1M tokens

For a typical 3-asset portfolio analysis:
- Input: ~1,800 tokens × $0.075 / 1M = **$0.00014**
- Output: ~600 tokens × $0.30 / 1M = **$0.00018**
- **Total per run: ~$0.0003** (less than half a cent!)

## Troubleshooting

### "Invalid API key"
- Check that `GOOGLE_API_KEY` is set correctly (no extra spaces)
- Regenerate the key at [Google AI Studio](https://aistudio.google.com/app/apikey)

### "No module named 'langchain_google_genai'"
```bash
pip install langchain-google-genai
```

### Traces not appearing in LangSmith
- Verify `LANGCHAIN_API_KEY` is correct
- Confirm `LANGCHAIN_TRACING_V2=true`
- Check that the project name matches in LangSmith dashboard

### Gemini rate limits
- Free tier: 60 requests per minute
- For faster testing, add delays or reduce portfolio size
- Paid plan: Higher limits available

## Next Steps

✅ Run your first analysis:
```bash
python main.py --verbose --save
```

✅ Monitor in LangSmith dashboard

✅ Check `outputs/` for your trading report

✅ Customize your portfolio by editing `db/schema.sql`

---

Need help? Check [README.md](README.md) for more details on the full system.
