# scoring.py
from typing import Tuple, List, Dict
import math

def final_score(matched_count: int, total_skills: int, semantic_score: float,
               missing_skills: List[str] = None, experience_match: float = 0.0) -> Tuple[int, str, Dict]:
    """
    Calculate final relevance score (0-100) and verdict based on comprehensive analysis.

    Args:
        matched_count (int): Number of matched skills
        total_skills (int): Total number of required skills
        semantic_score (float): Semantic similarity score (0-1)
        missing_skills (List[str]): List of missing skills
        experience_match (float): Experience level match (0-1)

    Returns:
        Tuple[int, str, Dict]: (final_score_0_100, verdict, detailed_breakdown)
    """
    try:
        if total_skills == 0:
            return 0, "No Match", {"reason": "No skills required"}

        # Calculate skill match ratio
        skill_ratio = matched_count / total_skills

        # Enhanced scoring with multiple factors
        skill_score = skill_ratio * 40  # 40% weight for skill matching
        semantic_score_scaled = semantic_score * 30  # 30% weight for semantic similarity
        experience_score = experience_match * 20  # 20% weight for experience
        completeness_bonus = min(10, matched_count * 2)  # 10% bonus for having many skills

        # Calculate final score (0-100)
        final_score = min(100, max(0, skill_score + semantic_score_scaled + experience_score + completeness_bonus))
        final_score = round(final_score)

        # Determine verdict based on score ranges
        if final_score >= 85:
            verdict = "High Suitability"
            verdict_color = "success"
        elif final_score >= 65:
            verdict = "Medium Suitability"
            verdict_color = "warning"
        elif final_score >= 40:
            verdict = "Low Suitability"
            verdict_color = "danger"
        else:
            verdict = "Not Suitable"
            verdict_color = "secondary"

        # Calculate match rate
        match_rate = (matched_count / total_skills) * 100 if total_skills > 0 else 0

        # Detailed breakdown
        breakdown = {
            "skill_score": round(skill_score, 1),
            "semantic_score": round(semantic_score_scaled, 1),
            "experience_score": round(experience_score, 1),
            "completeness_bonus": round(completeness_bonus, 1),
            "match_rate": round(match_rate, 1),
            "verdict_color": verdict_color,
            "missing_skills_count": len(missing_skills) if missing_skills else 0,
            "matched_skills_count": matched_count,
            "total_required_skills": total_skills
        }

        return final_score, verdict, breakdown

    except Exception as e:
        # Return safe fallback values if there's any error
        return 0, "Error", {
            "reason": f"Error calculating score: {str(e)}",
            "skill_score": 0,
            "semantic_score": 0,
            "experience_score": 0,
            "completeness_bonus": 0,
            "match_rate": 0,
            "verdict_color": "secondary",
            "missing_skills_count": 0,
            "matched_skills_count": 0,
            "total_required_skills": total_skills
        }

def calculate_experience_match(resume_text: str, jd_text: str) -> float:
    """
    Calculate experience level match between resume and job description.
    
    Args:
        resume_text (str): Resume text
        jd_text (str): Job description text
        
    Returns:
        float: Experience match score (0-1)
    """
    import re
    
    # Extract years of experience from job description
    jd_experience_patterns = [
        r'(\d+)[\+\-\s]*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)',
        r'(?:experience|exp)[\s\w]*?(\d+)[\+\-\s]*(?:years?|yrs?)',
        r'(\d+)[\+\-\s]*(?:years?|yrs?)\s*(?:in|with)'
    ]
    
    jd_years = 0
    for pattern in jd_experience_patterns:
        matches = re.findall(pattern, jd_text, re.IGNORECASE)
        if matches:
            jd_years = max([int(match) for match in matches if match.isdigit()])
            break
    
    # Extract years of experience from resume
    resume_experience_patterns = [
        r'(\d+)[\+\-\s]*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)',
        r'(?:experience|exp)[\s\w]*?(\d+)[\+\-\s]*(?:years?|yrs?)',
        r'(\d+)[\+\-\s]*(?:years?|yrs?)\s*(?:in|with)'
    ]
    
    resume_years = 0
    for pattern in resume_experience_patterns:
        matches = re.findall(pattern, resume_text, re.IGNORECASE)
        if matches:
            resume_years = max([int(match) for match in matches if match.isdigit()])
            break
    
    if jd_years == 0:
        return 0.5  # Neutral score if no experience requirement specified
    
    # Calculate match ratio
    if resume_years >= jd_years:
        return 1.0  # Perfect match or exceeds requirement
    else:
        return resume_years / jd_years  # Partial match based on ratio

def calculate_education_match(resume_text: str, jd_text: str) -> float:
    """
    Calculate education level match between resume and job description.
    
    Args:
        resume_text (str): Resume text
        jd_text (str): Job description text
        
    Returns:
        float: Education match score (0-1)
    """
    import re
    
    # Education level hierarchy
    education_levels = {
        'phd': 5, 'doctorate': 5, 'ph.d': 5,
        'master': 4, 'mba': 4, 'ms': 4, 'ma': 4, 'm.sc': 4, 'm.tech': 4,
        'bachelor': 3, 'bachelor\'s': 3, 'b.tech': 3, 'b.e': 3, 'b.sc': 3, 'b.com': 3, 'b.a': 3,
        'diploma': 2, 'certificate': 1, 'high school': 1, '12th': 1
    }
    
    # Extract education from job description
    jd_education_level = 0
    for level, score in education_levels.items():
        if re.search(r'\b' + level + r'\b', jd_text, re.IGNORECASE):
            jd_education_level = max(jd_education_level, score)
    
    # Extract education from resume
    resume_education_level = 0
    for level, score in education_levels.items():
        if re.search(r'\b' + level + r'\b', resume_text, re.IGNORECASE):
            resume_education_level = max(resume_education_level, score)
    
    if jd_education_level == 0:
        return 0.5  # Neutral score if no education requirement specified
    
    if resume_education_level >= jd_education_level:
        return 1.0  # Perfect match or exceeds requirement
    else:
        return resume_education_level / jd_education_level  # Partial match based on ratio

def generate_detailed_feedback(score: int, verdict: str, breakdown: Dict,
                             matched_skills: List[str], missing_skills: List[str]) -> str:
    """
    Generate detailed feedback based on comprehensive analysis.

    Args:
        score (int): Final score (0-100)
        verdict (str): Verdict string
        breakdown (Dict): Detailed breakdown of scores
        matched_skills (List[str]): List of matched skills
        missing_skills (List[str]): List of missing skills

    Returns:
        str: Detailed feedback message
    """
    try:
        feedback_parts = []

        # Score-based feedback
        if score >= 85:
            feedback_parts.append("🎉 **Excellent Match!** Your profile strongly aligns with the job requirements.")
        elif score >= 65:
            feedback_parts.append("👍 **Good Match!** You have most of the required qualifications.")
        elif score >= 40:
            feedback_parts.append("⚠️ **Fair Match.** Consider developing some additional skills.")
        else:
            feedback_parts.append("❌ **Poor Match.** Significant gaps need to be addressed.")

        # Skills analysis
        if matched_skills:
            feedback_parts.append(f"\n✅ **Strong Skills ({len(matched_skills)}):** {', '.join(matched_skills[:5])}")
            if len(matched_skills) > 5:
                feedback_parts.append(f"   *And {len(matched_skills) - 5} more skills*")

        if missing_skills:
            feedback_parts.append(f"\n❌ **Missing Skills ({len(missing_skills)}):** {', '.join(missing_skills[:5])}")
            if len(missing_skills) > 5:
                feedback_parts.append(f"   *And {len(missing_skills) - 5} more skills*")

        # Detailed breakdown - with safe access to breakdown dictionary
        feedback_parts.append(f"\n📊 **Score Breakdown:**")
        skill_score = breakdown.get('skill_score', 0)
        semantic_score = breakdown.get('semantic_score', 0)
        experience_score = breakdown.get('experience_score', 0)
        completeness_bonus = breakdown.get('completeness_bonus', 0)

        feedback_parts.append(f"   • Skills Match: {skill_score}/40")
        feedback_parts.append(f"   • Semantic Similarity: {semantic_score}/30")
        feedback_parts.append(f"   • Experience Match: {experience_score}/20")
        feedback_parts.append(f"   • Completeness Bonus: {completeness_bonus}/10")

        # Recommendations
        if missing_skills:
            feedback_parts.append(f"\n💡 **Recommendations:**")
            feedback_parts.append(f"   • Focus on learning: {', '.join(missing_skills[:3])}")
            feedback_parts.append("   • Consider online courses or certifications")
            feedback_parts.append("   • Highlight any related experience in your resume")
            feedback_parts.append("   • Practice with projects using these technologies")

        return "\n".join(feedback_parts)

    except Exception as e:
        # Return basic feedback if there's any error
        return f"Analysis completed with score: {score}. Verdict: {verdict}. Please check the detailed breakdown for more information."
