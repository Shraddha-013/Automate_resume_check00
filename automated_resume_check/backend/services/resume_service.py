# resume_service.py
from typing import List, Optional
import sys
import os

# Add parent directory to path to import backend modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import Resume
from resume_parser import parse_resume
from database import db

class ResumeService:
    def __init__(self):
        self.db = db
    
    def process_resume_file(self, file_path: str, skills_db: List[str]) -> Resume:
        """Process uploaded resume file and save to database"""
        # Parse resume with enhanced extraction
        resume = parse_resume(file_path, skills_db)
        
        # Save to database
        resume_id = self.db.save_resume(resume)
        resume.id = resume_id
        
        return resume
    
    def get_resume(self, resume_id: int) -> Optional[Resume]:
        """Get resume by ID"""
        return self.db.get_resume(resume_id)
    
    def extract_skills_from_resume(self, resume: Resume) -> List[str]:
        """Extract skills from resume using enhanced parsing"""
        return resume.extracted_skills
    
    def get_resume_summary(self, resume: Resume) -> dict:
        """Get summary of resume data"""
        return {
            'filename': resume.filename,
            'skills_count': len(resume.extracted_skills),
            'work_experience_count': len(resume.work_experience),
            'education_count': len(resume.education),
            'has_contact_info': bool(resume.contact_info),
            'contact_info': resume.contact_info,
            'skills': resume.extracted_skills,
            'work_experience': resume.work_experience,
            'education': resume.education
        }

# Global service instance
resume_service = ResumeService()