"""Quick script to check sheet structure"""
from auth import get_sheets_service

spreadsheet_id = '1Le35D5XOZ8-eKIaX5oWfrPX1Y3flOPZYKP9FDxpuNU0'
service = get_sheets_service()

# Get spreadsheet metadata
spreadsheet = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()

print('=== SPREADSHEET INFO ===')
print(f'Title: {spreadsheet.get("properties", {}).get("title")}')
print()
print('Sheets:')
for sheet in spreadsheet.get('sheets', []):
    props = sheet.get('properties', {})
    print(f'  - {props.get("title")} (ID: {props.get("sheetId")})')

# Get the first sheet name
first_sheet = spreadsheet.get('sheets', [])[0]['properties']['title']
print()
print(f'Fetching data from: {first_sheet}')
print()

# Get all data
result = service.spreadsheets().values().get(
    spreadsheetId=spreadsheet_id,
    range=first_sheet
).execute()

values = result.get('values', [])
print('=== SHEET CONTENT ===')
print()

if values:
    # Print header row specially
    if len(values) > 0:
        print(f'HEADERS (Row 1): {values[0]}')
        print()
    
    # Print all data rows
    for i, row in enumerate(values):
        print(f'Row {i+1}: {row}')
    
    print()
    print(f'Total rows: {len(values)}')
    print(f'Max columns: {max(len(row) for row in values)}')
else:
    print('Sheet is empty!')
