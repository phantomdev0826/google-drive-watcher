# Google Drive File Watcher 📁👁️

Watch Google Drive files for changes and automatically detect new email addresses. Trigger custom actions when changes occur.

## Features

- ✅ OAuth 2.0 authentication for personal Google accounts
- ✅ Watch Google Docs, Sheets, or plain text files
- ✅ Detect content changes
- ✅ Extract and track new email addresses
- ✅ Customizable action callbacks
- ✅ Periodic polling with configurable intervals
- ✅ State persistence (remembers previous content)

## Setup

### 1. Install Dependencies

```bash
cd google-drive-watcher
pip install -r requirements.txt
```

### 2. Create Google Cloud Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com)

2. Create a new project (or select existing)

3. Enable the **Google Drive API**:
   - Go to **APIs & Services** → **Library**
   - Search for "Google Drive API"
   - Click **Enable**

4. Configure OAuth Consent Screen:
   - Go to **APIs & Services** → **OAuth consent screen**
   - Choose **External** (for personal accounts)
   - Fill in app name and your email
   - Add scope: `https://www.googleapis.com/auth/drive.readonly`
   - Add your email as a test user

5. Create OAuth Credentials:
   - Go to **APIs & Services** → **Credentials**
   - Click **+ Create Credentials** → **OAuth Client ID**
   - Choose **Desktop app**
   - Download the JSON file
   - **Rename it to `client_secrets.json`** and place in this folder

### 3. Get Your File ID

From a Google Drive URL like:
```
https://docs.google.com/document/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms/edit
```
The file ID is: `1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms`

## Usage

### Interactive Mode
```bash
python main.py
```

### Watch a Specific File
```bash
python main.py --file-id YOUR_FILE_ID
```

### Using a URL
```bash
python main.py --url "https://docs.google.com/document/d/1BxiM.../edit"
```

### Custom Check Interval (seconds)
```bash
python main.py --file-id YOUR_FILE_ID --interval 60
```

### Check Once and Exit
```bash
python main.py --file-id YOUR_FILE_ID --once
```

### Reset State (Forget Previous Content)
```bash
python main.py --file-id YOUR_FILE_ID --reset
```

## First Run

On first run, a browser will open asking you to authorize the app:

1. Sign in with your Google account
2. Click "Continue" (you may see a warning for unverified apps)
3. Grant the requested permissions
4. The token will be saved locally for future runs

## Customizing Actions

Edit `actions.py` to customize what happens when:

### When Content Changes

```python
def on_content_changed(old_content: str, new_content: str):
    # Your custom action here
    print(f"File changed! New content length: {len(new_content)}")
    
    # Examples:
    # - Send webhook notification
    # - Update a database
    # - Trigger an email alert
```

### When New Emails Are Found

```python
def on_new_emails_found(emails: list[str]):
    # Your custom action here
    for email in emails:
        print(f"New email: {email}")
    
    # Examples:
    # - Add to mailing list
    # - Send welcome email
    # - Store in database
```

## Project Structure

```
google-drive-watcher/
├── main.py              # Entry point
├── auth.py              # OAuth authentication
├── watcher.py           # File watching logic
├── actions.py           # Action handlers (customize this!)
├── requirements.txt     # Dependencies
├── client_secrets.json  # Your OAuth credentials (create this)
├── token.json           # Saved auth token (auto-generated)
├── .state/              # Watcher state files (auto-generated)
└── logs/                # Event logs (auto-generated)
```

## How It Works

1. **Authentication**: Uses OAuth 2.0 to get read-only access to your Google Drive
2. **Polling**: Periodically downloads the file content
3. **Change Detection**: Compares content hash to detect changes
4. **Email Extraction**: Uses regex to find email addresses in content
5. **State Tracking**: Remembers known emails to only report new ones
6. **Action Triggers**: Calls your custom functions when events occur

## Supported File Types

| File Type | How It's Read |
|-----------|---------------|
| Google Docs | Exported as plain text |
| Google Sheets | Exported as CSV |
| Plain text files | Downloaded directly |

## Logs

Events are logged to `logs/events_YYYYMMDD.json`:

```json
[
  {
    "timestamp": "2026-01-18T10:30:00",
    "event_type": "new_emails",
    "data": {
      "emails": ["user@example.com", "another@test.com"]
    }
  }
]
```

Collected emails are saved to `logs/collected_emails.txt`.

## Troubleshooting

### "File not found" error
- Make sure the file ID is correct
- Check that the file is accessible with your Google account

### "Insufficient permissions" error
- The file must be shared with your Google account
- Or you must be the owner of the file

### Browser doesn't open for auth
- Run the script in a terminal with GUI access
- Or manually open the URL printed in the console

## Security Notes

- `client_secrets.json` contains your OAuth credentials - keep it private
- `token.json` contains your access token - keep it private
- Add both to `.gitignore` if using version control
