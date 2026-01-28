"""
Gmail Email Sender Module
Sends emails using the Gmail API
"""

import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional

from auth import get_gmail_service


class GmailSender:
    """Send emails using Gmail API."""
    
    def __init__(self):
        self.service = get_gmail_service()
        self._subject = "Hello!"
        self._body_text = "This is a test email."
        self._body_html = None
        self._use_template_file = False
    
    def set_template(self, subject: str, body_text: str, body_html: Optional[str] = None):
        """
        Set the email template.
        
        Args:
            subject: Email subject line
            body_text: Plain text body
            body_html: Optional HTML body
        """
        self._subject = subject
        self._body_text = body_text
        self._body_html = body_html
        self._use_template_file = False
    
    def use_template_file(self):
        """Use the Email_Template file for personalized emails."""
        self._use_template_file = True
    
    def send_email(self, to_email: str, row_data: list = None) -> dict:
        """
        Send an email to the specified address.
        
        Args:
            to_email: Recipient email address
            row_data: Optional list of row data for template personalization
            
        Returns:
            dict with 'success' (bool), 'message_id' or 'error'
        """
        try:
            # Get subject and body
            if self._use_template_file and row_data:
                from email_template import fill_template, text_to_html
                subject, body_text = fill_template(row_data)
                body_html = text_to_html(body_text)
            else:
                subject = self._subject
                body_text = self._body_text
                body_html = self._body_html
            
            # Create message with both plain text and HTML
            if self._use_template_file and row_data:
                # Send as HTML email with plain text fallback
                message = MIMEMultipart('alternative')
                message.attach(MIMEText(body_text, 'plain'))
                message.attach(MIMEText(body_html, 'html'))
            elif body_html:
                message = MIMEMultipart('alternative')
                message.attach(MIMEText(body_text, 'plain'))
                message.attach(MIMEText(body_html, 'html'))
            else:
                message = MIMEText(body_text, 'plain')
            
            message['to'] = to_email
            message['subject'] = subject
            
            # Encode the message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send via Gmail API
            result = self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            print(f"   ✅ Email sent to {to_email} (ID: {result['id']})")
            
            return {
                'success': True,
                'message_id': result['id'],
                'recipient': to_email
            }
            
        except Exception as e:
            error_msg = str(e)
            print(f"   ❌ Failed to send to {to_email}: {error_msg}")
            
            return {
                'success': False,
                'error': error_msg,
                'recipient': to_email
            }


# Default sender instance
_sender = None

def get_sender() -> GmailSender:
    """Get or create the Gmail sender instance."""
    global _sender
    if _sender is None:
        _sender = GmailSender()
    return _sender


def send_email(to_email: str, row_data: list = None) -> dict:
    """
    Send an email using the default sender.
    
    Args:
        to_email: Recipient email address
        row_data: Optional row data for template personalization
        
    Returns:
        dict with 'success', 'message_id' or 'error'
    """
    return get_sender().send_email(to_email, row_data)


def set_email_template(subject: str, body_text: str, body_html: Optional[str] = None):
    """
    Set the email template for the default sender.
    
    Args:
        subject: Email subject line
        body_text: Plain text body
        body_html: Optional HTML body
    """
    get_sender().set_template(subject, body_text, body_html)


def enable_template_file():
    """Enable using the Email_Template file for personalized emails."""
    get_sender().use_template_file()
