import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.resume_parser import extract_text_from_pdf, extract_text_from_docx
from backend.jd_parser import extract_skills_from_jd
from backend.hard_match import keyword_match
from backend.semantic_match import semantic_similarity
from backend.scoring import final_score
import json
import csv
from datetime import datetime

def load_skills_database():
    """Load skills from the skills database file"""
    skills_db = []
    try:
        with open('data/skills.txt', 'r') as file:
            skills_db = [line.strip() for line in file if line.strip()]
    except FileNotFoundError:
        print("Warning: skills.txt not found, using default skills")
        skills_db = ["Python", "SQL", "Java", "Excel", "Machine Learning", "Data Analysis"]
    return skills_db

def test_multiple_resumes():
    """Test multiple resumes against a job description"""

    # Job description
    jd_text = """
    We are looking for a Senior Data Scientist with strong experience in Python, machine learning,
    and statistical analysis. The ideal candidate should have experience with deep learning frameworks
    like TensorFlow or PyTorch, and should be proficient in SQL and data visualization tools.
    Experience with cloud platforms (AWS, Azure, or GCP) and big data technologies is preferred.
    Strong communication skills and experience in leading data science projects are essential.
    """

    # Sample resumes (in practice, these would be loaded from files)
    resumes = [
        {
            "id": "resume_1",
            "name": "Data Scientist Resume 1",
            "text": """
            Experienced Data Scientist with 5+ years of experience in Python, R, and SQL.
            Proficient in machine learning algorithms, statistical modeling, and data visualization.
            Experience with TensorFlow, scikit-learn, and pandas. Strong background in A/B testing
            and statistical analysis. Led multiple data science projects and mentored junior analysts.
            """
        },
        {
            "id": "resume_2",
            "name": "Data Scientist Resume 2",
            "text": """
            Senior Data Analyst with expertise in Python, SQL, and Excel. Experience with Tableau
            and Power BI for data visualization. Worked on various business intelligence projects
            and created dashboards for stakeholders. Good understanding of statistical concepts.
            """
        },
        {
            "id": "resume_3",
            "name": "Data Scientist Resume 3",
            "text": """
            Machine Learning Engineer with deep expertise in Python, TensorFlow, PyTorch, and Keras.
            Extensive experience in deep learning, computer vision, and NLP. Proficient in AWS and GCP
            for deploying ML models. Led teams in developing production ML systems. Strong background
            in distributed computing and big data technologies. Published papers in top-tier conferences.
            """
        },
        {
            "id": "resume_4",
            "name": "Data Scientist Resume 4",
            "text": """
            Data Scientist with experience in Python, SQL, and statistical analysis. Familiar with
            basic machine learning concepts and data visualization. Entry-level position with strong
            academic background in mathematics and statistics. Eager to learn new technologies.
            """
        }
    ]

    # Load skills database
    skills_db = load_skills_database()

    # Extract skills from job description
    jd_skills = extract_skills_from_jd(jd_text, skills_db)
    print(f"📋 Job Description Skills: {jd_skills}")
    print("-" * 80)

    # Test each resume
    results = []

    for resume in resumes:
        print(f"\n🔍 Testing {resume['name']}")
        print("=" * 60)

        resume_text = resume['text']

        # Hard match
        matched, missing = keyword_match(resume_text, jd_skills)

        # Semantic match
        semantic_score = semantic_similarity(resume_text, jd_text)

        # Final score & verdict
        final, verdict, breakdown = final_score(len(matched), len(jd_skills), semantic_score, missing)

        # Store results
        result = {
            "resume_id": resume["id"],
            "resume_name": resume["name"],
            "score": final,
            "verdict": verdict,
            "matched_skills": matched,
            "missing_skills": missing,
            "semantic_score": semantic_score,
            "breakdown": breakdown
        }

        results.append(result)

        # Print individual results
        print(f"✅ Relevance Score: {final}")
        print(f"✅ Verdict: {verdict}")
        print(f"✅ Matched Skills: {matched}")
        print(f"✅ Missing Skills: {missing}")
        print(f"✅ Semantic Score: {semantic_score}")
        print(f"✅ Breakdown: {breakdown}")

    # Sort results by score (descending)
    results.sort(key=lambda x: x['score'], reverse=True)

    # Print summary
    print("\n" + "=" * 80)
    print("📊 SUMMARY - RANKED RESULTS")
    print("=" * 80)

    for i, result in enumerate(results, 1):
        print(f"{i}. {result['resume_name']}")
        print(f"   Score: {result['score']}")
        print(f"   Verdict: {result['verdict']}")
        print(f"   Matched: {len(result['matched_skills'])}/{len(jd_skills)} skills")
        print()

    # Save results to files
    save_results(results, jd_skills)

    return results

def save_results(results, jd_skills):
    """Save test results to JSON and CSV files"""

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Save as JSON
    json_filename = f"test_results_{timestamp}.json"
    with open(json_filename, 'w') as f:
        json.dump({
            "timestamp": timestamp,
            "job_description_skills": jd_skills,
            "results": results
        }, f, indent=2)

    # Save as CSV
    csv_filename = f"test_results_{timestamp}.csv"
    with open(csv_filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Rank", "Resume Name", "Score", "Verdict", "Matched Skills", "Missing Skills", "Semantic Score"])

        for i, result in enumerate(results, 1):
            writer.writerow([
                i,
                result["resume_name"],
                result["score"],
                result["verdict"],
                ", ".join(result["matched_skills"]),
                ", ".join(result["missing_skills"]),
                result["semantic_score"]
            ])

    print(f"\n💾 Results saved to:")
    print(f"   JSON: {json_filename}")
    print(f"   CSV: {csv_filename}")

def test_with_file_resumes(resume_files, jd_file=None):
    """Test multiple resume files against a job description file"""

    if jd_file and os.path.exists(jd_file):
        try:
            with open(jd_file, 'r') as f:
                jd_text = f.read()
        except Exception as e:
            print(f"Error reading job description file: {e}")
            return
    else:
        jd_text = """
        We are looking for a Senior Data Scientist with strong experience in Python, machine learning,
        and statistical analysis. The ideal candidate should have experience with deep learning frameworks
        like TensorFlow or PyTorch, and should be proficient in SQL and data visualization tools.
        Experience with cloud platforms (AWS, Azure, or GCP) and big data technologies is preferred.
        Strong communication skills and experience in leading data science projects are essential.
        """

    # Load skills database
    skills_db = load_skills_database()
    jd_skills = extract_skills_from_jd(jd_text, skills_db)

    print(f"📋 Job Description Skills: {jd_skills}")
    print("-" * 80)

    results = []

    for resume_file in resume_files:
        if not os.path.exists(resume_file):
            print(f"Warning: Resume file not found: {resume_file}")
            continue

        try:
            # Extract text based on file extension
            if resume_file.lower().endswith('.pdf'):
                resume_text = extract_text_from_pdf(resume_file)
            elif resume_file.lower().endswith('.docx'):
                resume_text = extract_text_from_docx(resume_file)
            else:
                # Try to read as text file
                with open(resume_file, 'r') as f:
                    resume_text = f.read()

            print(f"\n🔍 Testing {os.path.basename(resume_file)}")
            print("=" * 60)

            # Hard match
            matched, missing = keyword_match(resume_text, jd_skills)

            # Semantic match
            semantic_score = semantic_similarity(resume_text, jd_text)

            # Final score & verdict
            final, verdict, breakdown = final_score(len(matched), len(jd_skills), semantic_score, missing)

            result = {
                "resume_file": resume_file,
                "score": final,
                "verdict": verdict,
                "matched_skills": matched,
                "missing_skills": missing,
                "semantic_score": semantic_score,
                "breakdown": breakdown
            }

            results.append(result)

            print(f"✅ Relevance Score: {final}")
            print(f"✅ Verdict: {verdict}")
            print(f"✅ Matched Skills: {matched}")
            print(f"✅ Missing Skills: {missing}")

        except Exception as e:
            print(f"Error processing {resume_file}: {e}")

    # Sort and display results
    results.sort(key=lambda x: x['score'], reverse=True)

    print("\n" + "=" * 80)
    print("📊 SUMMARY - RANKED RESULTS")
    print("=" * 80)

    for i, result in enumerate(results, 1):
        print(f"{i}. {os.path.basename(result['resume_file'])}")
        print(f"   Score: {result['score']}")
        print(f"   Verdict: {result['verdict']}")
        print(f"   Matched: {len(result['matched_skills'])}/{len(jd_skills)} skills")
        print()

    return results

if __name__ == "__main__":
    print("🚀 Automated Resume Checker - Multiple Resumes Test")
    print("=" * 80)

    # Check if command line arguments are provided for file testing
    if len(sys.argv) > 1:
        resume_files = sys.argv[1:]
        jd_file = None
        if "--jd" in sys.argv and sys.argv.index("--jd") + 1 < len(sys.argv):
            jd_file = sys.argv[sys.argv.index("--jd") + 1]

        results = test_with_file_resumes(resume_files, jd_file)
    else:
        # Run with sample data
        results = test_multiple_resumes()

    print("\n✅ Test completed successfully!")
