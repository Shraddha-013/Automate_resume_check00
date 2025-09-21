# evaluation_service.py
from typing import List, Tuple
import sys
import os

# Add parent directory to path to import backend modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import Resume, JobDescription, AnalysisResult
from hard_match import keyword_match
from semantic_match import semantic_similarity
from scoring import final_score, calculate_experience_match, calculate_education_match, generate_detailed_feedback
from database import db

class EvaluationService:
    def __init__(self):
        self.db = db
    
    def evaluate_resume_match(self, resume: Resume, job_description: JobDescription) -> AnalysisResult:
        """Evaluate how well a resume matches a job description"""

        try:
            # Perform keyword matching
            matched_skills, missing_skills = keyword_match(
                resume.raw_text,
                job_description.required_skills
            )

            # Calculate semantic similarity
            semantic_score = semantic_similarity(resume.raw_text, job_description.raw_text)

            # Calculate experience match
            experience_match = calculate_experience_match(resume.raw_text, job_description.raw_text)

            # Calculate final score and verdict with enhanced scoring
            final_score_value, verdict, breakdown = final_score(
                len(matched_skills),
                len(job_description.required_skills),
                semantic_score,
                missing_skills,
                experience_match
            )

            # Calculate match rate
            match_rate = (len(matched_skills) / len(job_description.required_skills)) if job_description.required_skills else 0

            # Generate detailed feedback
            feedback = generate_detailed_feedback(
                final_score_value,
                verdict,
                breakdown,
                matched_skills,
                missing_skills
            )

            # Create analysis result
            result = AnalysisResult(
                resume_id=resume.id or 0,
                job_description_id=job_description.id or 0,
                relevance_score=final_score_value,
                verdict=verdict,
                matched_skills=matched_skills,
                missing_skills=missing_skills,
                semantic_score=semantic_score,
                match_rate=match_rate,
                feedback=feedback
            )

            # Save to database if both resume and JD have IDs
            if resume.id and job_description.id:
                result_id = self.db.save_analysis_result(result)
                result.id = result_id

            return result

        except Exception as e:
            # Return a safe fallback result if there's any error
            return AnalysisResult(
                resume_id=resume.id or 0,
                job_description_id=job_description.id or 0,
                relevance_score=0,
                verdict="Error",
                matched_skills=[],
                missing_skills=[],
                semantic_score=0.0,
                match_rate=0.0,
                feedback=f"Error during evaluation: {str(e)}. Please try again."
            )
    
    def generate_feedback(self, matched_skills: List[str], missing_skills: List[str], 
                         score: float, verdict: str) -> str:
        """Generate personalized feedback for the candidate"""
        feedback_parts = []
        
        # Score-based feedback
        if score >= 0.8:
            feedback_parts.append("🎉 Excellent match! Your skills align very well with the job requirements.")
        elif score >= 0.6:
            feedback_parts.append("👍 Good match! You have most of the required skills.")
        elif score >= 0.4:
            feedback_parts.append("⚠️ Fair match. Consider developing some additional skills.")
        elif score >= 0.2:
            feedback_parts.append("❌ Poor match. Significant skill gaps need to be addressed.")
        else:
            feedback_parts.append("🚫 No match. This role may not be suitable for your current skill set.")
        
        # Skills feedback
        if matched_skills:
            feedback_parts.append(f"\n✅ Strong skills: {', '.join(matched_skills[:5])}")
            if len(matched_skills) > 5:
                feedback_parts.append(f"   (and {len(matched_skills) - 5} more)")
        
        if missing_skills:
            feedback_parts.append(f"\n❌ Missing skills: {', '.join(missing_skills[:5])}")
            if len(missing_skills) > 5:
                feedback_parts.append(f"   (and {len(missing_skills) - 5} more)")
        
        # Recommendations
        if missing_skills:
            feedback_parts.append(f"\n💡 Recommendations:")
            feedback_parts.append(f"   • Focus on learning: {', '.join(missing_skills[:3])}")
            feedback_parts.append("   • Consider taking online courses or certifications")
            feedback_parts.append("   • Highlight any related experience in your resume")
        
        return "\n".join(feedback_parts)
    
    def get_evaluation_summary(self, result: AnalysisResult) -> dict:
        """Get summary of evaluation results"""
        return {
            'relevance_score': result.relevance_score,
            'verdict': result.verdict,
            'matched_skills': result.matched_skills,
            'missing_skills': result.missing_skills,
            'semantic_score': result.semantic_score,
            'match_rate': result.match_rate,
            'feedback': result.feedback,
            'matched_count': len(result.matched_skills),
            'missing_count': len(result.missing_skills),
            'total_required_skills': len(result.matched_skills) + len(result.missing_skills)
        }

# Global service instance
evaluation_service = EvaluationService()