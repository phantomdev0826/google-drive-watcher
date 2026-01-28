"""
Google Sheets Formatter Module
Updates cell formatting (background colors) in Google Sheets
"""

from typing import Tuple
from auth import get_sheets_service


# Color definitions (RGB values 0-1)
# Using Google Sheets "Light" colors
COLORS = {
    'green': {'red': 0.714, 'green': 0.882, 'blue': 0.804},      # Light green 2
    'red': {'red': 0.957, 'green': 0.780, 'blue': 0.765},        # Light red 2
    'yellow': {'red': 1.0, 'green': 0.949, 'blue': 0.8},         # Light yellow 2
    'white': {'red': 1.0, 'green': 1.0, 'blue': 1.0},            # Reset - white
}


class SheetsFormatter:
    """Format cells in Google Sheets."""
    
    def __init__(self, spreadsheet_id: str):
        """
        Initialize the formatter for a specific spreadsheet.
        
        Args:
            spreadsheet_id: The Google Sheets spreadsheet ID
        """
        self.spreadsheet_id = spreadsheet_id
        self.service = get_sheets_service()
        self._sheet_id = None  # Cache for the first sheet ID
    
    def _get_sheet_id(self, sheet_name: str = None) -> int:
        """Get the sheet ID (gid) for formatting requests."""
        if self._sheet_id is not None:
            return self._sheet_id
        
        # Get spreadsheet metadata
        spreadsheet = self.service.spreadsheets().get(
            spreadsheetId=self.spreadsheet_id
        ).execute()
        
        sheets = spreadsheet.get('sheets', [])
        if sheets:
            # Use first sheet by default
            self._sheet_id = sheets[0]['properties']['sheetId']
        else:
            self._sheet_id = 0
        
        return self._sheet_id
    
    def set_cell_background(self, row: int, col: int, color: str) -> bool:
        """
        Set the background color of a cell.
        
        Args:
            row: Row number (1-based, like in Sheets UI)
            col: Column number (1-based, A=1, B=2, etc.)
            color: Color name ('green', 'red', 'yellow', 'white')
            
        Returns:
            True if successful, False otherwise
        """
        try:
            color_rgb = COLORS.get(color, COLORS['white'])
            sheet_id = self._get_sheet_id()
            
            # Convert to 0-based index for API
            row_index = row - 1
            col_index = col - 1
            
            request = {
                'requests': [{
                    'repeatCell': {
                        'range': {
                            'sheetId': sheet_id,
                            'startRowIndex': row_index,
                            'endRowIndex': row_index + 1,
                            'startColumnIndex': col_index,
                            'endColumnIndex': col_index + 1
                        },
                        'cell': {
                            'userEnteredFormat': {
                                'backgroundColor': color_rgb
                            }
                        },
                        'fields': 'userEnteredFormat.backgroundColor'
                    }
                }]
            }
            
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body=request
            ).execute()
            
            col_letter = chr(64 + col)  # Convert 1->A, 2->B, etc.
            print(f"   🎨 Set {col_letter}{row} background to {color}")
            return True
            
        except Exception as e:
            print(f"   ❌ Failed to set cell color: {e}")
            return False
    
    def set_row_background(self, row: int, color: str, num_columns: int = 10) -> bool:
        """
        Set the background color of an entire row.
        
        Args:
            row: Row number (1-based, like in Sheets UI)
            color: Color name ('green', 'red', 'yellow', 'white')
            num_columns: Number of columns to color (default: 10)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            color_rgb = COLORS.get(color, COLORS['white'])
            sheet_id = self._get_sheet_id()
            
            # Convert to 0-based index for API
            row_index = row - 1
            
            request = {
                'requests': [{
                    'repeatCell': {
                        'range': {
                            'sheetId': sheet_id,
                            'startRowIndex': row_index,
                            'endRowIndex': row_index + 1,
                            'startColumnIndex': 0,
                            'endColumnIndex': num_columns
                        },
                        'cell': {
                            'userEnteredFormat': {
                                'backgroundColor': color_rgb
                            }
                        },
                        'fields': 'userEnteredFormat.backgroundColor'
                    }
                }]
            }
            
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body=request
            ).execute()
            
            color_name = 'light green 2' if color == 'green' else 'light red 2' if color == 'red' else color
            print(f"   🎨 Set Row {row} background to {color_name}")
            return True
            
        except Exception as e:
            print(f"   ❌ Failed to set row color: {e}")
            return False
    
    def set_cell_background_by_address(self, cell_address: str, color: str) -> bool:
        """
        Set background color using cell address like 'A1', 'B2'.
        
        Args:
            cell_address: Cell address (e.g., 'A1', 'B5')
            color: Color name ('green', 'red', 'yellow', 'white')
            
        Returns:
            True if successful
        """
        row, col = self._parse_cell_address(cell_address)
        return self.set_cell_background(row, col, color)
    
    def _parse_cell_address(self, address: str) -> Tuple[int, int]:
        """
        Parse a cell address like 'A1' into (row, col).
        
        Returns:
            Tuple of (row_number, col_number) both 1-based
        """
        import re
        match = re.match(r'([A-Za-z]+)(\d+)', address)
        if not match:
            raise ValueError(f"Invalid cell address: {address}")
        
        col_str = match.group(1).upper()
        row = int(match.group(2))
        
        # Convert column letters to number (A=1, B=2, ..., Z=26, AA=27, etc.)
        col = 0
        for char in col_str:
            col = col * 26 + (ord(char) - ord('A') + 1)
        
        return row, col


# Cache for formatter instances
_formatters = {}

def get_formatter(spreadsheet_id: str) -> SheetsFormatter:
    """Get or create a formatter for the given spreadsheet."""
    if spreadsheet_id not in _formatters:
        _formatters[spreadsheet_id] = SheetsFormatter(spreadsheet_id)
    return _formatters[spreadsheet_id]


def set_cell_color(spreadsheet_id: str, row: int, col: int, color: str) -> bool:
    """
    Convenience function to set a cell's background color.
    
    Args:
        spreadsheet_id: The spreadsheet ID
        row: Row number (1-based)
        col: Column number (1-based)
        color: 'green', 'red', 'yellow', or 'white'
    """
    return get_formatter(spreadsheet_id).set_cell_background(row, col, color)


def set_row_color(spreadsheet_id: str, row: int, color: str, num_columns: int = 10) -> bool:
    """
    Convenience function to set an entire row's background color.
    
    Args:
        spreadsheet_id: The spreadsheet ID
        row: Row number (1-based)
        color: 'green', 'red', 'yellow', or 'white'
        num_columns: Number of columns to color (default: 10)
    """
    return get_formatter(spreadsheet_id).set_row_background(row, color, num_columns)


def set_status(spreadsheet_id: str, row: int, status: str, color: str) -> bool:
    """
    Set status text and color in the Result column (column J = 10).
    
    Args:
        spreadsheet_id: The spreadsheet ID
        row: Row number (1-based)
        status: Status text ("Success" or "Failed")
        color: 'green' or 'red'
    """
    formatter = get_formatter(spreadsheet_id)
    
    # Column J = 10 (1-based)
    status_col = 10
    
    try:
        # Write status text to column J
        sheets_service = formatter.service
        range_name = f"J{row}"
        
        sheets_service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=range_name,
            valueInputOption='RAW',
            body={'values': [[status]]}
        ).execute()
        
        # Set background color for column J
        formatter.set_cell_background(row, status_col, color)
        
        color_name = 'light green 2' if color == 'green' else 'light red 2'
        print(f"   🎨 Set J{row} = \"{status}\" ({color_name})")
        return True
        
    except Exception as e:
        print(f"   ❌ Failed to set status: {e}")
        return False
