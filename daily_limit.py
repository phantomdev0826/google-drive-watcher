"""
Daily Email Limit Tracker
Tracks emails sent per day and enforces daily limit
"""

import json
from datetime import datetime
from pathlib import Path

STATE_DIR = Path(__file__).parent / '.state'
STATE_DIR.mkdir(exist_ok=True)

DAILY_LIMIT = 100
COUNTER_FILE = STATE_DIR / 'daily_email_count.json'


def get_today() -> str:
    """Get today's date as string."""
    return datetime.now().strftime('%Y-%m-%d')


def load_counter() -> dict:
    """Load the daily counter from file."""
    if COUNTER_FILE.exists():
        try:
            data = json.loads(COUNTER_FILE.read_text())
            return data
        except:
            pass
    return {'date': get_today(), 'count': 0}


def save_counter(data: dict):
    """Save the daily counter to file."""
    COUNTER_FILE.write_text(json.dumps(data, indent=2))


def get_emails_sent_today() -> int:
    """Get the number of emails sent today."""
    data = load_counter()
    
    # Reset if it's a new day
    if data.get('date') != get_today():
        data = {'date': get_today(), 'count': 0}
        save_counter(data)
    
    return data.get('count', 0)


def can_send_email() -> bool:
    """Check if we can send another email (under daily limit)."""
    return get_emails_sent_today() < DAILY_LIMIT


def increment_email_count() -> int:
    """
    Increment the email counter after sending an email.
    
    Returns:
        New count after incrementing
    """
    data = load_counter()
    
    # Reset if it's a new day
    if data.get('date') != get_today():
        data = {'date': get_today(), 'count': 0}
    
    data['count'] = data.get('count', 0) + 1
    save_counter(data)
    
    return data['count']


def get_remaining_emails() -> int:
    """Get how many emails can still be sent today."""
    return max(0, DAILY_LIMIT - get_emails_sent_today())


def reset_daily_counter():
    """Reset the daily counter (for testing)."""
    save_counter({'date': get_today(), 'count': 0})
    print(f"📊 Daily counter reset. Limit: {DAILY_LIMIT} emails/day")
