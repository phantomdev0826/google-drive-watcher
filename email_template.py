"""
Email Template Processor
Reads template and fills in placeholders from sheet data
"""

import re
from pathlib import Path
from typing import Optional

# Template file path
TEMPLATE_FILE = Path(__file__).parent / 'Email_Template'

# Column mapping (0-indexed)
COLUMNS = {
    'Number': 0,
    'Name': 1,
    'Email Address': 2,
    'LinkedIn Profile': 3,
    'Github Repo': 4,
    'Experience': 5,
    'University': 6,
    'Major': 7,
    'Ready': 8,   # Column I - user inputs "1" when ready
    'Result': 9,  # Column J - stores "Success" or "Failed"
}


def load_template() -> tuple[str, str]:
    """
    Load email template from file.
    
    Returns:
        Tuple of (subject, body)
    """
    if not TEMPLATE_FILE.exists():
        return "Hello!", "This is an automated email."
    
    content = TEMPLATE_FILE.read_text(encoding='utf-8')
    lines = content.strip().split('\n')
    
    # First line is subject (after "Subject: ")
    subject = lines[0]
    if subject.lower().startswith('subject:'):
        subject = subject[8:].strip()
    
    # Rest is body (skip the empty line after subject)
    body = '\n'.join(lines[2:]) if len(lines) > 2 else ''
    
    return subject, body


def text_to_html(text: str) -> str:
    """
    Convert plain text email to styled HTML.
    
    Args:
        text: Plain text email body
        
    Returns:
        HTML formatted email
    """
    import re
    
    # Split into paragraphs
    paragraphs = text.split('\n\n')
    html_parts = []
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        
        # Check if this is a bullet point line
        lines = para.split('\n')
        is_bullet_para = all(line.strip().startswith('•') or line.strip().startswith('-') or line.strip().startswith('*') for line in lines if line.strip())
        
        if is_bullet_para:
            # Convert bullet points to HTML list
            items = []
            for line in lines:
                line = line.strip()
                if line.startswith('•') or line.startswith('-') or line.startswith('*'):
                    item = line[1:].strip()
                    items.append(f'<li style="margin-bottom: 8px; color: #333333;">{item}</li>')
            
            html_parts.append(f'<ul style="margin: 16px 0; padding-left: 20px;">{chr(10).join(items)}</ul>')
        else:
            # Regular paragraph - use <br> for single line breaks
            para_html = '<br>'.join(line.strip() for line in lines)
            html_parts.append(f'<p style="margin: 0 0 16px 0; line-height: 1.6; color: #333333;">{para_html}</p>')
    
    # Wrap in styled container
    html_body = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; font-size: 15px; line-height: 1.6; color: #333333;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
        {''.join(html_parts)}
    </div>
</body>
</html>'''
    
    return html_body


def extract_companies(experience: str) -> list[str]:
    """
    Extract company names from Experience field.
    
    Example input: "Tredence Inc. · Full-time,\nAdaptive ML,\nSoftServe · Full-time"
    Returns: ["Tredence Inc.", "Adaptive ML", "SoftServe"]
    """
    if not experience:
        return []
    
    companies = []
    # Split by comma or newline
    parts = re.split(r'[,\n]+', experience)
    
    for part in parts:
        part = part.strip()
        if not part:
            continue
        
        # Remove "· Full-time", "· Part-time", etc.
        part = re.sub(r'\s*[·•]\s*(Full-time|Part-time|Contract|Internship|Freelance).*', '', part, flags=re.IGNORECASE)
        part = part.strip()
        
        if part and len(part) > 1:
            companies.append(part)
    
    return companies


def extract_name_from_linkedin(linkedin_url: str) -> Optional[str]:
    """
    Try to extract a name from LinkedIn URL.
    
    Example: https://www.linkedin.com/in/vasyl-bolotennyi-5567b9389/
    Returns: "Vasyl Bolotennyi" (or None if can't extract)
    """
    if not linkedin_url:
        return None
    
    # Extract the name part from URL
    match = re.search(r'linkedin\.com/in/([^/]+)', linkedin_url)
    if not match:
        return None
    
    name_part = match.group(1)
    # Remove trailing numbers (like -5567b9389)
    name_part = re.sub(r'-[a-f0-9]{6,}$', '', name_part)
    # Split by dash and capitalize
    name_parts = name_part.split('-')
    # Filter out empty parts and capitalize
    name_parts = [p.capitalize() for p in name_parts if p and not p.isdigit()]
    
    if name_parts:
        return ' '.join(name_parts)
    
    return None


def get_cell_value(row_data: list, column_name: str) -> str:
    """Get a cell value from row data by column name."""
    col_idx = COLUMNS.get(column_name, -1)
    if col_idx < 0 or col_idx >= len(row_data):
        return ''
    return row_data[col_idx] or ''


def fill_template(row_data: list) -> tuple[str, str]:
    """
    Fill the email template with data from a sheet row.
    
    Args:
        row_data: List of cell values for a row
        
    Returns:
        Tuple of (subject, body) with placeholders filled
    """
    subject, body = load_template()
    
    # Get values from row
    name = get_cell_value(row_data, 'Name')
    email = get_cell_value(row_data, 'Email Address')
    linkedin = get_cell_value(row_data, 'LinkedIn Profile')
    github = get_cell_value(row_data, 'Github Repo')
    experience = get_cell_value(row_data, 'Experience')
    university = get_cell_value(row_data, 'University')
    major = get_cell_value(row_data, 'Major')
    
    # Extract companies from experience
    companies = extract_companies(experience)
    company1 = companies[0] if len(companies) > 0 else ''
    company2 = companies[1] if len(companies) > 1 else ''
    
    # Use Name column directly, fallback to LinkedIn extraction, then "there"
    if not name:
        name = extract_name_from_linkedin(linkedin)
    if not name:
        name = 'there'  # Fallback to "Hi there"
    
    # Build the background paragraph only if we have data
    background_paragraph = ''
    if company1 and university:
        # Have both companies and university
        if company2:
            background_paragraph = f"Your background stood out to me. Your experience at {company1} and {company2}, along with your education at {university}, is impressive, and your familiarity with the US market would be a major advantage in building client trust and repeat engagements."
        else:
            background_paragraph = f"Your background stood out to me. Your experience at {company1}, along with your education at {university}, is impressive, and your familiarity with the US market would be a major advantage in building client trust and repeat engagements."
    elif company1:
        # Only have companies, no university
        if company2:
            background_paragraph = f"Your background stood out to me. Your experience at {company1} and {company2} is impressive, and your familiarity with the US market would be a major advantage in building client trust and repeat engagements."
        else:
            background_paragraph = f"Your background stood out to me. Your experience at {company1} is impressive, and your familiarity with the US market would be a major advantage in building client trust and repeat engagements."
    elif university:
        # Only have university, no companies
        background_paragraph = f"Your background stood out to me. Your education at {university} is impressive, and your familiarity with the US market would be a major advantage in building client trust and repeat engagements."
    # If neither, background_paragraph stays empty (paragraph is skipped)
    
    # Replace placeholders in both subject and body
    replacements = {
        '[Name]': name,
        '[Company 1]': company1,
        '[Company 2]': company2,
        '[University Name]': university or '',
        '[University]': university or '',
        '[Major]': major or '',
        '[LinkedIn Profile]': linkedin or '',
        '[Github Repo]': github or '',
        '[Email Address]': email or '',
        '[Experience]': experience or '',
        '[BACKGROUND_PARAGRAPH]': background_paragraph,
    }
    
    for placeholder, value in replacements.items():
        subject = subject.replace(placeholder, value)
        body = body.replace(placeholder, value)
    
    # Clean up any double newlines from removed paragraphs
    while '\n\n\n' in body:
        body = body.replace('\n\n\n', '\n\n')
    
    return subject, body


def preview_email(row_data: list) -> None:
    """Print a preview of the filled email template."""
    subject, body = fill_template(row_data)
    
    print("\n" + "=" * 60)
    print("📧 EMAIL PREVIEW")
    print("=" * 60)
    print(f"To: {get_cell_value(row_data, 'Email Address')}")
    print(f"Subject: {subject}")
    print("-" * 60)
    print(body)
    print("=" * 60)
