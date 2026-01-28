"""
Google Drive OAuth 2.0 Authentication Module
For personal Google accounts
"""

import os
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Scopes required for the application
SCOPES = [
    'https://www.googleapis.com/auth/drive.readonly',      # Read Drive files
    'https://www.googleapis.com/auth/spreadsheets',        # Edit Google Sheets
    'https://www.googleapis.com/auth/gmail.send',          # Send emails via Gmail
]

# Paths for credential files
CREDENTIALS_DIR = Path(__file__).parent
CLIENT_SECRETS_FILE = CREDENTIALS_DIR / 'client_secrets.json'
TOKEN_FILE = CREDENTIALS_DIR / 'token.json'


def get_credentials() -> Credentials:
    """
    Get valid credentials for Google Drive API.
    
    First run will open a browser for OAuth consent.
    Subsequent runs will use the saved token.
    
    Returns:
        Credentials object for API calls
    """
    creds = None
    
    # Check if we have a saved token
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    
    # If no valid credentials, get new ones
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # Refresh expired token
            print("🔄 Refreshing expired token...")
            creds.refresh(Request())
        else:
            # Run OAuth flow
            if not CLIENT_SECRETS_FILE.exists():
                raise FileNotFoundError(
                    f"\n❌ Missing '{CLIENT_SECRETS_FILE.name}'!\n"
                    "Please download your OAuth credentials from Google Cloud Console:\n"
                    "1. Go to https://console.cloud.google.com\n"
                    "2. Select your project\n"
                    "3. Go to APIs & Services > Credentials\n"
                    "4. Download the OAuth 2.0 Client ID JSON\n"
                    "5. Save it as 'client_secrets.json' in this folder"
                )
            
            print("🌐 Opening browser for Google authorization...")
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CLIENT_SECRETS_FILE), SCOPES
            )
            creds = flow.run_local_server(port=0)
        
        # Save credentials for next run
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
            print(f"✅ Token saved to {TOKEN_FILE}")
    
    return creds


def get_drive_service():
    """
    Build and return a Google Drive API service object.
    
    Returns:
        Google Drive API service
    """
    creds = get_credentials()
    service = build('drive', 'v3', credentials=creds)
    return service


def get_sheets_service():
    """
    Build and return a Google Sheets API service object.
    
    Returns:
        Google Sheets API service
    """
    creds = get_credentials()
    service = build('sheets', 'v4', credentials=creds)
    return service


def get_gmail_service():
    """
    Build and return a Gmail API service object.
    
    Returns:
        Gmail API service
    """
    creds = get_credentials()
    service = build('gmail', 'v1', credentials=creds)
    return service


if __name__ == '__main__':
    # Test authentication
    print("Testing Google Drive authentication...")
    try:
        service = get_drive_service()
        # Test by getting user info
        about = service.about().get(fields="user").execute()
        user = about.get('user', {})
        print(f"✅ Authenticated as: {user.get('displayName')} ({user.get('emailAddress')})")
    except Exception as e:
        print(f"❌ Authentication failed: {e}")
