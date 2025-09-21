# progress_tracker.py
import uuid
from datetime import datetime
from typing import Dict, List, Any

class ProgressTracker:
    def __init__(self):
        self.batches = {}

    def create_batch(self, batch_info: Dict[str, Any]) -> str:
        """Create a new batch tracking entry"""
        batch_id = str(uuid.uuid4())
        batch_info.update({
            'batch_id': batch_id,
            'created_at': datetime.now().isoformat(),
            'status': 'queued'
        })
        self.batches[batch_id] = batch_info
        return batch_id

    def update_batch_status(self, batch_id: str, status: str, **kwargs):
        """Update batch status and other properties"""
        if batch_id in self.batches:
            self.batches[batch_id]['status'] = status
            self.batches[batch_id]['updated_at'] = datetime.now().isoformat()
            for key, value in kwargs.items():
                self.batches[batch_id][key] = value

    def get_batch(self, batch_id: str) -> Dict[str, Any]:
        """Get batch information"""
        return self.batches.get(batch_id)

    def get_all_batches(self) -> List[Dict[str, Any]]:
        """Get all batches"""
        return list(self.batches.values())

    def get_active_batches(self) -> List[Dict[str, Any]]:
        """Get batches that are currently processing"""
        return [batch for batch in self.batches.values()
                if batch.get('status') in ['processing', 'queued']]

    def remove_batch(self, batch_id: str):
        """Remove a batch from tracking"""
        if batch_id in self.batches:
            del self.batches[batch_id]

# Global progress tracker instance
progress_tracker = ProgressTracker()
