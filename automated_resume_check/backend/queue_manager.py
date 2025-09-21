# queue_manager.py
from typing import Dict, Any
import threading
import time

class QueueManager:
    def __init__(self, max_workers: int = 4, memory_limit_mb: int = 512):
        self.max_workers = max_workers
        self.memory_limit_mb = memory_limit_mb
        self.processing_batches = 0
        self.queued_batches = 0
        self.completed_batches = 0
        self.failed_batches = 0
        self.lock = threading.Lock()

    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status"""
        with self.lock:
            return {
                'processing_batches': self.processing_batches,
                'queued_batches': self.queued_batches,
                'completed_batches': self.completed_batches,
                'failed_batches': self.failed_batches,
                'max_workers': self.max_workers,
                'available_slots': max(0, self.max_workers - self.processing_batches)
            }

    def can_process_batch(self) -> bool:
        """Check if a new batch can be processed"""
        with self.lock:
            return self.processing_batches < self.max_workers

    def start_batch(self):
        """Mark a batch as started"""
        with self.lock:
            if self.processing_batches < self.max_workers:
                self.processing_batches += 1
                self.queued_batches = max(0, self.queued_batches - 1)
                return True
            return False

    def complete_batch(self, success: bool = True):
        """Mark a batch as completed"""
        with self.lock:
            self.processing_batches = max(0, self.processing_batches - 1)
            if success:
                self.completed_batches += 1
            else:
                self.failed_batches += 1

    def queue_batch(self):
        """Add a batch to queue"""
        with self.lock:
            self.queued_batches += 1

    def dequeue_batch(self):
        """Remove a batch from queue"""
        with self.lock:
            self.queued_batches = max(0, self.queued_batches - 1)

# Global queue manager instance
queue_manager = QueueManager()
