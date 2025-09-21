# batch_service.py
import os
import uuid
from typing import List, Dict, Any
import sys
from datetime import datetime, timedelta

# Add parent directory to path to import backend modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import Resume, JobDescription, AnalysisResult
from database import db
from .resume_service import resume_service
from .jd_service import jd_service
from .evaluation_service import evaluation_service

class BatchService:
    def __init__(self):
        self.db = db
        self.active_batches = {}

    def process_batch_upload(self, files: List, job_description_id: str = None,
                           job_title: str = "", company: str = "",
                           jd_text: str = "", skills_db: List[str] = None) -> Dict[str, Any]:
        """Process multiple resumes in batch"""

        if not skills_db:
            skills_db = []

        batch_id = str(uuid.uuid4())
        batch_info = {
            'batch_id': batch_id,
            'status': 'processing',
            'total_files': len(files),
            'processed_files': 0,
            'successful_analyses': 0,
            'failed_analyses': 0,
            'results': [],
            'created_at': datetime.now(),
            'job_description': None,
            'errors': []
        }

        self.active_batches[batch_id] = batch_info

        try:
            # Process job description if provided
            if jd_text or job_description_id:
                if job_description_id:
                    job_description = self.db.get_job_description(int(job_description_id))
                else:
                    job_description = jd_service.process_job_description(
                        job_title, company, jd_text, skills_db
                    )
                batch_info['job_description'] = job_description
            else:
                # Create a default job description
                job_description = jd_service.process_job_description(
                    "Batch Processing Job", "Unknown Company",
                    "Please review the candidate's qualifications for general fit.",
                    skills_db
                )
                batch_info['job_description'] = job_description

            # Process each file
            for file in files:
                try:
                    if file.filename == '':
                        continue

                    # Save uploaded file temporarily
                    filename = file.filename
                    filepath = os.path.join('uploads', filename)
                    os.makedirs('uploads', exist_ok=True)
                    file.save(filepath)

                    # Process resume
                    resume = resume_service.process_resume_file(filepath, skills_db)

                    # Evaluate match
                    result = evaluation_service.evaluate_resume_match(resume, job_description)

                    # Store result
                    batch_info['results'].append({
                        'filename': filename,
                        'resume_id': resume.id,
                        'result_id': result.id,
                        'score': result.relevance_score,
                        'verdict': result.verdict,
                        'matched_skills': result.matched_skills,
                        'missing_skills': result.missing_skills
                    })

                    batch_info['processed_files'] += 1
                    batch_info['successful_analyses'] += 1

                    # Clean up uploaded file
                    if os.path.exists(filepath):
                        os.remove(filepath)

                except Exception as e:
                    batch_info['processed_files'] += 1
                    batch_info['failed_analyses'] += 1
                    batch_info['errors'].append(f"Error processing {file.filename}: {str(e)}")

                    # Clean up uploaded file on error
                    if 'filepath' in locals() and os.path.exists(filepath):
                        os.remove(filepath)

            # Update batch status
            batch_info['status'] = 'completed'
            batch_info['completed_at'] = datetime.now()

            # Save batch results to database
            self._save_batch_results(batch_id, batch_info)

            return {
                'batch_id': batch_id,
                'status': 'completed',
                'message': f'Successfully processed {batch_info["successful_analyses"]} out of {batch_info["total_files"]} files',
                'total_files': batch_info['total_files'],
                'successful_analyses': batch_info['successful_analyses'],
                'failed_analyses': batch_info['failed_analyses'],
                'results': batch_info['results']
            }

        except Exception as e:
            batch_info['status'] = 'failed'
            batch_info['error'] = str(e)
            batch_info['completed_at'] = datetime.now()

            return {
                'batch_id': batch_id,
                'status': 'failed',
                'error': str(e)
            }

    def get_batch_status(self, batch_id: str) -> Dict[str, Any]:
        """Get status of a batch processing job"""
        if batch_id in self.active_batches:
            return self.active_batches[batch_id]

        # Try to get from database
        try:
            return self._get_batch_from_db(batch_id)
        except:
            return None

    def get_batch_results(self, batch_id: str) -> Dict[str, Any]:
        """Get detailed results of a completed batch"""
        batch_info = self.get_batch_status(batch_id)
        if not batch_info:
            return None

        if batch_info.get('status') != 'completed':
            return {
                'batch_id': batch_id,
                'status': batch_info.get('status', 'unknown'),
                'message': 'Batch processing not yet completed'
            }

        return batch_info

    def cancel_batch(self, batch_id: str) -> bool:
        """Cancel a queued batch processing job"""
        if batch_id in self.active_batches:
            self.active_batches[batch_id]['status'] = 'cancelled'
            self.active_batches[batch_id]['cancelled_at'] = datetime.now()
            return True
        return False

    def get_queue_status(self) -> Dict[str, Any]:
        """Get overall batch processing queue status"""
        active_batches = len([b for b in self.active_batches.values()
                             if b.get('status') in ['processing', 'queued']])
        completed_batches = len([b for b in self.active_batches.values()
                                if b.get('status') == 'completed'])
        failed_batches = len([b for b in self.active_batches.values()
                            if b.get('status') == 'failed'])

        return {
            'active_batches': active_batches,
            'completed_batches': completed_batches,
            'failed_batches': failed_batches,
            'total_batches': len(self.active_batches)
        }

    def cleanup_old_batches(self, hours: int = 24) -> int:
        """Clean up old completed/failed batches"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        cleaned_count = 0

        for batch_id, batch_info in list(self.active_batches.items()):
            completed_at = batch_info.get('completed_at')
            if completed_at and completed_at < cutoff_time:
                del self.active_batches[batch_id]
                cleaned_count += 1

        return cleaned_count

    def _save_batch_results(self, batch_id: str, batch_info: Dict[str, Any]):
        """Save batch results to database"""
        try:
            # This would typically save to a batch_results table
            # For now, we'll just store it in memory
            pass
        except Exception as e:
            print(f"Error saving batch results: {e}")

    def _get_batch_from_db(self, batch_id: str) -> Dict[str, Any]:
        """Get batch information from database"""
        # This would typically retrieve from a batch_results table
        # For now, return None if not in memory
        return None

# Global service instance
batch_service = BatchService()
