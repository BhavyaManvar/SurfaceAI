"""
Progress Manager Utility
Handles concurrent scan progress tracking with thread-safe operations and cancellation support
"""

import threading
import asyncio
from typing import Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ScanProgress:
    """Data class for tracking scan progress with enhanced metrics"""
    scan_id: str
    target: str
    total_tasks: int
    completed_tasks: int
    live_found: int
    start_time: datetime
    status: str  # pending, running, completed, cancelled, failed
    error_message: Optional[str] = None
    results: list = field(default_factory=list)
    cancel_event: Optional[asyncio.Event] = None
    is_cancelled: bool = False
    
    # Enhanced metrics for consistency tracking
    resolved: int = 0
    redirects_found: int = 0
    scan_config_hash: str = ""
    scan_settings: Dict = field(default_factory=dict)
    full_results: Optional[Dict] = None

    # Scan configuration
    mode: str = "all"        # "all" | "subdomain" | "endpoint"
    size: Optional[str] = "small"  # "small" | "medium" | "large"

    @property
    def progress_percentage(self) -> float:
        """Calculate progress percentage"""
        if self.total_tasks == 0:
            return 0.0
        return round((self.completed_tasks / self.total_tasks) * 100, 2)

    @property
    def elapsed_time(self) -> float:
        """Calculate elapsed time in seconds"""
        return (datetime.now() - self.start_time).total_seconds()


class ProgressManager:
    """Thread-safe progress manager for concurrent scans"""
    
    def __init__(self):
        self._scans: Dict[str, ScanProgress] = {}
        self._lock = threading.Lock()

    def create_scan(self, scan_id: str, target: str, total_tasks: int) -> ScanProgress:
        """Create a new scan progress tracker"""
        with self._lock:
            # Create event in a safe manner (may not have event loop yet)
            try:
                cancel_event = asyncio.Event()
            except RuntimeError:
                # No event loop, will be created later if needed
                cancel_event = None
            
            scan = ScanProgress(
                scan_id=scan_id,
                target=target,
                total_tasks=total_tasks,
                completed_tasks=0,
                live_found=0,
                start_time=datetime.now(),
                status="pending",
                results=[],
                cancel_event=cancel_event,
                is_cancelled=False
            )
            self._scans[scan_id] = scan
            return scan

    def cancel_scan(self, scan_id: str) -> bool:
        """Cancel a running scan"""
        with self._lock:
            if scan_id in self._scans:
                self._scans[scan_id].is_cancelled = True
                if self._scans[scan_id].cancel_event:
                    self._scans[scan_id].cancel_event.set()
                if self._scans[scan_id].status == "running":
                    self._scans[scan_id].status = "cancelled"
                return True
            return False

    def is_cancelled(self, scan_id: str) -> bool:
        """Check if scan is cancelled"""
        with self._lock:
            if scan_id in self._scans:
                return self._scans[scan_id].is_cancelled
            return False

    def update_progress(self, scan_id: str, completed: int, live_found: int = 0):
        """Update scan progress"""
        with self._lock:
            if scan_id in self._scans:
                self._scans[scan_id].completed_tasks = completed
                self._scans[scan_id].live_found += live_found

    def increment_progress(self, scan_id: str, live_found: bool = False):
        """Increment progress by 1"""
        with self._lock:
            if scan_id in self._scans:
                self._scans[scan_id].completed_tasks += 1
                if live_found:
                    self._scans[scan_id].live_found += 1

    def set_status(self, scan_id: str, status: str, error_message: Optional[str] = None):
        """Update scan status"""
        with self._lock:
            if scan_id in self._scans:
                self._scans[scan_id].status = status
                if error_message:
                    self._scans[scan_id].error_message = error_message

    def get_progress(self, scan_id: str) -> Optional[ScanProgress]:
        """Get current progress for a scan"""
        with self._lock:
            return self._scans.get(scan_id)

    def remove_scan(self, scan_id: str):
        """Remove scan from tracking"""
        with self._lock:
            if scan_id in self._scans:
                del self._scans[scan_id]

    def get_all_scans(self) -> Dict[str, ScanProgress]:
        """Get all scans (for debugging)"""
        with self._lock:
            return self._scans.copy()


# Global progress manager instance
progress_manager = ProgressManager()
