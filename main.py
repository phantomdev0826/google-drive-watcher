"""
Google Drive File Watcher - Main Entry Point

Watches a Google Drive file for changes and detects new email addresses.
When changes occur, triggers customizable actions.

Usage:
    python main.py                          # Interactive mode
    python main.py --file-id YOUR_FILE_ID   # Direct mode
    python main.py --url "DRIVE_URL"        # URL mode
    python main.py --interval 60            # Check every 60 seconds
"""

import argparse
import sys

from watcher import extract_file_id_from_url
from simple_watcher import run_simple_watcher
from row_tracker import reset_tracker
import actions
from gmail_sender import set_email_template, enable_template_file


def get_file_id_interactive() -> str:
    """Prompt user for file ID or URL."""
    print("\n" + "=" * 60)
    print("🔗 Enter your Google Drive file ID or URL")
    print("=" * 60)
    print("\nExamples:")
    print("  - File ID: 1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms")
    print("  - URL: https://docs.google.com/document/d/1BxiM.../edit")
    print("  - URL: https://drive.google.com/file/d/1BxiM.../view")
    print()
    
    user_input = input("📄 File ID or URL: ").strip()
    
    if not user_input:
        print("❌ No input provided")
        sys.exit(1)
    
    # Try to extract from URL
    if 'google.com' in user_input:
        file_id = extract_file_id_from_url(user_input)
        if file_id:
            print(f"✓ Extracted file ID: {file_id}")
            return file_id
        else:
            print("❌ Could not extract file ID from URL")
            sys.exit(1)
    
    return user_input


def run_watcher(file_id: str, interval: int = 30, once: bool = False):
    """
    Run the file watcher using simple row-based tracking.
    
    Args:
        file_id: Google Drive file ID to watch
        interval: Check interval in seconds
        once: If True, check once and exit
    """
    # Set the spreadsheet ID for cell coloring
    actions.CURRENT_SPREADSHEET_ID = file_id
    
    # Run the simple watcher
    run_simple_watcher(file_id, interval, once)


def main():
    parser = argparse.ArgumentParser(
        description='Watch a Google Drive file for changes and detect new emails',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                              # Interactive mode
  python main.py --file-id 1BxiMVs0XRA5n...   # Watch specific file
  python main.py --url "https://docs.google.com/document/d/..."
  python main.py --file-id 1BxiM... --interval 60  # Check every minute
  python main.py --file-id 1BxiM... --once    # Check once and exit
        """
    )
    
    parser.add_argument(
        '--file-id', '-f',
        help='Google Drive file ID to watch'
    )
    parser.add_argument(
        '--url', '-u',
        help='Google Drive file URL (file ID will be extracted)'
    )
    parser.add_argument(
        '--interval', '-i',
        type=int,
        default=30,
        help='Check interval in seconds (default: 30)'
    )
    parser.add_argument(
        '--once', '-1',
        action='store_true',
        help='Check once and exit'
    )
    parser.add_argument(
        '--reset',
        action='store_true',
        help='Reset watcher state (forget previous content)'
    )
    parser.add_argument(
        '--email-subject',
        default='Hello from Drive Watcher!',
        help='Subject line for outgoing emails (ignored if --use-template is set)'
    )
    parser.add_argument(
        '--email-body',
        default='This is an automated email from Google Drive Watcher.',
        help='Body text for outgoing emails (ignored if --use-template is set)'
    )
    parser.add_argument(
        '--use-template',
        action='store_true',
        default=True,
        help='Use Email_Template file for personalized emails (default: True)'
    )
    parser.add_argument(
        '--no-template',
        action='store_true',
        help='Disable template file, use --email-subject and --email-body instead'
    )
    
    args = parser.parse_args()
    
    # Determine file ID
    file_id = None
    
    if args.file_id:
        file_id = args.file_id
    elif args.url:
        file_id = extract_file_id_from_url(args.url)
        if not file_id:
            print("❌ Could not extract file ID from URL")
            sys.exit(1)
    else:
        file_id = get_file_id_interactive()
    
    # Reset state if requested
    if args.reset:
        reset_tracker(file_id)
        print("🔄 Tracker reset - will start from row 2")
    
    # Run the watcher
    run_watcher(file_id, args.interval, args.once)


if __name__ == '__main__':
    main()
