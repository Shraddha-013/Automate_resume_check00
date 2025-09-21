# semantic_match.py
import re
from typing import List
from collections import Counter

def semantic_similarity(resume_text: str, jd_text: str) -> float:
    """
    Calculate semantic similarity between resume and job description using simple text analysis.
    This is a basic implementation - in production, you'd use more sophisticated NLP models.
    
    Args:
        resume_text (str): Resume text
        jd_text (str): Job description text
        
    Returns:
        float: Similarity score between 0 and 1
    """
    if not resume_text or not jd_text:
        return 0.0
    
    # Simple word-based similarity using Jaccard similarity
    def preprocess_text(text: str) -> List[str]:
        # Convert to lowercase and extract words
        words = re.findall(r'\b\w+\b', text.lower())
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'}
        return [word for word in words if word not in stop_words and len(word) > 2]
    
    resume_words = set(preprocess_text(resume_text))
    jd_words = set(preprocess_text(jd_text))
    
    if not resume_words or not jd_words:
        return 0.0
    
    # Calculate Jaccard similarity
    intersection = len(resume_words.intersection(jd_words))
    union = len(resume_words.union(jd_words))
    
    return intersection / union if union > 0 else 0.0