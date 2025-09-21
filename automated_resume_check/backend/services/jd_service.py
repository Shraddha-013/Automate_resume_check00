# jd_service.py
from typing import List, Optional
import sys
import os

# Add parent directory to path to import backend modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import JobDescription
from jd_parser import extract_skills_from_jd
from database import db

class JDService:
    def __init__(self):
        self.db = db
    
    def process_job_description(self, title: str, company: str, jd_text: str, skills_db: List[str]) -> JobDescription:
        """Process job description and extract structured data"""
        # Extract skills from job description
        required_skills = extract_skills_from_jd(jd_text, skills_db)
        
        # Create job description object
        jd = JobDescription(
            title=title,
            company=company,
            raw_text=jd_text,
            required_skills=required_skills,
            preferred_skills=[],  # Could be enhanced to extract preferred skills
            experience_required="",  # Could be enhanced to extract experience requirements
            location=""  # Could be enhanced to extract location
        )
        
        # Save to database
        jd_id = self.db.save_job_description(jd)
        jd.id = jd_id
        
        return jd
    
    def get_job_description(self, jd_id: int) -> Optional[JobDescription]:
        """Get job description by ID"""
        return self.db.get_job_description(jd_id)
    
    def extract_skills_from_jd(self, jd_text: str, skills_db: List[str]) -> List[str]:
        """Extract skills from job description text"""
        return extract_skills_from_jd(jd_text, skills_db)
    
    def get_jd_summary(self, jd: JobDescription) -> dict:
        """Get summary of job description data"""
        return {
            'title': jd.title,
            'company': jd.company,
            'required_skills_count': len(jd.required_skills),
            'preferred_skills_count': len(jd.preferred_skills),
            'required_skills': jd.required_skills,
            'preferred_skills': jd.preferred_skills,
            'experience_required': jd.experience_required,
            'location': jd.location
        }

# Global service instance
jd_service = JDService()