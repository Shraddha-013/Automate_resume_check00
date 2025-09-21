# app.py
from flask import Flask, render_template, request, jsonify, redirect, url_for
import os
import sys
from werkzeug.utils import secure_filename
from datetime import datetime
import pandas as pd
from io import BytesIO
import base64

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from services.resume_service import resume_service
from services.jd_service import jd_service
from services.evaluation_service import evaluation_service
from services.batch_service import batch_service
from database import db
from notifications import notification_service
from analytics import analytics_service
from backend.export_service import export_service
from progress_tracker import progress_tracker

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'docx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Initialize database and load skills
def init_app():
    """Initialize application with database and skills"""
    # Load skills from file if it exists
    skills_file = os.path.join(os.path.dirname(__file__), '..', 'data', 'skills.txt')
    if os.path.exists(skills_file):
        db.load_skills_from_file(skills_file)
    else:
        # Fallback to default skills
        default_skills = [
            "Python", "SQL", "Java", "JavaScript", "React", "Node.js", "Excel", "Power BI",
            "Machine Learning", "Data Analysis", "Tableau", "AWS", "Docker", "Git",
            "HTML", "CSS", "Bootstrap", "MongoDB", "PostgreSQL", "Django", "Flask",
            "Pandas", "NumPy", "Scikit-learn", "TensorFlow", "PyTorch", "R", "SAS",
            "Project Management", "Agile", "Scrum", "Leadership", "Communication"
        ]
        for skill in default_skills:
            from models import Skill
            skill_obj = Skill(name=skill, category="General")
            db.save_skill(skill_obj)

    return db.get_all_skills()

# Global variable to store skills database
SKILLS_DB = []

def get_skills_db():
    """Get skills database, initializing if necessary"""
    global SKILLS_DB
    if not SKILLS_DB:
        SKILLS_DB.extend([skill.name for skill in init_app()])
    return SKILLS_DB

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'resume' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['resume']
    jd_text = request.form.get('job_description', '')
    job_title = request.form.get('job_title', 'Software Engineer')
    company = request.form.get('company', 'Unknown Company')

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not jd_text.strip():
        return jsonify({'error': 'Job description is required'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        try:
            # Process resume using enhanced service
            resume = resume_service.process_resume_file(filepath, get_skills_db())

            # Process job description
            job_description = jd_service.process_job_description(job_title, company, jd_text, get_skills_db())

            # Evaluate match
            result = evaluation_service.evaluate_resume_match(resume, job_description)

            # Get summary for response
            results = evaluation_service.get_evaluation_summary(result)

            # Clean up uploaded file
            os.remove(filepath)

            return jsonify(results)

        except Exception as e:
            # Clean up uploaded file on error
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'error': f'Error processing file: {str(e)}'}), 500

    return jsonify({'error': 'Invalid file type. Please upload PDF or DOCX files only.'}), 400

@app.route('/test')
def test_analysis():
    """Test endpoint with sample data"""
    jd_text = "We are looking for a Data Analyst with Python, SQL, and Excel skills."
    resume_text = "Experienced Data Analyst skilled in Python, Excel, and Tableau. Worked on multiple BI projects."

    # Create temporary resume and job description objects
    from models import Resume, JobDescription

    resume = Resume(filename="test_resume.txt", raw_text=resume_text)
    job_description = JobDescription(title="Data Analyst", company="Test Company", raw_text=jd_text)

    # Process them
    resume.extracted_skills = resume_service.extract_skills_from_resume(resume)
    job_description.required_skills = jd_service.extract_skills_from_jd(jd_text, get_skills_db())

    # Evaluate match
    result = evaluation_service.evaluate_resume_match(resume, job_description)
    results = evaluation_service.get_evaluation_summary(result)

    return jsonify(results)

@app.route('/history')
def get_history():
    """Get analysis history"""
    results = db.get_analysis_results(limit=20)
    return jsonify([evaluation_service.get_evaluation_summary(result) for result in results])

@app.route('/dashboard')
def dashboard():
    """Placement team dashboard"""
    return render_template('dashboard.html')

@app.route('/analytics')
def analytics():
    """Analytics dashboard"""
    return render_template('analytics_fixed.html')

@app.route('/placement-dashboard')
def placement_dashboard():
    """Placement team dashboard"""
    return render_template('dashboard.html')

@app.route('/api/applications')
def get_applications():
    """Get all applications for dashboard"""
    results = db.get_analysis_results(limit=100)
    applications = []

    for result in results:
        # Get resume and job description details
        resume = db.get_resume(result.resume_id) if result.resume_id else None
        jd = db.get_job_description(result.job_description_id) if result.job_description_id else None

        applications.append({
            'id': result.id,
            'candidate_name': resume.contact_info.get('name', 'Unknown') if resume and resume.contact_info else 'Unknown',
            'email': resume.contact_info.get('email', '') if resume and resume.contact_info else '',
            'phone': resume.contact_info.get('phone', '') if resume and resume.contact_info else '',
            'job_title': jd.title if jd else 'Unknown',
            'company': jd.company if jd else 'Unknown',
            'location': jd.location if jd else '',
            'relevance_score': result.relevance_score,
            'verdict': result.verdict,
            'matched_skills': result.matched_skills,
            'missing_skills': result.missing_skills,
            'matched_count': len(result.matched_skills),
            'total_required_skills': len(result.matched_skills) + len(result.missing_skills),
            'semantic_score': result.semantic_score,
            'feedback': result.feedback,
            'created_at': result.created_at.isoformat() if result.created_at else ''
        })

    return jsonify(applications)

@app.route('/api/stats')
def get_stats():
    """Get dashboard statistics"""
    results = db.get_analysis_results(limit=1000)

    total_applications = len(results)
    high_suitability = len([r for r in results if r.verdict == 'High Suitability'])
    medium_suitability = len([r for r in results if r.verdict == 'Medium Suitability'])
    low_suitability = len([r for r in results if r.verdict == 'Low Suitability'])

    return jsonify({
        'total_applications': total_applications,
        'high_suitability': high_suitability,
        'medium_suitability': medium_suitability,
        'low_suitability': low_suitability
    })

@app.route('/api/job-posting', methods=['POST'])
def create_job_posting():
    """Create new job posting"""
    try:
        title = request.form.get('job_title')
        company = request.form.get('company')
        jd_text = request.form.get('job_description')
        location = request.form.get('location', '')
        experience_required = request.form.get('experience_required', '')

        if not all([title, company, jd_text]):
            return jsonify({'error': 'Missing required fields'}), 400

        # Create job description
        job_description = jd_service.process_job_description(title, company, jd_text, get_skills_db())
        job_description.location = location
        job_description.experience_required = experience_required

        # Update in database
        import sqlite3
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE job_descriptions
                SET location = ?, experience_required = ?
                WHERE id = ?
            ''', (location, experience_required, job_description.id))
            conn.commit()

        return jsonify({'message': 'Job posting created successfully', 'id': job_description.id})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Advanced Analytics Endpoints
@app.route('/api/analytics')
def get_analytics():
    """Get detailed analytics"""
    try:
        days = request.args.get('days', 30, type=int)
        analytics = analytics_service.get_detailed_analytics(days)
        return jsonify(analytics)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/weekly')
def get_weekly_analytics():
    """Get weekly analytics report"""
    try:
        analytics = analytics_service.generate_weekly_report()
        return jsonify(analytics)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/monthly')
def get_monthly_analytics():
    """Get monthly analytics report"""
    try:
        analytics = analytics_service.generate_monthly_report()
        return jsonify(analytics)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Export Endpoints
@app.route('/api/export/applications/csv')
def export_applications_csv():
    """Export applications to CSV"""
    try:
        results = db.get_analysis_results(limit=1000)
        applications = []

        for result in results:
            resume = db.get_resume(result.resume_id) if result.resume_id else None
            jd = db.get_job_description(result.job_description_id) if result.job_description_id else None

            applications.append({
                'id': result.id,
                'candidate_name': resume.contact_info.get('name', 'Unknown') if resume and resume.contact_info else 'Unknown',
                'email': resume.contact_info.get('email', '') if resume and resume.contact_info else '',
                'phone': resume.contact_info.get('phone', '') if resume and resume.contact_info else '',
                'job_title': jd.title if jd else 'Unknown',
                'company': jd.company if jd else 'Unknown',
                'location': jd.location if jd else '',
                'relevance_score': result.relevance_score,
                'verdict': result.verdict,
                'matched_count': len(result.matched_skills),
                'total_required_skills': len(result.matched_skills) + len(result.missing_skills),
                'semantic_score': result.semantic_score,
                'created_at': result.created_at.isoformat() if result.created_at else ''
            })

        csv_data = export_service.export_applications_to_csv(applications)
        if csv_data:
            return jsonify({'csv_data': csv_data, 'filename': f'applications_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'})
        else:
            return jsonify({'error': 'No data to export'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/analytics/excel')
def export_analytics_excel():
    """Export analytics to Excel"""
    try:
        days = request.args.get('days', 30, type=int)
        analytics = analytics_service.get_detailed_analytics(days)
        excel_data = export_service.export_analytics_to_excel(analytics)

        if excel_data:
            return jsonify({'excel_data': excel_data, 'filename': f'analytics_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'})
        else:
            return jsonify({'error': 'No data to export'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/all/excel')
def export_all_data_excel():
    """Export all data (applications + analytics) to Excel"""
    try:
        days = request.args.get('days', 30, type=int)

        # Get applications data
        results = db.get_analysis_results(limit=1000)
        applications = []

        for result in results:
            resume = db.get_resume(result.resume_id) if result.resume_id else None
            jd = db.get_job_description(result.job_description_id) if result.job_description_id else None

            applications.append({
                'id': result.id,
                'candidate_name': resume.contact_info.get('name', 'Unknown') if resume and resume.contact_info else 'Unknown',
                'email': resume.contact_info.get('email', '') if resume and resume.contact_info else '',
                'phone': resume.contact_info.get('phone', '') if resume and resume.contact_info else '',
                'job_title': jd.title if jd else 'Unknown',
                'company': jd.company if jd else 'Unknown',
                'location': jd.location if jd else '',
                'relevance_score': result.relevance_score,
                'verdict': result.verdict,
                'matched_count': len(result.matched_skills),
                'total_required_skills': len(result.matched_skills) + len(result.missing_skills),
                'semantic_score': result.semantic_score,
                'created_at': result.created_at.isoformat() if result.created_at else ''
            })

        # Get analytics data
        analytics = analytics_service.get_detailed_analytics(days)

        # Create comprehensive Excel file with multiple sheets
        output = BytesIO()

        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Applications sheet
            if applications:
                apps_df = pd.DataFrame(applications)
                apps_df.to_excel(writer, sheet_name='Applications', index=False)

            # Analytics Overview sheet
            overview_data = {
                'Metric': ['Total Applications', 'High Suitability', 'Medium Suitability',
                          'Low Suitability', 'Not Suitable', 'Average Score'],
                'Value': [
                    analytics['total_applications'],
                    analytics['overview']['high_suitability'],
                    analytics['overview']['medium_suitability'],
                    analytics['overview']['low_suitability'],
                    analytics['overview']['not_suitable'],
                    analytics['overview']['average_score']
                ]
            }
            pd.DataFrame(overview_data).to_excel(writer, sheet_name='Analytics Overview', index=False)

            # Daily Trends sheet
            if analytics['trends']:
                trends_df = pd.DataFrame(analytics['trends'])
                trends_df.to_excel(writer, sheet_name='Daily Trends', index=False)

            # Skills Analysis sheet
            if analytics['skills_analysis']:
                skills_data = []
                for skill, count in analytics['skills_analysis'].get('most_matched_skills', {}).items():
                    skills_data.append({'Skill': skill, 'Count': count, 'Type': 'Matched'})
                for skill, count in analytics['skills_analysis'].get('most_missing_skills', {}).items():
                    skills_data.append({'Skill': skill, 'Count': count, 'Type': 'Missing'})

                if skills_data:
                    pd.DataFrame(skills_data).to_excel(writer, sheet_name='Skills Analysis', index=False)

            # Company Analysis sheet
            if analytics['company_analysis']:
                company_data = []
                for company, count in analytics['company_analysis'].get('top_companies', {}).items():
                    company_data.append({'Company': company, 'Application Count': count})

                if company_data:
                    pd.DataFrame(company_data).to_excel(writer, sheet_name='Company Analysis', index=False)

            # Performance Metrics sheet
            if analytics['performance_metrics']:
                perf_data = []
                for metric, value in analytics['performance_metrics'].items():
                    perf_data.append({'Metric': metric, 'Value': value})
                pd.DataFrame(perf_data).to_excel(writer, sheet_name='Performance Metrics', index=False)

        output.seek(0)
        excel_data = base64.b64encode(output.getvalue()).decode()

        return jsonify({
            'excel_data': excel_data,
            'filename': f'complete_resume_analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/candidate-report/<int:application_id>')
def get_candidate_report(application_id):
    """Get detailed candidate report"""
    try:
        report = export_service.create_candidate_report(application_id)
        if report:
            return jsonify(report)
        else:
            return jsonify({'error': 'Application not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Notification Endpoints
@app.route('/api/notifications/send-analysis-complete', methods=['POST'])
def send_analysis_complete_notification():
    """Send analysis complete notification"""
    try:
        data = request.get_json()
        candidate_email = data.get('candidate_email')
        candidate_name = data.get('candidate_name')
        job_title = data.get('job_title')
        score = data.get('score')
        verdict = data.get('verdict')

        if not all([candidate_email, candidate_name, job_title, score, verdict]):
            return jsonify({'error': 'Missing required fields'}), 400

        success = notification_service.send_analysis_complete_notification(
            candidate_email, candidate_name, job_title, score, verdict
        )

        if success:
            return jsonify({'message': 'Notification sent successfully'})
        else:
            return jsonify({'error': 'Failed to send notification'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/send-weekly-summary', methods=['POST'])
def send_weekly_summary():
    """Send weekly summary to placement team"""
    try:
        data = request.get_json()
        placement_email = data.get('placement_email')

        if not placement_email:
            return jsonify({'error': 'Placement email required'}), 400

        # Get weekly analytics
        analytics = analytics_service.generate_weekly_report()
        summary_data = {
            'total_applications': analytics['total_applications'],
            'high_suitability': analytics['overview']['high_suitability'],
            'medium_suitability': analytics['overview']['medium_suitability'],
            'low_suitability': analytics['overview']['low_suitability']
        }

        success = notification_service.send_weekly_summary(placement_email, summary_data)

        if success:
            return jsonify({'message': 'Weekly summary sent successfully'})
        else:
            return jsonify({'error': 'Failed to send weekly summary'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Real-time Updates Endpoint
@app.route('/api/updates/recent')
def get_recent_updates():
    """Get recent updates for real-time dashboard"""
    try:
        # Get recent applications (last 24 hours)
        recent_applications = db.get_analysis_results(limit=50)

        # Filter for recent ones (last 24 hours)
        from datetime import datetime, timedelta
        cutoff_time = datetime.now() - timedelta(hours=24)

        recent = []
        for app in recent_applications:
            if app.created_at and app.created_at >= cutoff_time:
                resume = db.get_resume(app.resume_id) if app.resume_id else None
                jd = db.get_job_description(app.job_description_id) if app.job_description_id else None

                recent.append({
                    'id': app.id,
                    'candidate_name': resume.contact_info.get('name', 'Unknown') if resume and resume.contact_info else 'Unknown',
                    'job_title': jd.title if jd else 'Unknown',
                    'company': jd.company if jd else 'Unknown',
                    'score': app.relevance_score,
                    'verdict': app.verdict,
                    'created_at': app.created_at.isoformat() if app.created_at else ''
                })

        return jsonify({
            'recent_applications': recent,
            'count': len(recent),
            'last_updated': datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Batch Analytics Endpoints
@app.route('/api/analytics/batch')
def get_batch_analytics():
    """Get batch processing analytics"""
    try:
        days = request.args.get('days', 7, type=int)
        analytics = analytics_service.get_batch_processing_analytics(days)
        return jsonify(analytics)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/system-performance')
def get_system_performance():
    """Get system performance metrics"""
    try:
        metrics = analytics_service.get_system_performance_metrics()
        return jsonify(metrics)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Batch Processing Endpoints
@app.route('/api/batch-upload', methods=['POST'])
def batch_upload():
    """Upload and process multiple resumes in batch"""
    try:
        # Check if files are provided
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400

        files = request.files.getlist('files')
        if not files or files[0].filename == '':
            return jsonify({'error': 'No files selected'}), 400

        # Get job description parameters
        jd_text = request.form.get('job_description', '')
        job_title = request.form.get('job_title', 'Batch Processing Job')
        company = request.form.get('company', 'Unknown Company')
        job_description_id = request.form.get('job_description_id', None)

        # Validate job description
        if not jd_text.strip() and not job_description_id:
            return jsonify({'error': 'Job description is required (either text or existing ID)'}), 400

        # Process batch upload
        result = batch_service.process_batch_upload(
            files=files,
            job_description_id=job_description_id,
            job_title=job_title,
            company=company,
            jd_text=jd_text,
            skills_db=get_skills_db()
        )

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': f'Batch upload failed: {str(e)}'}), 500

@app.route('/api/batch-status/<batch_id>')
def get_batch_status(batch_id):
    """Get status of a batch processing job"""
    try:
        status = batch_service.get_batch_status(batch_id)
        if status:
            return jsonify(status)
        else:
            return jsonify({'error': 'Batch not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/batch-results/<batch_id>')
def get_batch_results(batch_id):
    """Get detailed results of a completed batch"""
    try:
        results = batch_service.get_batch_results(batch_id)
        if results:
            return jsonify(results)
        else:
            return jsonify({'error': 'Batch not found or not completed'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/batch-cancel/<batch_id>', methods=['POST'])
def cancel_batch(batch_id):
    """Cancel a queued batch processing job"""
    try:
        success = batch_service.cancel_batch(batch_id)
        if success:
            return jsonify({'message': 'Batch cancelled successfully'})
        else:
            return jsonify({'error': 'Batch not found or cannot be cancelled'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/batch-queue-status')
def get_queue_status():
    """Get overall batch processing queue status"""
    try:
        status = batch_service.get_queue_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/batch-cleanup', methods=['POST'])
def cleanup_old_batches():
    """Clean up old completed/failed batches"""
    try:
        hours = request.args.get('hours', 24, type=int)
        cleaned_count = batch_service.cleanup_old_batches(hours)
        return jsonify({
            'message': f'Cleaned up {cleaned_count} old batches',
            'cleaned_count': cleaned_count
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/batch-progress')
def get_batch_progress():
    """Get progress of all active batches"""
    try:
        batches = progress_tracker.get_all_batches()
        return jsonify({
            'batches': batches,
            'active_count': len(progress_tracker.get_active_batches())
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
