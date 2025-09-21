# export_service.py
import pandas as pd
import json
from datetime import datetime
from typing import List, Dict
import sqlite3
from database import db
from io import BytesIO
import base64

class ExportService:
    def __init__(self):
        self.db = db
    
    def export_applications_to_excel(self, applications: List[Dict]) -> str:
        """Export applications to Excel file"""
        if not applications:
            return None
        
        # Create DataFrame
        df = pd.DataFrame(applications)
        
        # Reorder columns for better readability
        column_order = [
            'id', 'candidate_name', 'email', 'phone', 'job_title', 'company', 
            'location', 'relevance_score', 'verdict', 'matched_count', 
            'total_required_skills', 'semantic_score', 'created_at'
        ]
        
        # Select only existing columns
        existing_columns = [col for col in column_order if col in df.columns]
        df = df[existing_columns]
        
        # Create Excel file in memory
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Applications', index=False)
            
            # Add summary sheet
            summary_data = self._create_summary_data(applications)
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        # Convert to base64 for web download
        output.seek(0)
        excel_data = base64.b64encode(output.getvalue()).decode()
        
        return excel_data
    
    def export_applications_to_csv(self, applications: List[Dict]) -> str:
        """Export applications to CSV"""
        if not applications:
            return ""
        
        df = pd.DataFrame(applications)
        return df.to_csv(index=False)
    
    def export_analytics_to_excel(self, analytics: Dict) -> str:
        """Export analytics to Excel with multiple sheets"""
        output = BytesIO()
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Overview sheet
            overview_data = {
                'Metric': ['Total Applications', 'High Suitability', 'Medium Suitability', 
                          'Low Suitability', 'Not Suitable', 'Average Score'],
                'Value': [
                    analytics['total_applications'],
                    analytics['overview']['high_suitability'],
                    analytics['overview']['medium_suitability'],
                    analytics['overview']['low_suitability'],
                    analytics['overview']['not_suitable'],
                    analytics['overview']['average_score']
                ]
            }
            pd.DataFrame(overview_data).to_excel(writer, sheet_name='Overview', index=False)
            
            # Trends sheet
            if analytics['trends']:
                trends_df = pd.DataFrame(analytics['trends'])
                trends_df.to_excel(writer, sheet_name='Daily Trends', index=False)
            
            # Skills analysis sheet
            if analytics['skills_analysis']:
                skills_data = []
                for skill, count in analytics['skills_analysis'].get('most_matched_skills', {}).items():
                    skills_data.append({'Skill': skill, 'Count': count, 'Type': 'Matched'})
                for skill, count in analytics['skills_analysis'].get('most_missing_skills', {}).items():
                    skills_data.append({'Skill': skill, 'Count': count, 'Type': 'Missing'})
                
                if skills_data:
                    pd.DataFrame(skills_data).to_excel(writer, sheet_name='Skills Analysis', index=False)
            
            # Company analysis sheet
            if analytics['company_analysis']:
                company_data = []
                for company, count in analytics['company_analysis'].get('top_companies', {}).items():
                    company_data.append({'Company': company, 'Application Count': count})
                
                if company_data:
                    pd.DataFrame(company_data).to_excel(writer, sheet_name='Company Analysis', index=False)
            
            # Top jobs sheet
            if analytics['top_jobs']:
                pd.DataFrame(analytics['top_jobs']).to_excel(writer, sheet_name='Top Jobs', index=False)
        
        output.seek(0)
        excel_data = base64.b64encode(output.getvalue()).decode()
        return excel_data
    
    def _create_summary_data(self, applications: List[Dict]) -> List[Dict]:
        """Create summary data for Excel export"""
        if not applications:
            return []
        
        # Calculate summary statistics
        total_apps = len(applications)
        scores = [app.get('relevance_score', 0) for app in applications]
        verdicts = [app.get('verdict', '') for app in applications]
        
        verdict_counts = {}
        for verdict in verdicts:
            verdict_counts[verdict] = verdict_counts.get(verdict, 0) + 1
        
        avg_score = sum(scores) / len(scores) if scores else 0
        
        summary = [
            {'Metric': 'Total Applications', 'Value': total_apps},
            {'Metric': 'Average Score', 'Value': round(avg_score, 2)},
            {'Metric': 'Highest Score', 'Value': max(scores) if scores else 0},
            {'Metric': 'Lowest Score', 'Value': min(scores) if scores else 0},
        ]
        
        # Add verdict counts
        for verdict, count in verdict_counts.items():
            summary.append({'Metric': f'{verdict} Count', 'Value': count})
        
        return summary
    
    def generate_pdf_report(self, analytics: Dict) -> str:
        """Generate PDF report (placeholder - would need reportlab)"""
        # This would require reportlab library
        # For now, return a JSON representation
        return json.dumps(analytics, indent=2, default=str)
    
    def export_skills_database(self) -> str:
        """Export skills database to CSV"""
        with sqlite3.connect(self.db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT name, category, synonyms FROM skills ORDER BY name')
            skills = cursor.fetchall()
        
        skills_data = []
        for skill in skills:
            skills_data.append({
                'Skill Name': skill[0],
                'Category': skill[1],
                'Synonyms': skill[2] if skill[2] else ''
            })
        
        df = pd.DataFrame(skills_data)
        return df.to_csv(index=False)
    
    def create_candidate_report(self, application_id: int) -> Dict:
        """Create detailed report for a specific candidate"""
        with sqlite3.connect(self.db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT ar.*, r.contact_info, r.work_experience, r.education, 
                       jd.title, jd.company, jd.location, jd.experience_required
                FROM analysis_results ar
                LEFT JOIN resumes r ON ar.resume_id = r.id
                LEFT JOIN job_descriptions jd ON ar.job_description_id = jd.id
                WHERE ar.id = ?
            ''', (application_id,))
            
            result = cursor.fetchone()
        
        if not result:
            return {}
        
        # Parse JSON fields
        contact_info = json.loads(result[11]) if result[11] else {}
        work_experience = json.loads(result[12]) if result[12] else []
        education = json.loads(result[13]) if result[13] else []
        matched_skills = json.loads(result[5]) if result[5] else []
        missing_skills = json.loads(result[6]) if result[6] else []
        
        report = {
            'candidate_info': {
                'name': contact_info.get('name', 'Unknown'),
                'email': contact_info.get('email', ''),
                'phone': contact_info.get('phone', ''),
                'linkedin': contact_info.get('linkedin', ''),
                'github': contact_info.get('github', '')
            },
            'job_info': {
                'title': result[14],
                'company': result[15],
                'location': result[16],
                'experience_required': result[17]
            },
            'analysis_results': {
                'relevance_score': result[3],
                'verdict': result[4],
                'semantic_score': result[7],
                'match_rate': result[8],
                'matched_skills': matched_skills,
                'missing_skills': missing_skills,
                'feedback': result[9]
            },
            'resume_details': {
                'work_experience': work_experience,
                'education': education
            },
            'generated_at': datetime.now().isoformat()
        }
        
        return report

# Global export service
export_service = ExportService()
