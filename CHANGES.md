# Migration from OAuth to Service Account Authentication

## What Changed

### Authentication Method
- **Before:** Interactive OAuth 2.0 flow requiring browser login
- **After:** Service account authentication with automatic initialization

### Key Benefits
1. **No User Interaction:** Server authenticates automatically on startup
2. **Better for Background Services:** No browser required
3. **Simpler Setup:** Just set environment variable pointing to key file
4. **More Secure:** Service accounts have limited, scoped permissions
5. **CI/CD Friendly:** Easy to use in automated environments

## Updated Components

### 1. Authentication Module
- **Removed:** `src/auth/oauth_manager.py`
- **Added:** `src/auth/service_account_manager.py`
  - Supports 3 authentication methods:
    1. `GOOGLE_APPLICATION_CREDENTIALS` (file path)
    2. `GOOGLE_SERVICE_ACCOUNT_JSON` (JSON string)
    3. Application Default Credentials (gcloud auth)

### 2. Server Implementation
- **File:** `src/server.py`
- **Changes:**
  - Removed manual `authenticate` tool
  - Added automatic initialization on startup
  - Simplified to single `get_status` tool for checking connection
  - Better error messages with setup instructions

### 3. Environment Configuration
- **File:** `.env.example`
- **Before:**
  ```env
  GCP_CLIENT_ID=...
  GCP_CLIENT_SECRET=...
  GCP_OAUTH_SCOPES=...
  ```
- **After:**
  ```env
  GCP_PROJECT_ID=your-project-id
  GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
  ```

### 4. Dependencies
- **Removed:**
  - `google-auth-oauthlib` (OAuth flow library)
  - `google-auth-httplib2` (OAuth transport)
  - `aiofiles` (not needed)
- **Kept:**
  - `google-auth` (service account support)
  - `google-cloud-logging` (Cloud Logging API)
  - `mcp` (MCP framework)

## Setup Comparison

### OAuth Method (Old)
```bash
1. Create OAuth credentials in Cloud Console
2. Copy client ID and secret to .env
3. Start server
4. Run "authenticate" tool
5. Browser opens, sign in
6. Grant permissions
7. Ready to use
```

### Service Account Method (New)
```bash
1. Create service account in Cloud Console
2. Download JSON key
3. Set GOOGLE_APPLICATION_CREDENTIALS in .env
4. Start server
5. Ready to use! (automatic)
```

## Migration Guide

If you were using the OAuth version:

1. **Create a service account:**
   ```bash
   gcloud iam service-accounts create log-explorer-mcp
   gcloud projects add-iam-policy-binding PROJECT_ID \
     --member="serviceAccount:log-explorer-mcp@PROJECT_ID.iam.gserviceaccount.com" \
     --role="roles/logging.viewer"
   gcloud iam service-accounts keys create ~/key.json \
     --iam-account=log-explorer-mcp@PROJECT_ID.iam.gserviceaccount.com
   ```

2. **Update your `.env` file:**
   ```env
   GCP_PROJECT_ID=your-project-id
   GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json
   ```

3. **Remove old OAuth config:**
   - Delete `GCP_CLIENT_ID`
   - Delete `GCP_CLIENT_SECRET`
   - Delete `GCP_OAUTH_SCOPES`
   - Delete `.credentials/` directory

4. **Update dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Restart the server** - it will authenticate automatically!

## Security Considerations

### Service Account Best Practices
1. **Use least privilege:** Grant only `roles/logging.viewer` unless write access is needed
2. **Protect the key file:** Never commit to version control
3. **Rotate keys regularly:** Every 90 days recommended
4. **Use Workload Identity:** For GKE, avoid key files entirely
5. **Monitor usage:** Enable audit logs for service account usage

### When to Use Each Method

**Service Account (Recommended for MCP):**
- Background services
- Automated tools
- CI/CD pipelines
- Server-to-server communication

**OAuth (Not used here, but FYI):**
- User-facing applications
- When accessing user-specific data
- Desktop/mobile applications
- When user consent is required

## Claude Code Configuration

### New Configuration Format
```json
{
  "mcpServers": {
    "gcp-log-explorer": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/absolute/path/to/gcp-log-explorer-mcp",
      "env": {
        "GCP_PROJECT_ID": "your-project-id",
        "GOOGLE_APPLICATION_CREDENTIALS": "/path/to/key.json"
      }
    }
  }
}
```

Note: You can set environment variables in the Claude config instead of using `.env` file.

## Troubleshooting

### "Could not load credentials"
- Verify `GOOGLE_APPLICATION_CREDENTIALS` points to correct file
- Check file exists and is readable
- Ensure it's a valid service account key JSON

### "Permission denied"
- Grant `roles/logging.viewer` to service account
- Wait 60 seconds for IAM propagation
- Check with: `gcloud projects get-iam-policy PROJECT_ID`

### Server doesn't start
- Check logs for initialization error
- Run `python -m src.server` directly to see errors
- Use `get_status` tool to check connection

## Summary

The migration to service account authentication makes the MCP server:
- ✅ Easier to set up
- ✅ More reliable (no token expiration issues)
- ✅ Better for automation
- ✅ More secure with scoped permissions
- ✅ Simpler to maintain

No functionality was lost - all the same log exploration tools are available!
