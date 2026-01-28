"""
Row Tracker Module
Tracks the last processed row number to avoid re-processing
"""

from pathlib import Path

STATE_DIR = Path(__file__).parent / '.state'
STATE_DIR.mkdir(exist_ok=True)


def get_last_processed_row(spreadsheet_id: str) -> int:
    """
    Get the last processed row number.
    
    Returns:
        Last processed row number (1 = header, so start from 2)
    """
    tracker_file = STATE_DIR / f'{spreadsheet_id}.lastrow'
    
    if tracker_file.exists():
        try:
            return int(tracker_file.read_text().strip())
        except:
            return 1  # Default to header row
    
    return 1  # Default to header row (data starts from row 2)


def set_last_processed_row(spreadsheet_id: str, row: int):
    """
    Save the last processed row number.
    
    Args:
        spreadsheet_id: The spreadsheet ID
        row: The row number that was just processed
    """
    tracker_file = STATE_DIR / f'{spreadsheet_id}.lastrow'
    tracker_file.write_text(str(row))


def reset_tracker(spreadsheet_id: str):
    """Reset the tracker to start from beginning."""
    tracker_file = STATE_DIR / f'{spreadsheet_id}.lastrow'
    if tracker_file.exists():
        tracker_file.unlink()
