"""
Google Drive File Watcher Module
Monitors a file for content changes and detects new email addresses
"""

import re
import io
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional
from googleapiclient.http import MediaIoBaseDownload
from googleapiclient.errors import HttpError

from auth import get_drive_service, get_sheets_service

# File to store the last known state
STATE_DIR = Path(__file__).parent / '.state'
STATE_DIR.mkdir(exist_ok=True)

# Email regex pattern
EMAIL_PATTERN = re.compile(
    r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
)


class DriveFileWatcher:
    """
    Watches a Google Drive file for changes and triggers callbacks
    when new content (like email addresses) is detected.
    """
    
    def __init__(self, file_id: str):
        """
        Initialize the watcher for a specific file.
        
        Args:
            file_id: The Google Drive file ID to watch
                     (from the URL: https://drive.google.com/file/d/{FILE_ID}/...)
        """
        self.file_id = file_id
        self.service = get_drive_service()
        self.state_file = STATE_DIR / f'{file_id}.state'
        self.emails_file = STATE_DIR / f'{file_id}.emails'
        
        # Callbacks
        self._on_change_callbacks: list[Callable[[str, str], None]] = []
        self._on_new_email_callbacks: list[Callable[[list[str]], None]] = []
    
    def on_change(self, callback: Callable[[str, str], None]):
        """
        Register a callback for when file content changes.
        
        Callback receives: (old_content, new_content)
        """
        self._on_change_callbacks.append(callback)
        return self
    
    def on_new_emails(self, callback: Callable[[list[str]], None]):
        """
        Register a callback for when new email addresses are detected.
        
        Callback receives: list of new email addresses
        """
        self._on_new_email_callbacks.append(callback)
        return self
    
    def get_file_info(self) -> dict:
        """Get metadata about the watched file."""
        try:
            file_info = self.service.files().get(
                fileId=self.file_id,
                fields='id, name, mimeType, modifiedTime, size'
            ).execute()
            return file_info
        except HttpError as e:
            print(f"❌ Error getting file info: {e}")
            raise
    
    def get_file_content(self) -> str:
        """
        Download and return the content of the watched file.
        
        Supports:
        - Google Docs (exported as plain text)
        - Google Sheets (exported as CSV)
        - Plain text files
        """
        try:
            file_info = self.get_file_info()
            mime_type = file_info.get('mimeType', '')
            
            # Handle Google Workspace files (need to export)
            if mime_type == 'application/vnd.google-apps.document':
                # Google Doc -> export as plain text
                request = self.service.files().export_media(
                    fileId=self.file_id,
                    mimeType='text/plain'
                )
            elif mime_type == 'application/vnd.google-apps.spreadsheet':
                # Google Sheet -> export as CSV
                request = self.service.files().export_media(
                    fileId=self.file_id,
                    mimeType='text/csv'
                )
            else:
                # Regular file -> download directly
                request = self.service.files().get_media(fileId=self.file_id)
            
            # Download content
            buffer = io.BytesIO()
            downloader = MediaIoBaseDownload(buffer, request)
            
            done = False
            while not done:
                _, done = downloader.next_chunk()
            
            content = buffer.getvalue().decode('utf-8')
            return content
            
        except HttpError as e:
            print(f"❌ Error downloading file: {e}")
            raise
    
    def _get_content_hash(self, content: str) -> str:
        """Generate a hash of the content for change detection."""
        return hashlib.md5(content.encode()).hexdigest()
    
    def _load_previous_state(self) -> tuple[str, str]:
        """Load the previous content hash and content."""
        prev_hash = ''
        prev_content = ''
        
        if self.state_file.exists():
            prev_hash = self.state_file.read_text().strip()
        
        content_file = STATE_DIR / f'{self.file_id}.content'
        if content_file.exists():
            prev_content = content_file.read_text()
        
        return prev_hash, prev_content
    
    def _save_state(self, content_hash: str, content: str):
        """Save the current state."""
        self.state_file.write_text(content_hash)
        content_file = STATE_DIR / f'{self.file_id}.content'
        content_file.write_text(content)
    
    def _load_known_emails(self) -> set[str]:
        """Load the set of previously known email addresses."""
        if self.emails_file.exists():
            return set(self.emails_file.read_text().strip().split('\n'))
        return set()
    
    def _save_known_emails(self, emails: set[str]):
        """Save the set of known email addresses."""
        self.emails_file.write_text('\n'.join(sorted(emails)))
    
    def _extract_emails(self, content: str) -> set[str]:
        """Extract all email addresses from content."""
        return set(EMAIL_PATTERN.findall(content))
    
    def _extract_emails_with_locations(self, content: str) -> dict[str, tuple[int, int]]:
        """
        Extract email addresses with their cell locations (for CSV/Sheets).
        
        Returns:
            dict mapping email -> (row, col) where both are 1-based
        """
        emails_locations = {}
        lines = content.split('\n')
        
        for row_idx, line in enumerate(lines):
            # Split by comma for CSV format
            cells = line.split(',')
            for col_idx, cell in enumerate(cells):
                cell = cell.strip().strip('"')  # Remove whitespace and quotes
                matches = EMAIL_PATTERN.findall(cell)
                for email in matches:
                    # Store 1-based row and column
                    emails_locations[email.lower()] = (row_idx + 1, col_idx + 1)
        
        return emails_locations
    
    def get_sheet_data(self) -> list[list[str]]:
        """
        Fetch all data from the Google Sheet.
        
        Returns:
            List of rows, where each row is a list of cell values
        """
        try:
            sheets_service = get_sheets_service()
            
            # Get spreadsheet metadata to find sheet name
            spreadsheet = sheets_service.spreadsheets().get(
                spreadsheetId=self.file_id
            ).execute()
            
            # Get first sheet name
            first_sheet = spreadsheet.get('sheets', [])[0]['properties']['title']
            
            # Fetch all data
            result = sheets_service.spreadsheets().values().get(
                spreadsheetId=self.file_id,
                range=first_sheet
            ).execute()
            
            return result.get('values', [])
            
        except Exception as e:
            print(f"❌ Error fetching sheet data: {e}")
            return []
    
    def get_row_by_email(self, email: str) -> tuple[int, list[str]]:
        """
        Find the row containing an email address.
        
        Args:
            email: Email address to find
            
        Returns:
            Tuple of (row_number, row_data) or (0, []) if not found
        """
        sheet_data = self.get_sheet_data()
        email_lower = email.lower()
        
        for row_idx, row in enumerate(sheet_data):
            for cell in row:
                if cell and email_lower in cell.lower():
                    return (row_idx + 1, row)
        
        return (0, [])
    
    def is_row_processed(self, row_data: list) -> bool:
        """
        Check if a row has already been processed (has status in column J).
        
        Column J (index 9) contains "Success" or "Failed" if processed.
        
        Args:
            row_data: List of cell values for a row
            
        Returns:
            True if row has been processed, False otherwise
        """
        # Column J (Result) = index 9 (0-based)
        result_col = 9
        
        if len(row_data) > result_col:
            status = row_data[result_col].strip().lower() if row_data[result_col] else ''
            return status in ['success', 'failed']
        
        return False
    
    def is_row_ready(self, row_data: list) -> bool:
        """
        Check if a row is ready for processing (Ready column = "1").
        
        Column I (index 8) contains "1" if the user marked it ready.
        
        Args:
            row_data: List of cell values for a row
            
        Returns:
            True if row is marked ready, False otherwise
        """
        # Column I (Ready) = index 8 (0-based)
        ready_col = 8
        
        if len(row_data) > ready_col:
            ready_value = row_data[ready_col].strip() if row_data[ready_col] else ''
            return ready_value == '1'
        
        return False
    
    def check_for_changes(self) -> dict:
        """
        Check if the file has changed and trigger callbacks.
        
        Returns:
            dict with 'changed', 'new_emails', and 'file_info'
        """
        result = {
            'changed': False,
            'new_emails': [],
            'file_info': None,
            'checked_at': datetime.now().isoformat()
        }
        
        try:
            # Get current file info and content
            file_info = self.get_file_info()
            result['file_info'] = file_info
            
            print(f"📄 Checking: {file_info.get('name')}")
            
            current_content = self.get_file_content()
            current_hash = self._get_content_hash(current_content)
            
            # Load previous state
            prev_hash, prev_content = self._load_previous_state()
            
            # Check if content changed
            if current_hash != prev_hash:
                result['changed'] = True
                print(f"🔔 Change detected in file!")
                
                # Trigger change callbacks
                for callback in self._on_change_callbacks:
                    callback(prev_content, current_content)
            
            # Check for new emails with their locations
            emails_with_locations = self._extract_emails_with_locations(current_content)
            current_emails = set(emails_with_locations.keys())
            
            # Don't use local known_emails file - rely on sheet's Result column instead
            # This ensures we always check the sheet for actual status
            new_emails = current_emails
            
            if new_emails:
                # Fetch full sheet data for row information
                sheet_data = self.get_sheet_data()
                
                # Build list with location info AND full row data
                # SKIP already processed rows (those with status in column I)
                new_emails_with_loc = []
                skipped_count = 0
                
                not_ready_count = 0
                
                for email in new_emails:
                    row_num, row_data = self.get_row_by_email(email)
                    
                    # Skip if row already has status in column J
                    if self.is_row_processed(row_data):
                        skipped_count += 1
                        continue
                    
                    # Skip if row is not marked as Ready (column I != "1")
                    if not self.is_row_ready(row_data):
                        not_ready_count += 1
                        continue
                    
                    col = emails_with_locations[email][1] if email in emails_with_locations else 2
                    new_emails_with_loc.append({
                        'email': email,
                        'row': row_num,
                        'col': col,
                        'row_data': row_data
                    })
                
                if skipped_count > 0:
                    print(f"⏭️  Skipped {skipped_count} already processed row(s)")
                if not_ready_count > 0:
                    print(f"⏸️  Waiting for {not_ready_count} row(s) to be marked Ready")
                
                if new_emails_with_loc:
                    result['new_emails'] = [item['email'] for item in new_emails_with_loc]
                    result['new_emails_with_locations'] = new_emails_with_loc
                    print(f"📧 New unprocessed emails: {result['new_emails']}")
                    
                    # Trigger email callbacks with location info
                    for callback in self._on_new_email_callbacks:
                        callback(new_emails_with_loc)
                else:
                    print("✓ All emails already processed")
            
            # Save current state
            self._save_state(current_hash, current_content)
            
            if not result['changed'] and not result['new_emails']:
                print("✓ No changes detected")
            
            return result
            
        except Exception as e:
            print(f"❌ Error checking file: {e}")
            raise
    
    def reset_state(self):
        """Reset the watcher state (forget previous content and emails)."""
        if self.state_file.exists():
            self.state_file.unlink()
        if self.emails_file.exists():
            self.emails_file.unlink()
        content_file = STATE_DIR / f'{self.file_id}.content'
        if content_file.exists():
            content_file.unlink()
        print("🔄 Watcher state reset")


def extract_file_id_from_url(url: str) -> Optional[str]:
    """
    Extract the file ID from a Google Drive URL.
    
    Supports:
    - https://drive.google.com/file/d/{ID}/view
    - https://docs.google.com/document/d/{ID}/edit
    - https://docs.google.com/spreadsheets/d/{ID}/edit
    """
    patterns = [
        r'/file/d/([a-zA-Z0-9_-]+)',
        r'/document/d/([a-zA-Z0-9_-]+)',
        r'/spreadsheets/d/([a-zA-Z0-9_-]+)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None
