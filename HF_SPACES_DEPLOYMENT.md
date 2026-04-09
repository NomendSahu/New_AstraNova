# HuggingFace Spaces Deployment Guide

## Prerequisites

This project requires the following to run on HuggingFace Spaces:

- HuggingFace account with API tokens enabled
- A valid API endpoint (OpenAI-compatible)
- Python 3.10+

## Setup Instructions

### Step 1: Create a Space

1. Go to [huggingface.co/spaces](https://huggingface.co/spaces)
2. Click "Create new Space"
3. Fill in:
   - **Space name**: `fraud-investigator` (or your choice)
   - **License**: `openrail` (recommended)
   - **Space SDK**: `Streamlit`
   - **Visibility**: `Public` or `Private`

### Step 2: Set Secrets

1. Go to your Space's **Settings** tab
2. Click **Secrets** section
3. Add these secrets (required):

```
HF_TOKEN=hf_YOUR_TOKEN_HERE
API_BASE_URL=https://api.openai.com/v1
MODEL_NAME=gpt-4o-mini
```

#### Getting your HF_TOKEN:
- Go to [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
- Create a new token with **write** permission
- Copy the full token value

#### API_BASE_URL:
- For OpenAI: `https://api.openai.com/v1`
- For other providers: Use their API endpoint

#### MODEL_NAME:
- Default: `gpt-4o-mini`
- Options: Any model your endpoint supports

### Step 3: Deploy

1. The Space will automatically:
   - Clone the repository
   - Install dependencies from `requirements.txt`
   - Start the Streamlit app
   - Load secrets as environment variables

2. Once running, your app will be at `https://huggingface.co/spaces/YOUR_USERNAME/SPACE_NAME`

## Project Structure

```
Meta_Project/
├── app.py                 # Main Streamlit interface
├── env.py                 # Gymnasium environment
├── models.py              # Pydantic models
├── inference.py           # Inference entrypoint
├── requirements.txt       # Python dependencies
├── openenv.yaml          # OpenEnv specification
├── Dockerfile            # Docker container config
├── .streamlit/           # Streamlit configuration
│   ├── config.toml       # UI settings
│   └── secrets.toml      # Secrets template
├── tasks/                # Task definitions
├── graders/              # Grading logic
└── baseline/             # Fallback implementations
```

## Environment Variables

### Required

| Variable | Default | Description |
|----------|---------|-------------|
| `HF_TOKEN` | - | Your HuggingFace API token |
| `API_BASE_URL` | `https://api.openai.com/v1` | LLM API endpoint |
| `MODEL_NAME` | `gpt-4o-mini` | Model identifier |

### Auto-configured

These are set automatically by the app and don't need secrets:
- `PYTHONPATH`
- `STREAMLIT_SERVER_HEADLESS`

## Troubleshooting

### "HF_TOKEN is required"
- Check that you added `HF_TOKEN` to your Space's secrets
- Wait a moment for secrets to sync
- Refresh the Space page

### "API connection failed"
- Verify your `API_BASE_URL` is correct
- Check that your token has proper permissions
- Ensure the API endpoint is accessible

### "Model not found"
- Verify the model name matches your endpoint's available models
- Check `MODEL_NAME` in secrets

### "App crashes on startup"
- Check the Logs tab in your Space settings
- Verify all required secrets are set
- Ensure Python dependencies installed correctly

## Performance Notes

- First classification may take 10-30 seconds (model loading)
- Subsequent requests are faster (~2-5 seconds)
- Investigation runs typically complete in 30-60 seconds
- All costs are passed to your API provider

## Support

For issues or questions:
1. Check the [Streamlit docs](https://docs.streamlit.io/)
2. Check the [HF Spaces docs](https://huggingface.co/docs/hub/spaces)
3. Review logs in your Space's Settings tab
