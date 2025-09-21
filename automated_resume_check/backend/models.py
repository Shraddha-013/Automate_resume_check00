# models.py
from datetime import datetime
from typing import List, Optional
from dataclasses import dataclass

@dataclass
class Resume:
    """Resume data model"""
    id: Optional[int] = None
    filename: str = ""
    raw_text: str = ""
    extracted_skills: List[str] = None
    work_experience: List[dict] = None
    education: List[dict] = None
    contact_info: dict = None
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.extracted_skills is None:
            self.extracted_skills = []
        if self.work_experience is None:
            self.work_experience = []
        if self.education is None:
            self.education = []
        if self.contact_info is None:
            self.contact_info = {}

@dataclass
class JobDescription:
    """Job description data model"""
    id: Optional[int] = None
    title: str = ""
    company: str = ""
    raw_text: str = ""
    required_skills: List[str] = None
    preferred_skills: List[str] = None
    experience_required: str = ""
    location: str = ""
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.required_skills is None:
            self.required_skills = []
        if self.preferred_skills is None:
            self.preferred_skills = []

@dataclass
class AnalysisResult:
    """Analysis result data model"""
    id: Optional[int] = None
    resume_id: int = 0
    job_description_id: int = 0
    relevance_score: float = 0.0
    verdict: str = ""
    matched_skills: List[str] = None
    missing_skills: List[str] = None
    semantic_score: float = 0.0
    match_rate: float = 0.0
    feedback: str = ""
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.matched_skills is None:
            self.matched_skills = []
        if self.missing_skills is None:
            self.missing_skills = []

@dataclass
class Skill:
    """Skill data model"""
    id: Optional[int] = None
    name: str = ""
    category: str = ""
    synonyms: List[str] = None
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.synonyms is None:
            self.synonyms = []