"""
Rate limiting module for property scrapers.

Implements intelligent rate limiting with:
- Per-platform configuration
- Jitter to avoid detection patterns
- Exponential backoff for errors
- Circuit breaker for failing platforms
"""

import asyncio
import random
import time
from dataclasses import dataclass, field
from typing import Dict, Optional, Callable, Any
from enum import Enum
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

@dataclass
class RateLimitConfig:
    """
    Rate limit configuration for scraping.

    Attributes:
        base_delay_search: Base delay between search requests (seconds)
        base_delay_detail: Base delay between detail requests (seconds)
        jitter_factor: Random jitter factor (±percentage, e.g., 0.2 = ±20%)
        backoff_base: Base delay for exponential backoff (seconds)
        backoff_max: Maximum backoff delay (seconds)
        backoff_multiplier: Multiplier for exponential backoff
        max_pages_per_session: Maximum pages before cooling down
        cooldown_after_session: Cooldown time after session (seconds)
    """
    base_delay_search: float = 3.0
    base_delay_detail: float = 5.0
    jitter_factor: float = 0.2
    backoff_base: float = 60.0
    backoff_max: float = 3600.0
    backoff_multiplier: float = 2.0
    max_pages_per_session: int = 100
    cooldown_after_session: float = 300.0

    # Platform-specific overrides
    platform_configs: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "591": {"base_delay_search": 3.0, "base_delay_detail": 5.0},
        "rakuya": {"base_delay_search": 4.0, "base_delay_detail": 6.0},
        "leju": {"base_delay_search": 3.5, "base_delay_detail": 5.5},
        "houseprice": {"base_delay_search": 2.0, "base_delay_detail": 4.0},
        "housefun": {"base_delay_search": 5.0, "base_delay_detail": 8.0},
    })


# =============================================================================
# Rate Limiter Implementation
# =============================================================================

class RateLimiter:
    """
    Synchronous rate limiter with per-platform tracking.

    Features:
    - Platform-specific delays
    - Jitter to randomize request timing
    - Exponential backoff on errors
    - Request counting per session
    """

    def __init__(self, config: Optional[RateLimitConfig] = None):
        """
        Initialize the rate limiter.

        Args:
            config: Rate limit configuration (uses defaults if None)
        """
        self.config = config or RateLimitConfig()
        self._last_request_time: Dict[str, float] = {}
        self._consecutive_errors: Dict[str, int] = {}
        self._request_counts: Dict[str, int] = {}

    def wait(self, platform: str, request_type: str = "search") -> float:
        """
        Wait before making a request to the specified platform.

        This is a blocking call that sleeps for the appropriate delay.

        Args:
            platform: Platform identifier (e.g., "591", "rakuya")
            request_type: Type of request ("search" or "detail")

        Returns:
            Actual delay in seconds
        """
        delay = self._calculate_delay(platform, request_type)

        # Calculate actual wait time based on last request
        last_time = self._last_request_time.get(platform, 0)
        elapsed = time.time() - last_time

        if elapsed < delay:
            actual_wait = delay - elapsed
            time.sleep(actual_wait)
        else:
            actual_wait = 0

        # Update tracking
        self._last_request_time[platform] = time.time()
        self._request_counts[platform] = self._request_counts.get(platform, 0) + 1

        return actual_wait

    def _calculate_delay(self, platform: str, request_type: str) -> float:
        """Calculate delay with jitter and backoff."""
        # Get base delay for platform
        platform_config = self.config.platform_configs.get(platform, {})
        if request_type == "search":
            base_delay = platform_config.get(
                "base_delay_search",
                self.config.base_delay_search
            )
        else:
            base_delay = platform_config.get(
                "base_delay_detail",
                self.config.base_delay_detail
            )

        # Apply exponential backoff for errors
        errors = self._consecutive_errors.get(platform, 0)
        if errors > 0:
            backoff = min(
                self.config.backoff_base * (self.config.backoff_multiplier ** errors),
                self.config.backoff_max
            )
            delay = backoff
        else:
            delay = base_delay

        # Add jitter
        jitter = delay * self.config.jitter_factor
        delay += random.uniform(-jitter, jitter)

        return max(0, delay)

    def record_success(self, platform: str) -> None:
        """Record a successful request, resetting error count."""
        self._consecutive_errors[platform] = 0

    def record_error(self, platform: str) -> None:
        """Record a failed request, incrementing error count."""
        self._consecutive_errors[platform] = self._consecutive_errors.get(platform, 0) + 1
        logger.warning(
            f"Error recorded for {platform}, "
            f"consecutive errors: {self._consecutive_errors[platform]}"
        )

    def get_request_count(self, platform: str) -> int:
        """Get the number of requests made to a platform."""
        return self._request_counts.get(platform, 0)

    def reset_session(self, platform: str) -> None:
        """Reset session state for a platform."""
        self._request_counts[platform] = 0
        self._consecutive_errors[platform] = 0

    def needs_cooldown(self, platform: str) -> bool:
        """Check if platform needs a session cooldown."""
        return self._request_counts.get(platform, 0) >= self.config.max_pages_per_session


class AsyncRateLimiter:
    """
    Async-aware rate limiter with per-platform tracking.

    Thread-safe implementation using asyncio locks.
    """

    def __init__(self, config: Optional[RateLimitConfig] = None):
        """
        Initialize the async rate limiter.

        Args:
            config: Rate limit configuration (uses defaults if None)
        """
        self.config = config or RateLimitConfig()
        self._last_request_time: Dict[str, float] = {}
        self._consecutive_errors: Dict[str, int] = {}
        self._request_counts: Dict[str, int] = {}
        self._locks: Dict[str, asyncio.Lock] = {}

    def _get_lock(self, platform: str) -> asyncio.Lock:
        """Get or create a lock for the platform."""
        if platform not in self._locks:
            self._locks[platform] = asyncio.Lock()
        return self._locks[platform]

    async def wait(self, platform: str, request_type: str = "search") -> float:
        """
        Wait before making a request (async version).

        Args:
            platform: Platform identifier
            request_type: Type of request ("search" or "detail")

        Returns:
            Actual delay in seconds
        """
        async with self._get_lock(platform):
            delay = self._calculate_delay(platform, request_type)

            # Calculate actual wait time
            last_time = self._last_request_time.get(platform, 0)
            elapsed = time.time() - last_time

            if elapsed < delay:
                actual_wait = delay - elapsed
                await asyncio.sleep(actual_wait)
            else:
                actual_wait = 0

            # Update tracking
            self._last_request_time[platform] = time.time()
            self._request_counts[platform] = self._request_counts.get(platform, 0) + 1

            return actual_wait

    def _calculate_delay(self, platform: str, request_type: str) -> float:
        """Calculate delay with jitter and backoff."""
        platform_config = self.config.platform_configs.get(platform, {})
        if request_type == "search":
            base_delay = platform_config.get(
                "base_delay_search",
                self.config.base_delay_search
            )
        else:
            base_delay = platform_config.get(
                "base_delay_detail",
                self.config.base_delay_detail
            )

        # Apply exponential backoff
        errors = self._consecutive_errors.get(platform, 0)
        if errors > 0:
            backoff = min(
                self.config.backoff_base * (self.config.backoff_multiplier ** errors),
                self.config.backoff_max
            )
            delay = backoff
        else:
            delay = base_delay

        # Add jitter
        jitter = delay * self.config.jitter_factor
        delay += random.uniform(-jitter, jitter)

        return max(0, delay)

    def record_success(self, platform: str) -> None:
        """Record successful request."""
        self._consecutive_errors[platform] = 0

    def record_error(self, platform: str) -> None:
        """Record failed request."""
        self._consecutive_errors[platform] = self._consecutive_errors.get(platform, 0) + 1


# =============================================================================
# Circuit Breaker
# =============================================================================

class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing recovery


class CircuitBreaker:
    """
    Circuit breaker pattern to prevent hammering failing platforms.

    States:
    - CLOSED: Normal operation, requests allowed
    - OPEN: Platform failing, requests rejected
    - HALF_OPEN: Testing if platform recovered
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 300.0,
        half_open_max: int = 3
    ):
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Failures before opening circuit
            recovery_timeout: Seconds before attempting recovery
            half_open_max: Max requests in half-open state
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max = half_open_max

        self._state = CircuitState.CLOSED
        self._failures = 0
        self._last_failure_time: Optional[float] = None
        self._half_open_count = 0

    @property
    def state(self) -> CircuitState:
        """Get current circuit state."""
        # Check for automatic recovery attempt
        if self._state == CircuitState.OPEN:
            if self._last_failure_time and \
               time.time() - self._last_failure_time > self.recovery_timeout:
                self._state = CircuitState.HALF_OPEN
                self._half_open_count = 0
        return self._state

    def can_proceed(self) -> bool:
        """
        Check if a request can proceed.

        Returns:
            True if request is allowed, False otherwise
        """
        state = self.state
        if state == CircuitState.CLOSED:
            return True
        if state == CircuitState.HALF_OPEN:
            if self._half_open_count < self.half_open_max:
                self._half_open_count += 1
                return True
            return False
        return False  # OPEN

    def record_success(self) -> None:
        """Record successful request."""
        self._failures = 0
        self._state = CircuitState.CLOSED
        self._half_open_count = 0

    def record_failure(self) -> None:
        """Record failed request."""
        self._failures += 1
        self._last_failure_time = time.time()

        if self._failures >= self.failure_threshold:
            self._state = CircuitState.OPEN
            logger.warning(
                f"Circuit breaker opened after {self._failures} failures"
            )

    def reset(self) -> None:
        """Reset circuit breaker to closed state."""
        self._state = CircuitState.CLOSED
        self._failures = 0
        self._last_failure_time = None
        self._half_open_count = 0


# =============================================================================
# Retry Strategy
# =============================================================================

class RetryStrategy:
    """
    Exponential backoff retry strategy with jitter.

    Provides a decorator and context manager for retrying operations.
    """

    def __init__(
        self,
        max_retries: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        jitter_factor: float = 0.2,
        retryable_exceptions: tuple = (Exception,)
    ):
        """
        Initialize retry strategy.

        Args:
            max_retries: Maximum number of retry attempts
            base_delay: Initial delay before first retry
            max_delay: Maximum delay between retries
            jitter_factor: Random jitter factor
            retryable_exceptions: Tuple of exceptions to retry
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter_factor = jitter_factor
        self.retryable_exceptions = retryable_exceptions

    def get_delay(self, attempt: int) -> float:
        """
        Calculate delay for a retry attempt.

        Args:
            attempt: Attempt number (0-indexed)

        Returns:
            Delay in seconds
        """
        delay = min(self.base_delay * (2 ** attempt), self.max_delay)
        jitter = delay * self.jitter_factor * random.uniform(-1, 1)
        return max(0, delay + jitter)

    def execute(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function with retry logic.

        Args:
            func: Function to execute
            *args: Positional arguments for func
            **kwargs: Keyword arguments for func

        Returns:
            Result of func

        Raises:
            Last exception if all retries fail
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                return func(*args, **kwargs)
            except self.retryable_exceptions as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    delay = self.get_delay(attempt)
                    logger.warning(
                        f"Retry {attempt + 1}/{self.max_retries} after {delay:.2f}s: {e}"
                    )
                    time.sleep(delay)

        raise last_error

    async def execute_async(
        self,
        func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute async function with retry logic.

        Args:
            func: Async function to execute
            *args: Positional arguments for func
            **kwargs: Keyword arguments for func

        Returns:
            Result of func
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                return await func(*args, **kwargs)
            except self.retryable_exceptions as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    delay = self.get_delay(attempt)
                    logger.warning(
                        f"Retry {attempt + 1}/{self.max_retries} after {delay:.2f}s: {e}"
                    )
                    await asyncio.sleep(delay)

        raise last_error
