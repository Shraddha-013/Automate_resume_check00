# jd_parser.py
import re
from typing import List

def extract_skills_from_jd(jd_text: str, skills_db: List[str]) -> List[str]:
    """
    Extract skills from job description text by matching against a skills database.
    
    Args:
        jd_text (str): Job description text
        skills_db (List[str]): List of skills to match against
        
    Returns:
        List[str]: List of matched skills found in the job description
    """
    if not jd_text or not skills_db:
        return []
    
    # Convert to lowercase for case-insensitive matching
    jd_lower = jd_text.lower()
    matched_skills = []
    
    for skill in skills_db:
        # Create a case-insensitive pattern
        pattern = r'\b' + re.escape(skill.lower()) + r'\b'
        if re.search(pattern, jd_lower):
            matched_skills.append(skill)
    
    return matched_skills