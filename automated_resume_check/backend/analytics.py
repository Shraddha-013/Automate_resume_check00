# analytics.py
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from collections import Counter
import sqlite3
import sys
import os

# Add parent directory to path to import database
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from database import db
from progress_tracker import progress_tracker
from queue_manager import queue_manager

class AnalyticsService:
    def __init__(self):
        self.db = db
    
    def get_detailed_analytics(self, days: int = 30) -> Dict:
        """Get detailed analytics for the specified number of days"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        with sqlite3.connect(self.db.db_path) as conn:
            cursor = conn.cursor()
            
            # Get all analysis results in the date range
            cursor.execute('''
                SELECT ar.*, r.contact_info, jd.title, jd.company, jd.location
                FROM analysis_results ar
                LEFT JOIN resumes r ON ar.resume_id = r.id
                LEFT JOIN job_descriptions jd ON ar.job_description_id = jd.id
                WHERE ar.created_at >= ? AND ar.created_at <= ?
                ORDER BY ar.created_at DESC
            ''', (start_date.isoformat(), end_date.isoformat()))
            
            results = cursor.fetchall()
        
        if not results:
            return self._empty_analytics()
        
        # Process the data
        analytics = {
            'period': f"Last {days} days",
            'total_applications': len(results),
            'date_range': {
                'start': start_date.strftime('%Y-%m-%d'),
                'end': end_date.strftime('%Y-%m-%d')
            },
            'overview': self._calculate_overview_stats(results),
            'trends': self._calculate_trends(results, days),
            'skills_analysis': self._analyze_skills_trends(results),
            'company_analysis': self._analyze_company_trends(results),
            'location_analysis': self._analyze_location_trends(results),
            'performance_metrics': self._calculate_performance_metrics(results),
            'top_jobs': self._get_top_jobs(results),
            'candidate_insights': self._get_candidate_insights(results)
        }
        
        return analytics
    
    def _empty_analytics(self) -> Dict:
        """Return empty analytics structure"""
        return {
            'period': 'No data available',
            'total_applications': 0,
            'overview': {
                'high_suitability': 0,
                'medium_suitability': 0,
                'low_suitability': 0,
                'not_suitable': 0,
                'average_score': 0
            },
            'trends': [],
            'skills_analysis': {},
            'company_analysis': {},
            'location_analysis': {},
            'performance_metrics': {},
            'top_jobs': [],
            'candidate_insights': {}
        }
    
    def _calculate_overview_stats(self, results: List) -> Dict:
        """Calculate overview statistics"""
        verdicts = [row[4] for row in results]  # verdict column
        scores = [row[3] for row in results]    # relevance_score column
        
        verdict_counts = Counter(verdicts)
        avg_score = sum(scores) / len(scores) if scores else 0
        
        return {
            'high_suitability': verdict_counts.get('High Suitability', 0),
            'medium_suitability': verdict_counts.get('Medium Suitability', 0),
            'low_suitability': verdict_counts.get('Low Suitability', 0),
            'not_suitable': verdict_counts.get('Not Suitable', 0),
            'average_score': round(avg_score, 2)
        }
    
    def _calculate_trends(self, results: List, days: int) -> List[Dict]:
        """Calculate daily trends"""
        daily_data = {}
        
        for row in results:
            date = datetime.fromisoformat(row[10]).date()  # created_at column
            if date not in daily_data:
                daily_data[date] = {'total': 0, 'high': 0, 'medium': 0, 'low': 0, 'not_suitable': 0}
            
            daily_data[date]['total'] += 1
            verdict = row[4]  # verdict column
            if verdict == 'High Suitability':
                daily_data[date]['high'] += 1
            elif verdict == 'Medium Suitability':
                daily_data[date]['medium'] += 1
            elif verdict == 'Low Suitability':
                daily_data[date]['low'] += 1
            else:
                daily_data[date]['not_suitable'] += 1
        
        # Convert to list and fill missing dates
        trends = []
        start_date = datetime.now().date() - timedelta(days=days-1)
        
        for i in range(days):
            current_date = start_date + timedelta(days=i)
            data = daily_data.get(current_date, {'total': 0, 'high': 0, 'medium': 0, 'low': 0, 'not_suitable': 0})
            trends.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'total': data['total'],
                'high': data['high'],
                'medium': data['medium'],
                'low': data['low'],
                'not_suitable': data['not_suitable']
            })
        
        return trends
    
    def _analyze_skills_trends(self, results: List) -> Dict:
        """Analyze skills trends"""
        all_skills = []
        missing_skills = []
        
        for row in results:
            matched_skills = json.loads(row[5]) if row[5] else []  # matched_skills column
            missing_skills_list = json.loads(row[6]) if row[6] else []  # missing_skills column
            
            all_skills.extend(matched_skills)
            missing_skills.extend(missing_skills_list)
        
        return {
            'most_matched_skills': dict(Counter(all_skills).most_common(10)),
            'most_missing_skills': dict(Counter(missing_skills).most_common(10)),
            'total_unique_skills': len(set(all_skills))
        }
    
    def _analyze_company_trends(self, results: List) -> Dict:
        """Analyze company trends"""
        companies = [row[13] for row in results if row[13]]  # company column
        company_counts = Counter(companies)
        
        return {
            'top_companies': dict(company_counts.most_common(10)),
            'total_companies': len(set(companies))
        }
    
    def _analyze_location_trends(self, results: List) -> Dict:
        """Analyze location trends"""
        locations = [row[14] for row in results if row[14]]  # location column
        location_counts = Counter(locations)
        
        return {
            'top_locations': dict(location_counts.most_common(10)),
            'total_locations': len(set(locations))
        }
    
    def _calculate_performance_metrics(self, results: List) -> Dict:
        """Calculate performance metrics"""
        scores = [row[3] for row in results]  # relevance_score column
        semantic_scores = [row[7] for row in results]  # semantic_score column
        
        if not scores:
            return {}
        
        return {
            'average_relevance_score': round(sum(scores) / len(scores), 2),
            'average_semantic_score': round(sum(semantic_scores) / len(semantic_scores), 2),
            'highest_score': max(scores),
            'lowest_score': min(scores),
            'score_distribution': {
                '90-100': len([s for s in scores if s >= 90]),
                '80-89': len([s for s in scores if 80 <= s < 90]),
                '70-79': len([s for s in scores if 70 <= s < 80]),
                '60-69': len([s for s in scores if 60 <= s < 70]),
                '50-59': len([s for s in scores if 50 <= s < 60]),
                '0-49': len([s for s in scores if s < 50])
            }
        }
    
    def _get_top_jobs(self, results: List) -> List[Dict]:
        """Get top jobs by application count"""
        job_counts = Counter()
        job_scores = {}
        
        for row in results:
            job_title = row[12] if row[12] else 'Unknown'  # title column
            score = row[3]  # relevance_score column
            
            job_counts[job_title] += 1
            if job_title not in job_scores:
                job_scores[job_title] = []
            job_scores[job_title].append(score)
        
        top_jobs = []
        for job_title, count in job_counts.most_common(10):
            scores = job_scores[job_title]
            avg_score = sum(scores) / len(scores)
            top_jobs.append({
                'job_title': job_title,
                'application_count': count,
                'average_score': round(avg_score, 2)
            })
        
        return top_jobs
    
    def _get_candidate_insights(self, results: List) -> Dict:
        """Get candidate insights"""
        contact_infos = [json.loads(row[11]) if row[11] else {} for row in results]  # contact_info column
        
        # Extract email domains
        email_domains = []
        for contact_info in contact_infos:
            email = contact_info.get('email', '')
            if email and '@' in email:
                domain = email.split('@')[1]
                email_domains.append(domain)
        
        return {
            'top_email_domains': dict(Counter(email_domains).most_common(5)),
            'candidates_with_contact_info': len([c for c in contact_infos if c.get('email')]),
            'total_unique_candidates': len(set([row[1] for row in results]))  # resume_id
        }
    
    def generate_weekly_report(self) -> Dict:
        """Generate weekly report"""
        return self.get_detailed_analytics(7)
    
    def generate_monthly_report(self) -> Dict:
        """Generate monthly report"""
        return self.get_detailed_analytics(30)
    
    def export_analytics_to_json(self, analytics: Dict, filename: str = None) -> str:
        """Export analytics to JSON file"""
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"analytics_report_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(analytics, f, indent=2, default=str)
        
        return filename

    def get_batch_processing_analytics(self, days: int = 7) -> Dict:
        """Get batch processing analytics"""
        batches = progress_tracker.get_all_batches()

        # Filter batches by date
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_batches = [
            batch for batch in batches
            if datetime.fromisoformat(batch['created_at']) >= cutoff_date
        ]

        if not recent_batches:
            return self._empty_batch_analytics()

        # Calculate batch processing statistics
        total_batches = len(recent_batches)
        completed_batches = len([b for b in recent_batches if b['status'] == 'completed'])
        failed_batches = len([b for b in recent_batches if b['status'] == 'failed'])
        processing_batches = len([b for b in recent_batches if b['status'] == 'processing'])

        # Calculate success rates
        success_rate = (completed_batches / total_batches * 100) if total_batches > 0 else 0

        # Calculate processing times
        processing_times = []
        for batch in recent_batches:
            if batch['status'] == 'completed' and 'updated_at' in batch and 'created_at' in batch:
                start_time = datetime.fromisoformat(batch['created_at'])
                end_time = datetime.fromisoformat(batch['updated_at'])
                processing_time = (end_time - start_time).total_seconds()
                processing_times.append(processing_time)

        avg_processing_time = sum(processing_times) / len(processing_times) if processing_times else 0

        # Calculate file processing statistics
        total_files = sum(batch.get('total_files', 0) for batch in recent_batches)
        processed_files = sum(batch.get('processed_files', 0) for batch in recent_batches)
        successful_files = sum(batch.get('successful_files', 0) for batch in recent_batches)
        failed_files = sum(batch.get('failed_files', 0) for batch in recent_batches)

        file_success_rate = (successful_files / total_files * 100) if total_files > 0 else 0

        # Get error analysis
        all_errors = []
        for batch in recent_batches:
            if 'errors' in batch:
                all_errors.extend(batch['errors'])

        error_counts = Counter([error.get('error', 'Unknown error')[:50] for error in all_errors])

        return {
            'period': f"Last {days} days",
            'total_batches': total_batches,
            'batch_status': {
                'completed': completed_batches,
                'failed': failed_batches,
                'processing': processing_batches,
                'queued': len([b for b in recent_batches if b['status'] == 'queued'])
            },
            'success_metrics': {
                'batch_success_rate': round(success_rate, 2),
                'file_success_rate': round(file_success_rate, 2),
                'average_processing_time_seconds': round(avg_processing_time, 2)
            },
            'file_statistics': {
                'total_files': total_files,
                'processed_files': processed_files,
                'successful_files': successful_files,
                'failed_files': failed_files
            },
            'error_analysis': {
                'total_errors': len(all_errors),
                'top_errors': dict(error_counts.most_common(5)),
                'error_rate': round((failed_files / total_files * 100), 2) if total_files > 0 else 0
            },
            'performance_trends': self._calculate_batch_performance_trends(recent_batches, days),
            'queue_status': queue_manager.get_queue_status()
        }

    def _empty_batch_analytics(self) -> Dict:
        """Return empty batch analytics structure"""
        return {
            'period': 'No batch data available',
            'total_batches': 0,
            'batch_status': {
                'completed': 0,
                'failed': 0,
                'processing': 0,
                'queued': 0
            },
            'success_metrics': {
                'batch_success_rate': 0,
                'file_success_rate': 0,
                'average_processing_time_seconds': 0
            },
            'file_statistics': {
                'total_files': 0,
                'processed_files': 0,
                'successful_files': 0,
                'failed_files': 0
            },
            'error_analysis': {
                'total_errors': 0,
                'top_errors': {},
                'error_rate': 0
            },
            'performance_trends': [],
            'queue_status': queue_manager.get_queue_status()
        }

    def _calculate_batch_performance_trends(self, batches: List[Dict], days: int) -> List[Dict]:
        """Calculate batch performance trends over time"""
        daily_stats = {}

        for batch in batches:
            date = datetime.fromisoformat(batch['created_at']).date()
            if date not in daily_stats:
                daily_stats[date] = {
                    'total_batches': 0,
                    'completed_batches': 0,
                    'total_files': 0,
                    'successful_files': 0,
                    'processing_time': 0
                }

            daily_stats[date]['total_batches'] += 1
            if batch['status'] == 'completed':
                daily_stats[date]['completed_batches'] += 1

            daily_stats[date]['total_files'] += batch.get('total_files', 0)
            daily_stats[date]['successful_files'] += batch.get('successful_files', 0)

            # Calculate processing time
            if (batch['status'] == 'completed' and
                'updated_at' in batch and 'created_at' in batch):
                start_time = datetime.fromisoformat(batch['created_at'])
                end_time = datetime.fromisoformat(batch['updated_at'])
                daily_stats[date]['processing_time'] += (end_time - start_time).total_seconds()

        # Convert to list and fill missing dates
        trends = []
        start_date = datetime.now().date() - timedelta(days=days-1)

        for i in range(days):
            current_date = start_date + timedelta(days=i)
            data = daily_stats.get(current_date, {
                'total_batches': 0,
                'completed_batches': 0,
                'total_files': 0,
                'successful_files': 0,
                'processing_time': 0
            })

            success_rate = (data['completed_batches'] / data['total_batches'] * 100) if data['total_batches'] > 0 else 0
            file_success_rate = (data['successful_files'] / data['total_files'] * 100) if data['total_files'] > 0 else 0

            trends.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'total_batches': data['total_batches'],
                'completed_batches': data['completed_batches'],
                'success_rate': round(success_rate, 2),
                'total_files': data['total_files'],
                'successful_files': data['successful_files'],
                'file_success_rate': round(file_success_rate, 2),
                'avg_processing_time': round(data['processing_time'] / data['completed_batches'], 2) if data['completed_batches'] > 0 else 0
            })

        return trends

    def get_system_performance_metrics(self) -> Dict:
        """Get system performance metrics including batch processing"""
        try:
            # Get queue status
            queue_status = queue_manager.get_queue_status()

            # Get active batches
            active_batches = progress_tracker.get_active_batches()

            # Calculate memory usage (if psutil is available)
            memory_usage = {}
            try:
                import psutil
                process = psutil.Process()
                memory_mb = process.memory_info().rss / 1024 / 1024
                memory_usage = {
                    'current_mb': round(memory_mb, 2),
                    'memory_limit_mb': queue_manager.memory_limit_mb,
                    'memory_usage_percent': round((memory_mb / queue_manager.memory_limit_mb) * 100, 2)
                }
            except ImportError:
                memory_usage = {'note': 'psutil not available for memory monitoring'}

            return {
                'timestamp': datetime.now().isoformat(),
                'queue_status': queue_status,
                'active_batches': len(active_batches),
                'memory_usage': memory_usage,
                'batch_processing_enabled': True,
                'max_workers': queue_manager.max_workers,
                'system_status': 'healthy' if queue_status['processing_batches'] < queue_manager.max_workers else 'busy'
            }

        except Exception as e:
            return {
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'system_status': 'error'
            }

# Global analytics service
analytics_service = AnalyticsService()
