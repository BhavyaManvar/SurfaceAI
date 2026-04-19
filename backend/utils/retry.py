"""
Retry Utility
Provides retry logic with exponential backoff and jitter for HTTP requests
"""

import asyncio
import random
from typing import Callable, TypeVar, Optional, List, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from functools import wraps
import httpx


T = TypeVar('T')


class RetryReason(Enum):
    """Reasons for retry attempts"""
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"
    SERVER_ERROR = "server_error"
    CONNECTION_ERROR = "connection_error"
    TLS_ERROR = "tls_error"
    SUCCESS = "success"
    MAX_RETRIES_EXCEEDED = "max_retries_exceeded"


@dataclass
class RetryConfig:
    """Configuration for retry behavior"""
    max_retries: int = 3
    base_delays: Tuple[float, ...] = (0.5, 1.5, 3.0)  # Delay for each retry attempt
    max_jitter: float = 0.3  # Maximum random jitter to add
    timeout_retries: int = 2  # Additional retries specifically for timeouts
    
    # Status codes that trigger a retry
    retry_status_codes: frozenset = field(default_factory=lambda: frozenset({429, 500, 502, 503, 504}))
    
    # Status codes that should NOT be retried (final failures)
    no_retry_status_codes: frozenset = field(default_factory=lambda: frozenset({400, 404, 410}))

    def get_delay(self, attempt: int) -> float:
        """
        Get delay for a specific retry attempt with jitter.
        
        Args:
            attempt: Retry attempt number (0-indexed)
            
        Returns:
            Delay in seconds with jitter applied
        """
        if attempt >= len(self.base_delays):
            base_delay = self.base_delays[-1]
        else:
            base_delay = self.base_delays[attempt]
        
        jitter = random.uniform(0, self.max_jitter)
        return base_delay + jitter


@dataclass
class RetryResult:
    """Result of a retry operation"""
    success: bool
    result: Any = None
    attempts: int = 0
    reason: RetryReason = RetryReason.SUCCESS
    errors: List[str] = field(default_factory=list)
    total_delay: float = 0.0

    def add_error(self, error: str):
        """Add an error to the error list"""
        self.errors.append(error)


class RetryExecutor:
    """
    Executes async functions with retry logic.
    Implements exponential backoff with jitter.
    """

    def __init__(self, config: Optional[RetryConfig] = None):
        """
        Initialize retry executor.
        
        Args:
            config: Retry configuration (uses defaults if not provided)
        """
        self.config = config or RetryConfig()

    async def execute(
        self,
        func: Callable[..., Any],
        *args,
        **kwargs
    ) -> RetryResult:
        """
        Execute a function with retry logic.
        
        Args:
            func: Async function to execute
            *args: Positional arguments for the function
            **kwargs: Keyword arguments for the function
            
        Returns:
            RetryResult with outcome details
        """
        result = RetryResult(success=False, attempts=0)
        total_attempts = self.config.max_retries + 1
        
        for attempt in range(total_attempts):
            result.attempts = attempt + 1
            
            try:
                outcome = await func(*args, **kwargs)
                result.success = True
                result.result = outcome
                result.reason = RetryReason.SUCCESS
                return result
                
            except httpx.TimeoutException as e:
                result.add_error(f"Attempt {attempt + 1}: Timeout - {str(e)}")
                
                # Check if we have timeout-specific retries left
                if attempt < self.config.timeout_retries:
                    delay = self.config.get_delay(attempt)
                    result.total_delay += delay
                    await asyncio.sleep(delay)
                    continue
                else:
                    result.reason = RetryReason.TIMEOUT
                    break
                    
            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code
                result.add_error(f"Attempt {attempt + 1}: HTTP {status_code}")
                
                # Check if this status code should trigger a retry
                if status_code in self.config.retry_status_codes:
                    if status_code == 429:
                        result.reason = RetryReason.RATE_LIMITED
                        # For rate limiting, use longer delay
                        delay = self.config.get_delay(attempt) * 2
                    else:
                        result.reason = RetryReason.SERVER_ERROR
                        delay = self.config.get_delay(attempt)
                    
                    if attempt < total_attempts - 1:
                        result.total_delay += delay
                        await asyncio.sleep(delay)
                        continue
                    break
                    
                elif status_code in self.config.no_retry_status_codes:
                    # Don't retry these
                    break
                else:
                    # Unknown status, don't retry
                    break
                    
            except httpx.ConnectError as e:
                result.add_error(f"Attempt {attempt + 1}: Connection error - {str(e)}")
                result.reason = RetryReason.CONNECTION_ERROR
                
                if attempt < total_attempts - 1:
                    delay = self.config.get_delay(attempt)
                    result.total_delay += delay
                    await asyncio.sleep(delay)
                    continue
                break
                
            except Exception as e:
                # Catch SSL/TLS errors
                error_str = str(e).lower()
                if 'ssl' in error_str or 'tls' in error_str or 'certificate' in error_str:
                    result.add_error(f"Attempt {attempt + 1}: TLS error - {str(e)}")
                    result.reason = RetryReason.TLS_ERROR
                else:
                    result.add_error(f"Attempt {attempt + 1}: Unknown error - {str(e)}")
                
                if attempt < total_attempts - 1:
                    delay = self.config.get_delay(attempt)
                    result.total_delay += delay
                    await asyncio.sleep(delay)
                    continue
                break
        
        if not result.success:
            result.reason = RetryReason.MAX_RETRIES_EXCEEDED
        
        return result


async def with_retry(
    func: Callable[..., Any],
    config: Optional[RetryConfig] = None,
    *args,
    **kwargs
) -> RetryResult:
    """
    Convenience function to execute with retry.
    
    Args:
        func: Async function to execute
        config: Optional retry configuration
        *args: Positional arguments
        **kwargs: Keyword arguments
        
    Returns:
        RetryResult with outcome
    """
    executor = RetryExecutor(config)
    return await executor.execute(func, *args, **kwargs)


def retry_decorator(config: Optional[RetryConfig] = None):
    """
    Decorator to add retry logic to async functions.
    
    Args:
        config: Optional retry configuration
        
    Returns:
        Decorated function
    """
    def decorator(func: Callable[..., Any]):
        @wraps(func)
        async def wrapper(*args, **kwargs) -> RetryResult:
            return await with_retry(func, config, *args, **kwargs)
        return wrapper
    return decorator


class AdaptiveConcurrencyController:
    """
    Controller for adaptive concurrency based on error rates.
    Reduces concurrency when errors increase, increases when stable.
    """

    def __init__(
        self,
        initial_concurrency: int = 80,
        min_concurrency: int = 10,
        max_concurrency: int = 100,
        error_threshold: float = 0.15,  # 15% error rate triggers reduction
        success_threshold: float = 0.95,  # 95% success rate for increase
        window_size: int = 100,  # Number of requests to consider
        adjustment_factor: float = 0.5,  # How much to adjust by
    ):
        """
        Initialize adaptive concurrency controller.
        
        Args:
            initial_concurrency: Starting concurrency level
            min_concurrency: Minimum allowed concurrency
            max_concurrency: Maximum allowed concurrency
            error_threshold: Error rate that triggers reduction
            success_threshold: Success rate needed to increase
            window_size: Rolling window size for calculations
            adjustment_factor: Factor for concurrency adjustments
        """
        self.current_concurrency = initial_concurrency
        self.min_concurrency = min_concurrency
        self.max_concurrency = max_concurrency
        self.error_threshold = error_threshold
        self.success_threshold = success_threshold
        self.window_size = window_size
        self.adjustment_factor = adjustment_factor
        
        self._results: List[bool] = []  # True = success, False = error
        self._lock = asyncio.Lock()
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._update_semaphore()

    def _update_semaphore(self):
        """Update the semaphore with current concurrency"""
        self._semaphore = asyncio.Semaphore(self.current_concurrency)

    @property
    def semaphore(self) -> asyncio.Semaphore:
        """Get the current semaphore"""
        return self._semaphore

    async def record_result(self, success: bool, is_rate_limited: bool = False, is_timeout: bool = False):
        """
        Record a request result and potentially adjust concurrency.
        
        Args:
            success: Whether the request was successful
            is_rate_limited: Whether a 429 was received
            is_timeout: Whether a timeout occurred
        """
        async with self._lock:
            self._results.append(success)
            
            # Keep window size bounded
            if len(self._results) > self.window_size:
                self._results.pop(0)
            
            # Rate limiting is ALWAYS handled immediately (no window check)
            if is_rate_limited:
                await self._handle_rate_limit()
                return
            
            # Only adjust based on error rate if we have enough data
            if len(self._results) >= self.window_size // 2:
                await self._maybe_adjust(is_timeout)

    async def _handle_rate_limit(self):
        """
        Handle rate limiting by immediately reducing concurrency.
        This is called regardless of window size.
        """
        new_concurrency = max(
            self.min_concurrency,
            int(self.current_concurrency * 0.5)  # Halve on rate limit
        )
        if new_concurrency != self.current_concurrency:
            self.current_concurrency = new_concurrency
            self._update_semaphore()

    async def _maybe_adjust(self, is_timeout: bool):
        """
        Potentially adjust concurrency based on recent results.
        
        Args:
            is_timeout: Whether we just got a timeout
        """
        error_rate = 1 - (sum(self._results) / len(self._results))
        
        # Reduce if error rate too high
        if error_rate > self.error_threshold:
            new_concurrency = max(
                self.min_concurrency,
                int(self.current_concurrency * (1 - self.adjustment_factor))
            )
            if new_concurrency != self.current_concurrency:
                self.current_concurrency = new_concurrency
                self._update_semaphore()
        
        # Increase if stable
        elif error_rate < (1 - self.success_threshold):
            new_concurrency = min(
                self.max_concurrency,
                int(self.current_concurrency * (1 + self.adjustment_factor * 0.5))
            )
            if new_concurrency != self.current_concurrency:
                self.current_concurrency = new_concurrency
                self._update_semaphore()

    def get_stats(self) -> dict:
        """Get current controller statistics"""
        if not self._results:
            success_rate = 0.0
        else:
            success_rate = sum(self._results) / len(self._results)
        
        return {
            "current_concurrency": self.current_concurrency,
            "success_rate": round(success_rate, 3),
            "samples": len(self._results),
            "min_concurrency": self.min_concurrency,
            "max_concurrency": self.max_concurrency
        }

    def reset(self):
        """Reset the controller to initial state"""
        self._results.clear()


# Default configurations
DEFAULT_RETRY_CONFIG = RetryConfig()
CONSISTENCY_MODE_RETRY_CONFIG = RetryConfig(
    max_retries=4,
    base_delays=(0.5, 1.0, 2.0, 4.0),
    max_jitter=0.1,  # Less jitter for consistency
    timeout_retries=3,
)
