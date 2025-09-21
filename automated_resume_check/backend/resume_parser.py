# resume_parser.py
import PyPDF2
import docx
import re
from typing import List, Dict, Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from models import Resume

def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from a PDF file.
    
    Args:
        file_path (str): Path to the PDF file
        
    Returns:
        str: Extracted text from the PDF
    """
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        return text
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
        return ""

def extract_text_from_docx(file_path: str) -> str:
    """
    Extract text from a DOCX file.
    
    Args:
        file_path (str): Path to the DOCX file
        
    Returns:
        str: Extracted text from the DOCX
    """
    try:
        doc = docx.Document(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text
    except Exception as e:
        print(f"Error extracting text from DOCX: {e}")
        return ""

def extract_contact_info(text: str) -> Dict[str, str]:
    """Extract contact information from resume text"""
    contact_info = {}
    
    # Extract name - look for the first line that looks like a name
    # Usually the first non-empty line or after common headers
    lines = text.split('\n')
    name = None
    
    # Look for name patterns in the first few lines
    for i, line in enumerate(lines[:10]):  # Check first 10 lines
        line = line.strip()
        if not line:
            continue
            
        # Skip common resume headers
        if any(header in line.lower() for header in ['resume', 'cv', 'curriculum vitae', 'contact', 'personal']):
            continue
            
        # Look for name patterns (2-4 words, mostly letters, no special chars except spaces, hyphens, apostrophes)
        if re.match(r'^[A-Za-z\s\-\'\.]{2,50}$', line) and len(line.split()) >= 2 and len(line.split()) <= 4:
            # Additional validation - should not contain common resume keywords
            if not any(keyword in line.lower() for keyword in ['email', 'phone', 'address', 'linkedin', 'github', 'objective', 'summary', 'experience', 'education', 'skills']):
                name = line
                break
    
    if name:
        contact_info['name'] = name
    
    # Email pattern
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    email_match = re.search(email_pattern, text)
    if email_match:
        contact_info['email'] = email_match.group()
    
    # Phone pattern (various formats)
    phone_patterns = [
        r'\+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}',
        r'\+?[0-9]{1,3}[-.\s]?[0-9]{3,4}[-.\s]?[0-9]{3,4}[-.\s]?[0-9]{3,4}'
    ]
    
    for pattern in phone_patterns:
        phone_match = re.search(pattern, text)
        if phone_match:
            contact_info['phone'] = phone_match.group().strip()
            break
    
    # LinkedIn pattern
    linkedin_pattern = r'linkedin\.com/in/[\w-]+'
    linkedin_match = re.search(linkedin_pattern, text, re.IGNORECASE)
    if linkedin_match:
        contact_info['linkedin'] = linkedin_match.group()
    
    # GitHub pattern
    github_pattern = r'github\.com/[\w-]+'
    github_match = re.search(github_pattern, text, re.IGNORECASE)
    if github_match:
        contact_info['github'] = github_match.group()
    
    return contact_info

def extract_work_experience(text: str) -> List[Dict[str, str]]:
    """Extract work experience from resume text"""
    work_experience = []
    
    # Common job title patterns
    job_titles = [
        'Software Engineer', 'Developer', 'Data Scientist', 'Analyst', 'Manager',
        'Consultant', 'Specialist', 'Coordinator', 'Director', 'Lead', 'Senior',
        'Junior', 'Intern', 'Architect', 'Designer', 'Researcher'
    ]
    
    # Look for experience sections
    experience_sections = re.findall(
        r'(?:experience|work history|employment|professional experience)[\s\S]*?(?=(?:education|skills|projects|achievements|$))',
        text, re.IGNORECASE
    )
    
    for section in experience_sections:
        # Extract company names (usually in caps or after "at")
        companies = re.findall(r'(?:at|@)\s*([A-Z][A-Za-z\s&.,]+)', section)
        
        # Extract job titles
        for title in job_titles:
            if title.lower() in section.lower():
                work_experience.append({
                    'title': title,
                    'company': companies[0] if companies else 'Unknown',
                    'description': section[:200] + '...' if len(section) > 200 else section
                })
                break
    
    return work_experience

def extract_education(text: str) -> List[Dict[str, str]]:
    """Extract education information from resume text"""
    education = []
    
    # Degree patterns
    degree_patterns = [
        r'(Bachelor|Master|PhD|Doctorate|Associate|Certificate|Diploma)[\s\w]*?(?:in|of|,)\s*([A-Za-z\s]+)',
        r'(B\.?S\.?|M\.?S\.?|B\.?A\.?|M\.?A\.?|Ph\.?D\.?)[\s\w]*?(?:in|of|,)\s*([A-Za-z\s]+)'
    ]
    
    # University patterns
    university_patterns = [
        r'(?:University|College|Institute|School)\s+of\s+([A-Za-z\s]+)',
        r'([A-Za-z\s]+)\s+(?:University|College|Institute)'
    ]
    
    for pattern in degree_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            education.append({
                'degree': match[0] if isinstance(match, tuple) else match,
                'field': match[1] if isinstance(match, tuple) and len(match) > 1 else 'Unknown',
                'institution': 'Unknown'
            })
    
    return education

def extract_skills_enhanced(text: str, skills_db: List[str]) -> List[str]:
    """Enhanced skill extraction with better pattern matching"""
    found_skills = []
    text_lower = text.lower()
    
    for skill in skills_db:
        # Exact match with word boundaries
        if re.search(r'\b' + re.escape(skill.lower()) + r'\b', text_lower):
            found_skills.append(skill)
        else:
            # Try partial matching for compound skills
            skill_words = skill.lower().split()
            if len(skill_words) > 1:
                # Check if all words in skill name are present
                if all(word in text_lower for word in skill_words):
                    found_skills.append(skill)
    
    return found_skills

def parse_resume(file_path: str, skills_db: List[str]) -> Resume:
    """
    Parse resume file and extract structured data
    
    Args:
        file_path (str): Path to resume file
        skills_db (List[str]): List of skills to match against
        
    Returns:
        Resume: Structured resume object
    """
    # Extract raw text
    if file_path.lower().endswith('.pdf'):
        raw_text = extract_text_from_pdf(file_path)
    else:
        raw_text = extract_text_from_docx(file_path)
    
    if not raw_text.strip():
        return Resume(filename=file_path, raw_text="")
    
    # Extract structured information
    contact_info = extract_contact_info(raw_text)
    work_experience = extract_work_experience(raw_text)
    education = extract_education(raw_text)
    extracted_skills = extract_skills_enhanced(raw_text, skills_db)
    
    return Resume(
        filename=file_path,
        raw_text=raw_text,
        extracted_skills=extracted_skills,
        work_experience=work_experience,
        education=education,
        contact_info=contact_info
    )