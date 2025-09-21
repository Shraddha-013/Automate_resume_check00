# notifications.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict
import json
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class NotificationService:
    def __init__(self):
        self.smtp_server = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('EMAIL_PORT', '587'))
        self.email = os.getenv('EMAIL_USERNAME', 'your-email@gmail.com')
        self.password = os.getenv('EMAIL_PASSWORD', 'your-app-password')

        # Validate configuration
        if self.email == 'your-email@gmail.com' or self.password == 'your-app-password':
            print("WARNING: Email credentials not configured. Please set up your email settings in the .env file.")
            print("See .env file for configuration instructions.")
    
    def send_email_notification(self, to_email: str, subject: str, body: str, is_html: bool = True):
        """Send email notification"""
        try:
            msg = MIMEMultipart('alternative')
            msg['From'] = self.email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            if is_html:
                msg.attach(MIMEText(body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email, self.password)
            text = msg.as_string()
            server.sendmail(self.email, to_email, text)
            server.quit()
            
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False
    
    def send_analysis_complete_notification(self, candidate_email: str, candidate_name: str, 
                                          job_title: str, score: int, verdict: str):
        """Send notification when analysis is complete"""
        subject = f"Resume Analysis Complete - {job_title}"
        
        # Create HTML email body
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; text-align: center;">
                <h1>Resume Analysis Complete</h1>
            </div>
            <div style="padding: 20px; background: #f8f9fa;">
                <h2>Hello {candidate_name}!</h2>
                <p>Your resume analysis for the <strong>{job_title}</strong> position has been completed.</p>
                
                <div style="background: white; padding: 20px; border-radius: 10px; margin: 20px 0; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                    <h3>Analysis Results</h3>
                    <div style="text-align: center; margin: 20px 0;">
                        <div style="font-size: 48px; font-weight: bold; color: {'#28a745' if score >= 70 else '#ffc107' if score >= 50 else '#dc3545'};">
                            {score}/100
                        </div>
                        <div style="font-size: 24px; color: #666; margin-top: 10px;">
                            {verdict}
                        </div>
                    </div>
                </div>
                
                <div style="text-align: center; margin: 30px 0;">
                    <a href="http://localhost:5000" style="background: #667eea; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">
                        View Detailed Results
                    </a>
                </div>
                
                <p style="color: #666; font-size: 14px;">
                    Thank you for using our automated resume checking system!
                </p>
            </div>
        </body>
        </html>
        """
        
        return self.send_email_notification(candidate_email, subject, html_body)
    
    def send_placement_team_notification(self, placement_email: str, job_title: str, 
                                       new_applications_count: int, high_suitability_count: int):
        """Send notification to placement team about new applications"""
        subject = f"New Applications Received - {job_title}"
        
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background: linear-gradient(135deg, #28a745 0%, #20c997 100%); color: white; padding: 20px; text-align: center;">
                <h1>New Applications Received</h1>
            </div>
            <div style="padding: 20px; background: #f8f9fa;">
                <h2>Placement Team Update</h2>
                <p>You have received <strong>{new_applications_count}</strong> new applications for the <strong>{job_title}</strong> position.</p>
                
                <div style="background: white; padding: 20px; border-radius: 10px; margin: 20px 0; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                    <h3>Quick Stats</h3>
                    <div style="display: flex; justify-content: space-around; text-align: center;">
                        <div>
                            <div style="font-size: 32px; font-weight: bold; color: #007bff;">{new_applications_count}</div>
                            <div style="color: #666;">Total Applications</div>
                        </div>
                        <div>
                            <div style="font-size: 32px; font-weight: bold; color: #28a745;">{high_suitability_count}</div>
                            <div style="color: #666;">High Suitability</div>
                        </div>
                    </div>
                </div>
                
                <div style="text-align: center; margin: 30px 0;">
                    <a href="http://localhost:5000/dashboard" style="background: #28a745; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">
                        Review Applications
                    </a>
                </div>
            </div>
        </body>
        </html>
        """
        
        return self.send_email_notification(placement_email, subject, html_body)
    
    def send_weekly_summary(self, placement_email: str, summary_data: Dict):
        """Send weekly summary to placement team"""
        subject = "Weekly Resume Analysis Summary"
        
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background: linear-gradient(135deg, #6f42c1 0%, #e83e8c 100%); color: white; padding: 20px; text-align: center;">
                <h1>Weekly Summary Report</h1>
            </div>
            <div style="padding: 20px; background: #f8f9fa;">
                <h2>Resume Analysis Statistics</h2>
                
                <div style="background: white; padding: 20px; border-radius: 10px; margin: 20px 0; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                    <h3>This Week's Activity</h3>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; text-align: center;">
                        <div>
                            <div style="font-size: 28px; font-weight: bold; color: #007bff;">{summary_data.get('total_applications', 0)}</div>
                            <div style="color: #666;">Total Applications</div>
                        </div>
                        <div>
                            <div style="font-size: 28px; font-weight: bold; color: #28a745;">{summary_data.get('high_suitability', 0)}</div>
                            <div style="color: #666;">High Suitability</div>
                        </div>
                        <div>
                            <div style="font-size: 28px; font-weight: bold; color: #ffc107;">{summary_data.get('medium_suitability', 0)}</div>
                            <div style="color: #666;">Medium Suitability</div>
                        </div>
                        <div>
                            <div style="font-size: 28px; font-weight: bold; color: #dc3545;">{summary_data.get('low_suitability', 0)}</div>
                            <div style="color: #666;">Low Suitability</div>
                        </div>
                    </div>
                </div>
                
                <div style="text-align: center; margin: 30px 0;">
                    <a href="http://localhost:5000/dashboard" style="background: #6f42c1; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">
                        View Full Dashboard
                    </a>
                </div>
            </div>
        </body>
        </html>
        """
        
        return self.send_email_notification(placement_email, subject, html_body)

# Global notification service
notification_service = NotificationService()
