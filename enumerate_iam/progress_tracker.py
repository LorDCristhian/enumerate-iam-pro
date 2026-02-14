"""
Progress tracker for enumerate-iam

This module provides a simple progress tracker to monitor the enumeration process.
"""
import logging
import threading


class ProgressTracker:
    def __init__(self, total):
        self.total = total
        self.completed = 0
        self.successful = 0
        self.lock = threading.Lock()
        self.logger = logging.getLogger()
    
    def increment(self, success=False):
        with self.lock:
            self.completed += 1
            if success:
                self.successful += 1
            
            # Log progress every 50 tests
            if self.completed % 50 == 0:
                percentage = (self.completed / self.total) * 100
                self.logger.info(
                    'Progress: %d/%d (%.1f%%) - %d successful',
                    self.completed,
                    self.total,
                    percentage,
                    self.successful
                )
    
    def get_stats(self):
        with self.lock:
            return {
                'total': self.total,
                'completed': self.completed,
                'successful': self.successful,
                'percentage': (self.completed / self.total) * 100 if self.total > 0 else 0
            }
