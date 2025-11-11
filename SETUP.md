# Quick Setup Guide

## 5-Minute Setup

### 1. Create Service Account (2 minutes)

**Via gcloud CLI (fastest):**
```bash
# Set your project
export PROJECT_ID=your-project-id
gcloud config set project $PROJECT_ID

# Create service account
gcloud iam service-accounts create log-explorer-mcp \
  --display-name="Log Explorer MCP"

# Grant logging viewer role
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:log-explorer-mcp@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/logging.viewer"

# Create and download key
gcloud iam service-accounts keys create ~/gcp-log-explorer-key.json \
  --iam-account=log-explorer-mcp@$PROJECT_ID.iam.gserviceaccount.com

echo "✓ Key saved to ~/gcp-log-explorer-key.json"
```

**Or via Console:**
1. [Create service account](https://console.cloud.google.com/iam-admin/serviceaccounts)
2. Grant `roles/logging.viewer`
3. Create JSON key

### 2. Enable API (30 seconds)

```bash
gcloud services enable logging.googleapis.com
```

### 3. Install & Configure (2 minutes)

```bash
cd gcp-log-explorer-mcp
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
echo "GCP_PROJECT_ID=$PROJECT_ID" > .env
echo "GOOGLE_APPLICATION_CREDENTIALS=$HOME/gcp-log-explorer-key.json" >> .env
```

### 4. Test

```bash
python -m src.server
```

You should see:
```
INFO - Authenticated as service account: log-explorer-mcp@...
INFO - Successfully initialized GCP Log Explorer MCP
```

Press Ctrl+C to stop.

### 5. Add to Claude Code

Edit `~/.config/claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "gcp-log-explorer": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/absolute/path/to/gcp-log-explorer-mcp",
      "env": {
        "GCP_PROJECT_ID": "your-project-id",
        "GOOGLE_APPLICATION_CREDENTIALS": "/home/user/gcp-log-explorer-key.json"
      }
    }
  }
}
```

Replace paths with your actual paths!

### 6. Restart Claude Code

Done!

## Quick Test

In Claude Code, try:
```
Check the status of GCP log explorer
```

Then:
```
Show me errors from the last hour
```

## Alternative: Use gcloud Auth (No Service Account)

If you don't want to create a service account:

```bash
# Authenticate with your user account
gcloud auth application-default login

# No GOOGLE_APPLICATION_CREDENTIALS needed!
# Just set GCP_PROJECT_ID in .env
```

**Note:** This is easier for dev but not recommended for production.

## Common Issues

**"Could not load credentials"**
- Check file path is absolute
- Verify the JSON file exists
- Ensure it's a valid service account key

**"Permission denied"**
- Grant `roles/logging.viewer` to the service account
- Wait 60 seconds for IAM changes to propagate

**"Module not found"**
- Activate virtual environment: `source .venv/bin/activate`
- Check PYTHONPATH in Claude config

**"GCP_PROJECT_ID not set"**
- Set it in `.env` OR in Claude Code config's `env` section
