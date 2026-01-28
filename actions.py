"""
Action Handlers for Google Drive File Watcher
Define what happens when changes or new emails are detected
"""

import json
from datetime import datetime
from pathlib import Path

from gmail_sender import send_email, set_email_template, enable_template_file
from sheets_formatter import set_cell_color, set_row_color, set_status
from email_template import preview_email

# Log file for actions
LOG_DIR = Path(__file__).parent / 'logs'
LOG_DIR.mkdir(exist_ok=True)

# Current spreadsheet ID (set by main.py)
CURRENT_SPREADSHEET_ID = None


def log_to_file(event_type: str, data: dict):
    """Log an event to a JSON log file."""
    log_file = LOG_DIR / f'events_{datetime.now().strftime("%Y%m%d")}.json'
    
    entry = {
        'timestamp': datetime.now().isoformat(),
        'event_type': event_type,
        'data': data
    }
    
    # Append to log file
    logs = []
    if log_file.exists():
        try:
            logs = json.loads(log_file.read_text())
        except json.JSONDecodeError:
            logs = []
    
    logs.append(entry)
    log_file.write_text(json.dumps(logs, indent=2))


def on_content_changed(old_content: str, new_content: str):
    """
    Called when file content changes.
    
    Customize this function to perform your desired action!
    
    Examples:
    - Send a notification
    - Update a database
    - Trigger a webhook
    - Send an email alert
    """
    print("\n" + "=" * 50)
    print("📝 CONTENT CHANGED!")
    print("=" * 50)
    
    # Calculate simple diff stats
    old_lines = old_content.split('\n') if old_content else []
    new_lines = new_content.split('\n')
    
    print(f"   Old: {len(old_lines)} lines, {len(old_content)} chars")
    print(f"   New: {len(new_lines)} lines, {len(new_content)} chars")
    
    # Log the event
    log_to_file('content_changed', {
        'old_length': len(old_content),
        'new_length': len(new_content),
        'old_lines': len(old_lines),
        'new_lines': len(new_lines)
    })
    
    # ========================================
    # 🎯 ADD YOUR CUSTOM ACTION HERE
    # ========================================
    # Example: Send to webhook
    # requests.post('https://your-webhook.com', json={'content': new_content})
    #
    # Example: Send email notification
    # send_email(subject="File Changed", body=new_content)
    #
    # Example: Update database
    # db.update('file_content', new_content)
    # ========================================


def on_new_emails_found(emails_data: list):
    """
    Called when new email addresses are detected in the file.
    
    Sends an email to each address and updates cell background color:
    - GREEN = email sent successfully
    - RED = email sending failed
    
    Args:
        emails_data: List of dicts with 'email', 'row', 'col' keys
    """
    print("\n" + "=" * 50)
    print("📧 NEW EMAIL ADDRESSES DETECTED!")
    print("=" * 50)
    
    # Handle both old format (list of strings) and new format (list of dicts)
    if emails_data and isinstance(emails_data[0], str):
        # Old format - just strings, no location info
        for email in emails_data:
            print(f"   → {email}")
        log_to_file('new_emails', {'emails': emails_data})
        return
    
    # New format with location info and row data
    emails_list = [item['email'] for item in emails_data]
    
    for item in emails_data:
        email = item['email']
        row = item['row']
        col = item['col']
        row_data = item.get('row_data', [])
        col_letter = chr(64 + col) if col <= 26 else 'Z'
        
        print(f"\n   → {email} (Row {row})")
        
        # Preview the personalized email
        if row_data:
            preview_email(row_data)
        
        # Send email with row data for personalization
        print(f"   📤 Sending personalized email...")
        result = send_email(email, row_data)
        
        # Update column I with status and color
        if CURRENT_SPREADSHEET_ID:
            if result['success']:
                set_status(CURRENT_SPREADSHEET_ID, row, 'Success', 'green')
            else:
                set_status(CURRENT_SPREADSHEET_ID, row, 'Failed', 'red')
        
        # Log the result
        log_to_file('email_sent' if result['success'] else 'email_failed', {
            'email': email,
            'row': row,
            'result': result
        })
    
    # Save to collected emails file
    emails_output = LOG_DIR / 'collected_emails.txt'
    existing = set()
    if emails_output.exists():
        existing = set(emails_output.read_text().strip().split('\n'))
    
    all_emails = existing | set(emails_list)
    emails_output.write_text('\n'.join(sorted(all_emails)))
    print(f"\n   💾 Saved to: {emails_output}")


def on_new_emails_webhook(webhook_url: str):
    """
    Factory function to create a webhook callback for new emails.
    
    Usage:
        watcher.on_new_emails(on_new_emails_webhook('https://your-api.com/webhook'))
    """
    def callback(emails: list[str]):
        import requests
        try:
            response = requests.post(
                webhook_url,
                json={
                    'event': 'new_emails',
                    'emails': emails,
                    'timestamp': datetime.now().isoformat()
                },
                timeout=10
            )
            print(f"   📤 Webhook sent: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Webhook failed: {e}")
    
    return callback
