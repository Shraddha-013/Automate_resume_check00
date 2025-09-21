# nlp_processor.py
import re
import spacy
import nltk
from typing import List, Dict, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

class NLPProcessor:
    def __init__(self):
        self.nlp = None
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize spaCy and NLTK models"""
        try:
            # Try to load English model
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("spaCy English model not found. Please install with: python -m spacy download en_core_web_sm")
            self.nlp = None
        
        # Download required NLTK data
        try:
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
            nltk.download('averaged_perceptron_tagger', quiet=True)
        except:
            pass
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Extract named entities from text using spaCy"""
        if not self.nlp:
            return {"PERSON": [], "ORG": [], "GPE": [], "TECH": []}
        
        doc = self.nlp(text)
        entities = {
            "PERSON": [],
            "ORG": [],
            "GPE": [],
            "TECH": [],
            "SKILL": [],
            "DEGREE": [],
            "EXPERIENCE": []
        }
        
        for ent in doc.ents:
            if ent.label_ in entities:
                entities[ent.label_].append(ent.text)
        
        # Extract additional technical terms
        tech_terms = self._extract_technical_terms(text)
        entities["TECH"].extend(tech_terms)
        
        # Extract degree information
        degrees = self._extract_degrees(text)
        entities["DEGREE"].extend(degrees)
        
        # Extract experience information
        experience = self._extract_experience_terms(text)
        entities["EXPERIENCE"].extend(experience)
        
        return entities
    
    def _extract_technical_terms(self, text: str) -> List[str]:
        """Extract technical terms and skills from text"""
        tech_patterns = [
            r'\b(?:Python|Java|JavaScript|React|Node\.js|SQL|MongoDB|PostgreSQL|AWS|Docker|Git)\b',
            r'\b(?:Machine Learning|Data Science|AI|Artificial Intelligence|Deep Learning)\b',
            r'\b(?:Agile|Scrum|DevOps|CI/CD|Microservices|REST|API)\b',
            r'\b(?:TensorFlow|PyTorch|Pandas|NumPy|Scikit-learn|Keras)\b',
            r'\b(?:HTML|CSS|Bootstrap|jQuery|Angular|Vue\.js|Express\.js)\b'
        ]
        
        tech_terms = []
        for pattern in tech_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            tech_terms.extend(matches)
        
        return list(set(tech_terms))
    
    def _extract_degrees(self, text: str) -> List[str]:
        """Extract degree information from text"""
        degree_patterns = [
            r'\b(?:Bachelor|Master|PhD|Doctorate|B\.?S\.?|M\.?S\.?|B\.?A\.?|M\.?A\.?|Ph\.?D\.?)\b',
            r'\b(?:B\.?Tech|M\.?Tech|B\.?E|M\.?E|B\.?Com|M\.?Com|B\.?Sc|M\.?Sc)\b',
            r'\b(?:MBA|MCA|BCA|MCA|Diploma|Certificate)\b'
        ]
        
        degrees = []
        for pattern in degree_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            degrees.extend(matches)
        
        return list(set(degrees))
    
    def _extract_experience_terms(self, text: str) -> List[str]:
        """Extract experience-related terms from text"""
        exp_patterns = [
            r'\b(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)\b',
            r'\b(?:experienced|senior|junior|lead|principal|architect)\b',
            r'\b(?:intern|internship|trainee|entry-level|fresher)\b'
        ]
        
        experience = []
        for pattern in exp_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            experience.extend(matches)
        
        return list(set(experience))
    
    def calculate_tfidf_similarity(self, text1: str, text2: str) -> float:
        """Calculate TF-IDF similarity between two texts"""
        try:
            # Combine texts for fitting
            texts = [text1, text2]
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(texts)
            
            # Calculate cosine similarity
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except Exception as e:
            print(f"Error calculating TF-IDF similarity: {e}")
            return 0.0
    
    def extract_key_phrases(self, text: str, max_phrases: int = 10) -> List[str]:
        """Extract key phrases from text using TF-IDF"""
        try:
            # Split text into sentences
            sentences = re.split(r'[.!?]+', text)
            sentences = [s.strip() for s in sentences if s.strip()]
            
            if len(sentences) < 2:
                return []
            
            # Calculate TF-IDF for sentences
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(sentences)
            feature_names = self.tfidf_vectorizer.get_feature_names_out()
            
            # Get top terms for each sentence
            key_phrases = []
            for i, sentence in enumerate(sentences):
                if i < tfidf_matrix.shape[0]:
                    scores = tfidf_matrix[i].toarray()[0]
                    top_indices = np.argsort(scores)[-3:][::-1]  # Top 3 terms
                    phrase_terms = [feature_names[idx] for idx in top_indices if scores[idx] > 0]
                    if phrase_terms:
                        key_phrases.append(' '.join(phrase_terms))
            
            return key_phrases[:max_phrases]
        except Exception as e:
            print(f"Error extracting key phrases: {e}")
            return []
    
    def normalize_text(self, text: str) -> str:
        """Normalize text for better processing"""
        if not self.nlp:
            return text
        
        doc = self.nlp(text)
        
        # Remove stop words and lemmatize
        normalized_tokens = []
        for token in doc:
            if not token.is_stop and not token.is_punct and not token.is_space:
                normalized_tokens.append(token.lemma_.lower())
        
        return ' '.join(normalized_tokens)
    
    def extract_skills_advanced(self, text: str, skills_db: List[str]) -> List[str]:
        """Advanced skill extraction using NLP techniques"""
        found_skills = []
        text_lower = text.lower()
        
        # Direct matching
        for skill in skills_db:
            if re.search(r'\b' + re.escape(skill.lower()) + r'\b', text_lower):
                found_skills.append(skill)
        
        # Fuzzy matching for similar skills
        for skill in skills_db:
            if skill not in found_skills:
                # Check for partial matches
                skill_words = skill.lower().split()
                if len(skill_words) > 1:
                    # Check if all words in skill name are present
                    if all(word in text_lower for word in skill_words):
                        found_skills.append(skill)
                else:
                    # Check for similar words
                    if self._is_similar_skill(skill, text_lower):
                        found_skills.append(skill)
        
        return list(set(found_skills))
    
    def _is_similar_skill(self, skill: str, text: str) -> bool:
        """Check if a skill is similar to text using simple similarity"""
        skill_words = skill.lower().split()
        text_words = text.split()
        
        for skill_word in skill_words:
            for text_word in text_words:
                if len(skill_word) > 3 and len(text_word) > 3:
                    # Simple similarity check
                    if skill_word in text_word or text_word in skill_word:
                        return True
                    # Check for common abbreviations
                    if self._is_abbreviation(skill_word, text_word):
                        return True
        
        return False
    
    def _is_abbreviation(self, word1: str, word2: str) -> bool:
        """Check if one word is an abbreviation of another"""
        if len(word1) < 3 or len(word2) < 3:
            return False
        
        # Check if word1 is abbreviation of word2
        if len(word1) < len(word2):
            return word1.lower() in word2.lower()
        # Check if word2 is abbreviation of word1
        else:
            return word2.lower() in word1.lower()
    
    def calculate_semantic_similarity_advanced(self, text1: str, text2: str) -> float:
        """Calculate advanced semantic similarity using multiple methods"""
        # TF-IDF similarity
        tfidf_sim = self.calculate_tfidf_similarity(text1, text2)
        
        # Normalize texts
        norm_text1 = self.normalize_text(text1)
        norm_text2 = self.normalize_text(text2)
        
        # Calculate Jaccard similarity on normalized texts
        words1 = set(norm_text1.split())
        words2 = set(norm_text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        jaccard_sim = len(words1.intersection(words2)) / len(words1.union(words2))
        
        # Weighted combination
        final_similarity = (tfidf_sim * 0.7) + (jaccard_sim * 0.3)
        
        return min(1.0, max(0.0, final_similarity))

# Global NLP processor instance
nlp_processor = NLPProcessor()
