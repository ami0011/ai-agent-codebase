# LLM Provider Setup Guide

This guide explains how to configure and switch between different LLM providers.

## Supported Providers

1. **Groq** (Default) - Fast inference with Llama, Mixtral, and Gemma models
2. **Azure OpenAI** - GPT-4 and other Azure OpenAI models

## Groq Setup (Recommended)

Groq provides fast inference with open-source models. It's the default provider.

### 1. Get API Key

1. Go to https://console.groq.com/
2. Sign up or log in
3. Navigate to API Keys section
4. Create a new API key
5. Copy the API key

### 2. Configure Environment

Edit `agent-service/.env`:

```env
LLM_PROVIDER="groq"
GROQ_API_KEY="your-api-key-here"
GROQ_API_URL="https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL_NAME="llama-3.1-8b-instant"
```

### 3. Available Groq Models

- **llama-3.1-8b-instant** (Default) - Fastest, good for most tasks
- **llama-3.1-70b-versatile** - More capable, slower
- **mixtral-8x7b-32768** - Good for long context (32K tokens)
- **gemma2-9b-it** - Google's Gemma model

### 4. Verify Setup

```bash
cd agent-service
python3 -c "from src.config.llm import get_llm; llm = get_llm(); print('✅ Groq LLM configured successfully')"
```

## Azure OpenAI Setup

If you prefer to use Azure OpenAI instead:

### 1. Get Azure OpenAI Credentials

1. Go to Azure Portal
2. Navigate to your OpenAI resource
3. Get:
   - API Key
   - Endpoint URL
   - Deployment name

### 2. Configure Environment

Edit `agent-service/.env`:

```env
LLM_PROVIDER="azure_openai"
AZURE_OPENAI_API_KEY="your-api-key"
AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
AZURE_OPENAI_DEPLOYMENT_NAME="gpt-4"
AZURE_OPENAI_API_VERSION="2024-02-15-preview"
```

### 3. Verify Setup

```bash
cd agent-service
python3 -c "from src.config.llm import get_llm; llm = get_llm(); print('✅ Azure OpenAI LLM configured successfully')"
```

## Switching Providers

To switch between providers, simply change `LLM_PROVIDER` in `.env`:

```env
# Use Groq
LLM_PROVIDER="groq"

# OR use Azure OpenAI
LLM_PROVIDER="azure_openai"
```

Then restart the Agent Service.

## Troubleshooting

### Groq Issues

**Error: "GROQ_API_KEY must be set"**
- Check that `GROQ_API_KEY` is set in `.env`
- Verify the API key is correct
- Make sure `LLM_PROVIDER="groq"`

**Error: "Invalid API key"**
- Verify API key at https://console.groq.com/
- Check for extra spaces or quotes in `.env`
- Ensure API key hasn't expired

**Slow responses**
- Try a faster model: `GROQ_MODEL_NAME="llama-3.1-8b-instant"`
- Check Groq status page for service issues

### Azure OpenAI Issues

**Error: "AZURE_OPENAI_API_KEY must be set"**
- Check that Azure credentials are set in `.env`
- Verify `LLM_PROVIDER="azure_openai"`

**Error: "Invalid endpoint"**
- Ensure endpoint ends with `/`
- Verify endpoint URL is correct
- Check deployment name matches Azure portal

## Performance Comparison

| Provider | Model | Speed | Cost | Best For |
|----------|-------|-------|------|----------|
| Groq | llama-3.1-8b-instant | Very Fast | Free tier available | Development, testing |
| Groq | llama-3.1-70b-versatile | Fast | Free tier available | Production, complex tasks |
| Azure OpenAI | gpt-4 | Moderate | Paid | Production, highest quality |

## Recommendations

- **Development/Testing**: Use Groq with `llama-3.1-8b-instant` (fastest, free tier)
- **Production (Budget-conscious)**: Use Groq with `llama-3.1-70b-versatile`
- **Production (Quality-focused)**: Use Azure OpenAI with `gpt-4`

## Next Steps

After configuring your LLM provider:

1. Restart Agent Service
2. Test with: `curl http://localhost:8000/health`
3. Try a test query via CLI client
4. Check logs for LLM initialization messages

