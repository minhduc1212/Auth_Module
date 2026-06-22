import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USERNAME)

def send_reset_password_email(to_email: str, token: str, origin: str = "http://localhost:5173") -> bool:
    # Use origin from headers to build correct absolute links
    reset_url = f"{origin}/reset-password?token={token}"
    
    if not SMTP_HOST or not SMTP_USERNAME or not SMTP_PASSWORD:
        print("\n" + "="*80)
        print(" PASSWORD RESET EMAIL SIMULATOR (SMTP NOT CONFIGURED) ".center(80, "="))
        print(f"To: {to_email}")
        print(f"Token: {token}")
        print(f"Reset Link: {reset_url}")
        print("="*80 + "\n")
        return False
        
    try:
        # Create message container
        msg = MIMEMultipart('alternative')
        msg['Subject'] = "Reset Your Password"
        msg['From'] = SMTP_FROM
        msg['To'] = to_email
        
        # Create body text & html versions
        text_content = f"Hello,\n\nPlease reset your password using the following link:\n{reset_url}\n\nThis link will expire in 15 minutes.\n"
        html_content = f"""
        <html>
          <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #1f2937; background-color: #f9fafb; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; padding: 32px; background-color: #ffffff; border: 1px solid #e5e7eb; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
              <h2 style="color: #0891b2; border-bottom: 1px solid #e5e7eb; padding-bottom: 12px; margin-top: 0;">Reset Your Password</h2>
              <p>Hello,</p>
              <p>We received a request to reset the password for your account. Click the button below to choose a new password:</p>
              <div style="text-align: center; margin: 32px 0;">
                <a href="{reset_url}" style="background-color: #09090b; color: #ffffff; padding: 12px 24px; border-radius: 8px; text-decoration: none; font-weight: 600; display: inline-block;">Reset Password</a>
              </div>
              <p>If you did not request this change, you can safely ignore this email.</p>
              <p style="font-size: 12px; color: #6b7280; border-top: 1px solid #e5e7eb; padding-top: 16px; margin-top: 24px;">
                This link is valid for 15 minutes.
              </p>
            </div>
          </body>
        </html>
        """
        
        part1 = MIMEText(text_content, 'plain')
        part2 = MIMEText(html_content, 'html')
        msg.attach(part1)
        msg.attach(part2)
        
        # Connect, authenticate and dispatch
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.sendmail(SMTP_FROM, to_email, msg.as_string())
        server.quit()
        
        print(f"Password reset email sent successfully to {to_email}")
        return True
    except Exception as e:
        print(f"Error sending email via SMTP: {e}")
        # Print fallback console logs on failure so developers do not lose data
        print("\n" + "="*80)
        print(" PASSWORD RESET EMAIL SIMULATOR (SMTP ERROR FALLBACK) ".center(80, "="))
        print(f"To: {to_email}")
        print(f"Token: {token}")
        print(f"Reset Link: {reset_url}")
        print("="*80 + "\n")
        return False
