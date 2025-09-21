# hard_match.py
import re
from typing import List, Tuple

def keyword_match(resume_text: str, jd_skills: List[str]) -> Tuple[List[str], List[str]]:
    """
    Perform keyword matching between resume text and job description skills.
    
    Args:
        resume_text (str): Resume text to search in
        jd_skills (List[str]): List of skills from job description
        
    Returns:
        Tuple[List[str], List[str]]: (matched_skills, missing_skills)
    """
    if not resume_text or not jd_skills:
        return [], jd_skills
    
    # Convert to lowercase for case-insensitive matching
    resume_lower = resume_text.lower()
    matched_skills = []
    missing_skills = []
    
    for skill in jd_skills:
        # Create a case-insensitive pattern with word boundaries
        pattern = r'\b' + re.escape(skill.lower()) + r'\b'
        if re.search(pattern, resume_lower):
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)
    
    return matched_skills, missing_skills