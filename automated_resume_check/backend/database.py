# database.py
import sqlite3
import json
from datetime import datetime
from typing import List, Optional
import sys
import os

# Add parent directory to path to import models
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from models import Resume, JobDescription, AnalysisResult, Skill

class DatabaseManager:
    def __init__(self, db_path: str = "resume_checker.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Create resumes table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS resumes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    raw_text TEXT NOT NULL,
                    extracted_skills TEXT,  -- JSON array
                    work_experience TEXT,   -- JSON array
                    education TEXT,         -- JSON array
                    contact_info TEXT,      -- JSON object
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create job_descriptions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS job_descriptions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    company TEXT,
                    raw_text TEXT NOT NULL,
                    required_skills TEXT,   -- JSON array
                    preferred_skills TEXT,  -- JSON array
                    experience_required TEXT,
                    location TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Add location and experience_required columns if they don't exist
            try:
                cursor.execute('ALTER TABLE job_descriptions ADD COLUMN location TEXT')
            except:
                pass  # Column already exists
            
            try:
                cursor.execute('ALTER TABLE job_descriptions ADD COLUMN experience_required TEXT')
            except:
                pass  # Column already exists
            
            # Create analysis_results table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS analysis_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    resume_id INTEGER NOT NULL,
                    job_description_id INTEGER NOT NULL,
                    relevance_score REAL NOT NULL,
                    verdict TEXT NOT NULL,
                    matched_skills TEXT,    -- JSON array
                    missing_skills TEXT,    -- JSON array
                    semantic_score REAL NOT NULL,
                    match_rate REAL NOT NULL,
                    feedback TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (resume_id) REFERENCES resumes (id),
                    FOREIGN KEY (job_description_id) REFERENCES job_descriptions (id)
                )
            ''')
            
            # Create skills table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS skills (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    category TEXT,
                    synonyms TEXT,          -- JSON array
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
    
    def save_resume(self, resume: Resume) -> int:
        """Save resume to database and return ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO resumes (filename, raw_text, extracted_skills, work_experience, education, contact_info)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                resume.filename,
                resume.raw_text,
                json.dumps(resume.extracted_skills),
                json.dumps(resume.work_experience),
                json.dumps(resume.education),
                json.dumps(resume.contact_info)
            ))
            return cursor.lastrowid
    
    def get_resume(self, resume_id: int) -> Optional[Resume]:
        """Get resume by ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM resumes WHERE id = ?', (resume_id,))
            row = cursor.fetchone()
            
            if row:
                return Resume(
                    id=row[0],
                    filename=row[1],
                    raw_text=row[2],
                    extracted_skills=json.loads(row[3]) if row[3] else [],
                    work_experience=json.loads(row[4]) if row[4] else [],
                    education=json.loads(row[5]) if row[5] else [],
                    contact_info=json.loads(row[6]) if row[6] else {},
                    created_at=datetime.fromisoformat(row[7]) if row[7] else None
                )
            return None
    
    def save_job_description(self, jd: JobDescription) -> int:
        """Save job description to database and return ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO job_descriptions (title, company, raw_text, required_skills, preferred_skills, experience_required, location)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                jd.title,
                jd.company,
                jd.raw_text,
                json.dumps(jd.required_skills),
                json.dumps(jd.preferred_skills),
                jd.experience_required,
                jd.location
            ))
            return cursor.lastrowid
    
    def get_job_description(self, jd_id: int) -> Optional[JobDescription]:
        """Get job description by ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM job_descriptions WHERE id = ?', (jd_id,))
            row = cursor.fetchone()
            
            if row:
                # Handle different column counts (for backward compatibility)
                if len(row) >= 9:
                    return JobDescription(
                        id=row[0],
                        title=row[1],
                        company=row[2],
                        raw_text=row[3],
                        required_skills=json.loads(row[4]) if row[4] else [],
                        preferred_skills=json.loads(row[5]) if row[5] else [],
                        experience_required=row[6] if len(row) > 6 else "",
                        location=row[7] if len(row) > 7 else "",
                        created_at=datetime.fromisoformat(row[8]) if len(row) > 8 and row[8] else None
                    )
                else:
                    return JobDescription(
                        id=row[0],
                        title=row[1],
                        company=row[2],
                        raw_text=row[3],
                        required_skills=json.loads(row[4]) if row[4] else [],
                        preferred_skills=json.loads(row[5]) if row[5] else [],
                        experience_required="",
                        location="",
                        created_at=datetime.fromisoformat(row[6]) if len(row) > 6 and row[6] else None
                    )
            return None
    
    def save_analysis_result(self, result: AnalysisResult) -> int:
        """Save analysis result to database and return ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO analysis_results (resume_id, job_description_id, relevance_score, verdict, 
                                           matched_skills, missing_skills, semantic_score, match_rate, feedback)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                result.resume_id,
                result.job_description_id,
                result.relevance_score,
                result.verdict,
                json.dumps(result.matched_skills),
                json.dumps(result.missing_skills),
                result.semantic_score,
                result.match_rate,
                result.feedback
            ))
            return cursor.lastrowid
    
    def get_analysis_results(self, limit: int = 10) -> List[AnalysisResult]:
        """Get recent analysis results"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM analysis_results 
                ORDER BY created_at DESC 
                LIMIT ?
            ''', (limit,))
            
            results = []
            for row in cursor.fetchall():
                results.append(AnalysisResult(
                    id=row[0],
                    resume_id=row[1],
                    job_description_id=row[2],
                    relevance_score=row[3],
                    verdict=row[4],
                    matched_skills=json.loads(row[5]) if row[5] else [],
                    missing_skills=json.loads(row[6]) if row[6] else [],
                    semantic_score=row[7],
                    match_rate=row[8],
                    feedback=row[9],
                    created_at=datetime.fromisoformat(row[10]) if row[10] else None
                ))
            return results
    
    def save_skill(self, skill: Skill) -> int:
        """Save skill to database and return ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO skills (name, category, synonyms)
                VALUES (?, ?, ?)
            ''', (
                skill.name,
                skill.category,
                json.dumps(skill.synonyms)
            ))
            return cursor.lastrowid
    
    def get_all_skills(self) -> List[Skill]:
        """Get all skills from database"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM skills ORDER BY name')
            
            skills = []
            for row in cursor.fetchall():
                skills.append(Skill(
                    id=row[0],
                    name=row[1],
                    category=row[2],
                    synonyms=json.loads(row[3]) if row[3] else [],
                    created_at=datetime.fromisoformat(row[4]) if row[4] else None
                ))
            return skills
    
    def load_skills_from_file(self, file_path: str):
        """Load skills from text file into database"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                skills = [line.strip() for line in f if line.strip()]

            # Use batch processing to improve performance
            batch_size = 50
            for i in range(0, len(skills), batch_size):
                batch = skills[i:i + batch_size]
                for skill_name in batch:
                    skill = Skill(name=skill_name, category="General")
                    self.save_skill(skill)

                # Print progress for large batches
                if len(skills) > 100 and (i // batch_size + 1) % 10 == 0:
                    print(f"Loaded {min(i + batch_size, len(skills))}/{len(skills)} skills...")

            print(f"Loaded {len(skills)} skills from {file_path}")
        except Exception as e:
            print(f"Error loading skills: {e}")

# Global database instance
db = DatabaseManager()