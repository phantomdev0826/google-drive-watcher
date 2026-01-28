"""
Simple Row-Based Watcher
Checks rows sequentially from last processed row
"""

import time
import schedule
from auth import get_sheets_service
from gmail_sender import send_email, enable_template_file
from sheets_formatter import set_status
from email_template import preview_email, COLUMNS
from row_tracker import get_last_processed_row, set_last_processed_row
from daily_limit import can_send_email, increment_email_count, get_emails_sent_today, get_remaining_emails, DAILY_LIMIT

# Delay between sending emails (seconds)
EMAIL_SEND_DELAY = 5


class SimpleWatcher:
    """Simple row-based watcher that processes rows sequentially."""
    
    def __init__(self, spreadsheet_id: str):
        self.spreadsheet_id = spreadsheet_id
        self.sheets_service = get_sheets_service()
        self._sheet_name = None
    
    def _get_sheet_name(self) -> str:
        """Get the first sheet name."""
        if self._sheet_name:
            return self._sheet_name
        
        spreadsheet = self.sheets_service.spreadsheets().get(
            spreadsheetId=self.spreadsheet_id
        ).execute()
        
        self._sheet_name = spreadsheet['sheets'][0]['properties']['title']
        return self._sheet_name
    
    def get_all_rows(self) -> list[list[str]]:
        """Fetch all rows from the sheet."""
        sheet_name = self._get_sheet_name()
        
        result = self.sheets_service.spreadsheets().values().get(
            spreadsheetId=self.spreadsheet_id,
            range=sheet_name
        ).execute()
        
        return result.get('values', [])
    
    def is_row_ready(self, row_data: list) -> bool:
        """Check if Ready column (I) = '1'."""
        ready_col = COLUMNS.get('Ready', 8)
        if len(row_data) > ready_col:
            return row_data[ready_col].strip() == '1' if row_data[ready_col] else False
        return False
    
    def is_row_processed(self, row_data: list) -> bool:
        """Check if Result column (J) has 'Success' or 'Failed'."""
        result_col = COLUMNS.get('Result', 9)
        if len(row_data) > result_col:
            status = row_data[result_col].strip().lower() if row_data[result_col] else ''
            return status in ['success', 'failed']
        return False
    
    def get_email(self, row_data: list) -> str:
        """Get email from row."""
        email_col = COLUMNS.get('Email Address', 2)
        if len(row_data) > email_col:
            return row_data[email_col].strip() if row_data[email_col] else ''
        return ''
    
    def check_and_process(self):
        """Check for new rows and process them."""
        print(f"\n📄 Checking for new rows...")
        
        # Check daily limit first
        sent_today = get_emails_sent_today()
        remaining = get_remaining_emails()
        print(f"   📊 Emails today: {sent_today}/{DAILY_LIMIT} (remaining: {remaining})")
        
        if not can_send_email():
            print(f"   🚫 Daily limit reached ({DAILY_LIMIT} emails). Waiting for tomorrow...")
            return
        
        try:
            all_rows = self.get_all_rows()
            total_rows = len(all_rows)
            
            if total_rows <= 1:
                print("   Sheet is empty (only header)")
                return
            
            last_processed = get_last_processed_row(self.spreadsheet_id)
            print(f"   Last processed row: {last_processed}")
            print(f"   Total rows in sheet: {total_rows}")
            
            # Check rows from last_processed + 1 to end
            processed_count = 0
            waiting_count = 0
            
            for row_num in range(last_processed + 1, total_rows + 1):
                # Check daily limit before each email
                if not can_send_email():
                    print(f"\n   🚫 Daily limit reached. Stopping for today.")
                    break
                
                row_idx = row_num - 1  # Convert to 0-based index
                
                if row_idx >= len(all_rows):
                    break
                
                row_data = all_rows[row_idx]
                email = self.get_email(row_data)
                
                if not email:
                    continue
                
                # Check if already processed
                if self.is_row_processed(row_data):
                    set_last_processed_row(self.spreadsheet_id, row_num)
                    continue
                
                # Check if ready
                if not self.is_row_ready(row_data):
                    waiting_count += 1
                    print(f"   ⏸️  Row {row_num}: Waiting for Ready=1")
                    break  # Stop at first non-ready row
                
                # Add delay between emails (except for first one)
                if processed_count > 0:
                    print(f"   ⏳ Waiting {EMAIL_SEND_DELAY} seconds before next email...")
                    time.sleep(EMAIL_SEND_DELAY)
                
                # Process this row!
                print(f"\n   ✅ Row {row_num}: Ready to process")
                print(f"   📧 Email: {email}")
                
                # Preview
                preview_email(row_data)
                
                # Send email
                print(f"   📤 Sending personalized email...")
                result = send_email(email, row_data)
                
                # Update status in sheet
                if result['success']:
                    set_status(self.spreadsheet_id, row_num, 'Success', 'green')
                    # Increment daily counter
                    new_count = increment_email_count()
                    print(f"   📊 Daily count: {new_count}/{DAILY_LIMIT}")
                else:
                    set_status(self.spreadsheet_id, row_num, 'Failed', 'red')
                
                # Update last processed row
                set_last_processed_row(self.spreadsheet_id, row_num)
                processed_count += 1
            
            if processed_count == 0 and waiting_count == 0:
                # Check if we're caught up
                if last_processed >= total_rows - 1:
                    print("   ✓ All rows processed. Waiting for new rows...")
                else:
                    print("   ✓ No new ready rows")
            elif processed_count > 0:
                print(f"\n   ✅ Processed {processed_count} row(s)")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")


def run_simple_watcher(spreadsheet_id: str, interval: int = 30, once: bool = False):
    """
    Run the simple watcher.
    
    Args:
        spreadsheet_id: Google Sheet ID
        interval: Check interval in seconds
        once: If True, check once and exit
    """
    # Enable template file for personalized emails
    enable_template_file()
    
    print("\n" + "=" * 60)
    print("🚀 Starting Simple Row Watcher")
    print("=" * 60)
    print(f"\n📧 Using Email_Template file for personalized emails")
    print(f"⏱️  Delay between emails: {EMAIL_SEND_DELAY} seconds")
    print(f"📊 Daily limit: {DAILY_LIMIT} emails/day")
    
    watcher = SimpleWatcher(spreadsheet_id)
    
    # Get sheet info
    try:
        rows = watcher.get_all_rows()
        if rows:
            print(f"\n📋 Sheet has {len(rows)} rows (including header)")
        last_row = get_last_processed_row(spreadsheet_id)
        print(f"📍 Starting from row {last_row + 1}")
        print(f"📊 Emails sent today: {get_emails_sent_today()}/{DAILY_LIMIT}")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return
    
    if once:
        watcher.check_and_process()
        print("\n✅ Done!")
        return
    
    print(f"\n⏰ Checking every {interval} seconds")
    print("   Press Ctrl+C to stop\n")
    
    # Initial check
    watcher.check_and_process()
    
    # Schedule recurring checks
    schedule.every(interval).seconds.do(watcher.check_and_process)
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n👋 Watcher stopped")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python simple_watcher.py <spreadsheet_id> [--once]")
        sys.exit(1)
    
    spreadsheet_id = sys.argv[1]
    once = '--once' in sys.argv
    
    run_simple_watcher(spreadsheet_id, once=once)
