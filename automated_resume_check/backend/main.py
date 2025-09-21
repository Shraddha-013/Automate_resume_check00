import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from resume_parser import extract_text_from_pdf, extract_text_from_docx
from jd_parser import extract_skills_from_jd
from hard_match import keyword_match
from semantic_match import semantic_similarity
from scoring import final_score


# ---- Test strings ----
jd_text = "We are looking for a Data Analyst with Python, SQL, and Excel skills."
resume_text = "Experienced Data Analyst skilled in Python, Excel, and Tableau. Worked on multiple BI projects."

# Skills database
skills_db = ["Python", "SQL", "Java", "Excel", "Power BI", "Machine Learning"]

# Extract skills from JD
jd_skills = extract_skills_from_jd(jd_text, skills_db)

# Hard match
matched, missing = keyword_match(resume_text, jd_skills)

# Semantic match
semantic_score = semantic_similarity(resume_text, jd_text)

# Final score & verdict
final, verdict, breakdown = final_score(len(matched), len(jd_skills), semantic_score, missing)

# Print results
print("✅ Relevance Score:", final)
print("✅ Verdict:", verdict)
print("✅ Matched Skills:", matched)
print("✅ Missing Skills:", missing)
