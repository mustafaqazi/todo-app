"""
Phase 6B: Rate Limiting Middleware for FastAPI
Implements per-user rate limiting (100 requests/minute by default)
with per-endpoint overrides and X-RateLimit-* headers
"""

import time
import logging
from typing import Dict, Tuple, Optional, Callable
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)


class RateLimitConfig:
    """Configuration for rate limiting."""

    def __init__(
        self,
        default_requests_per_minute: int = 100,
        default_requests_per_hour: int = 10000,
        window_size_seconds: int = 60,
        cleanup_interval_seconds: int = 3600,
    ):
        """
        Initialize rate limit configuration.

        Args:
            default_requests_per_minute: Default requests per minute per user
            default_requests_per_hour: Default requests per hour per user
            window_size_seconds: Time window for rate limit calculation
            cleanup_interval_seconds: How often to clean old entries
        """
        self.default_requests_per_minute = default_requests_per_minute
        self.default_requests_per_hour = default_requests_per_hour
        self.window_size_seconds = window_size_seconds
        self.cleanup_interval_seconds = cleanup_interval_seconds

        # Per-endpoint overrides: {(method, path): (per_minute, per_hour)}
        self.endpoint_overrides: Dict[Tuple[str, str], Tuple[int, int]] = {}

    def add_endpoint_override(
        self,
        method: str,
        path: str,
        requests_per_minute: int,
        requests_per_hour: int,
    ) -> None:
        """
        Set rate limit override for specific endpoint.

        Args:
            method: HTTP method (GET, POST, etc.)
            path: API path (e.g., /api/tasks)
            requests_per_minute: Requests per minute limit
            requests_per_hour: Requests per hour limit
        """
        self.endpoint_overrides[(method, path)] = (
            requests_per_minute,
            requests_per_hour,
        )

    def get_endpoint_limits(
        self, method: str, path: str
    ) -> Tuple[int, int]:
        """
        Get rate limits for endpoint.

        Args:
            method: HTTP method
            path: API path

        Returns:
            Tuple of (requests_per_minute, requests_per_hour)
        """
        if (method, path) in self.endpoint_overrides:
            return self.endpoint_overrides[(method, path)]

        return self.default_requests_per_minute, self.default_requests_per_hour


class RateLimiter:
    """In-memory rate limiter for tracking requests per user/endpoint."""

    def __init__(self, config: RateLimitConfig):
        """
        Initialize rate limiter.

        Args:
            config: RateLimitConfig instance
        """
        self.config = config

        # Track requests: {user_id: [(timestamp, endpoint), ...]}
        self.requests: Dict[str, list] = defaultdict(list)

        # Track when we last cleaned up old entries
        self.last_cleanup = time.time()

    def is_allowed(
        self,
        user_id: str,
        method: str,
        path: str,
    ) -> Tuple[bool, int, int, int]:
        """
        Check if request is allowed under rate limit.

        Args:
            user_id: Unique user identifier
            method: HTTP method
            path: API path

        Returns:
            Tuple of (is_allowed, remaining, reset_in_seconds, retry_after)
        """
        # Cleanup old entries periodically
        self._cleanup_if_needed()

        # Get endpoint-specific limits
        limit_per_minute, limit_per_hour = self.config.get_endpoint_limits(
            method, path
        )

        current_time = time.time()
        endpoint_key = f"{method}:{path}"

        # Filter requests within time windows
        one_minute_ago = current_time - 60
        one_hour_ago = current_time - 3600

        user_requests = self.requests.get(user_id, [])

        # Count requests in windows
        requests_last_minute = sum(
            1
            for ts, ep in user_requests
            if ts >= one_minute_ago and ep == endpoint_key
        )
        requests_last_hour = sum(
            1
            for ts, ep in user_requests
            if ts >= one_hour_ago and ep == endpoint_key
        )

        # Check limits
        minute_exceeded = requests_last_minute >= limit_per_minute
        hour_exceeded = requests_last_hour >= limit_per_hour

        if minute_exceeded or hour_exceeded:
            # Calculate when rate limit will reset
            if minute_exceeded:
                oldest_minute = min(
                    (ts for ts, ep in user_requests if ep == endpoint_key and ts >= one_minute_ago),
                    default=current_time,
                )
                reset_in = int(60 - (current_time - oldest_minute)) + 1
                retry_after = reset_in
            else:
                oldest_hour = min(
                    (ts for ts, ep in user_requests if ep == endpoint_key and ts >= one_hour_ago),
                    default=current_time,
                )
                reset_in = int(3600 - (current_time - oldest_hour)) + 1
                retry_after = reset_in

            return False, 0, reset_in, retry_after

        # Request allowed, record it
        self.requests[user_id].append((current_time, endpoint_key))

        # Calculate remaining requests
        remaining = limit_per_minute - requests_last_minute - 1

        return True, remaining, 60, 0

    def _cleanup_if_needed(self) -> None:
        """Remove old entries that are outside any time window."""
        current_time = time.time()

        if (
            current_time - self.last_cleanup
            < self.config.cleanup_interval_seconds
        ):
            return

        logger.debug("Running rate limiter cleanup")

        cutoff_time = current_time - 3600  # Remove older than 1 hour

        for user_id in list(self.requests.keys()):
            # Keep only recent requests
            self.requests[user_id] = [
                (ts, ep)
                for ts, ep in self.requests[user_id]
                if ts >= cutoff_time
            ]

            # Remove user if no recent requests
            if not self.requests[user_id]:
                del self.requests[user_id]

        self.last_cleanup = current_time


class RateLimitingMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for rate limiting by user.

    Features:
    - Per-user rate limiting (100 req/min, 10k req/hour by default)
    - Per-endpoint overrides
    - X-RateLimit-* headers in responses
    - 429 Too Many Requests status code
    """

    def __init__(self, app, config: Optional[RateLimitConfig] = None):
        """
        Initialize rate limiting middleware.

        Args:
            app: FastAPI application
            config: RateLimitConfig instance (uses defaults if None)
        """
        super().__init__(app)
        self.config = config or RateLimitConfig()
        self.limiter = RateLimiter(self.config)

        # Configure default endpoint overrides for high-traffic endpoints
        self.config.add_endpoint_override("GET", "/api/tasks", 1000, 100000)
        self.config.add_endpoint_override("POST", "/api/tasks", 500, 50000)
        self.config.add_endpoint_override("POST", "/api/tasks/search", 500, 50000)

        logger.info("Rate limiting middleware initialized")

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and apply rate limiting.

        Args:
            request: HTTP request
            call_next: Next middleware/route handler

        Returns:
            HTTP response with rate limit headers
        """
        # Skip rate limiting for certain paths
        skip_paths = {"/health", "/docs", "/openapi.json", "/"}
        if request.url.path in skip_paths:
            return await call_next(request)

        # Extract user ID from JWT (if authenticated) or use IP
        user_id = self._extract_user_id(request)

        # Check rate limit
        is_allowed, remaining, reset_in, retry_after = self.limiter.is_allowed(
            user_id=user_id,
            method=request.method,
            path=request.url.path,
        )

        if not is_allowed:
            logger.warning(
                f"Rate limit exceeded for user {user_id}: "
                f"{request.method} {request.url.path}"
            )

            # Return 429 Too Many Requests
            response = JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded",
                    "retry_after": retry_after,
                },
            )

            # Add rate limit headers
            response.headers["X-RateLimit-Limit"] = str(
                self.config.default_requests_per_minute
            )
            response.headers["X-RateLimit-Remaining"] = "0"
            response.headers["X-RateLimit-Reset"] = str(
                int(time.time()) + reset_in
            )
            response.headers["Retry-After"] = str(retry_after)

            return response

        # Request allowed, process normally
        response = await call_next(request)

        # Add rate limit headers to response
        response.headers["X-RateLimit-Limit"] = str(
            self.config.default_requests_per_minute
        )
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(
            int(time.time()) + reset_in
        )

        return response

    @staticmethod
    def _extract_user_id(request: Request) -> str:
        """
        Extract user ID from JWT or use IP address as fallback.

        Args:
            request: HTTP request

        Returns:
            User ID string or IP address
        """
        # Try to extract from Authorization header
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            try:
                # In production, properly decode JWT here
                # For now, use a placeholder
                # The actual JWT decoding happens in route handlers
                token = auth_header[7:]
                # Extract user_id claim from JWT (simple example)
                # In production: jwt.decode(token, secret_key, algorithms=["HS256"])
                if len(token) > 20:
                    # Use hash of token as identifier
                    return f"user_{hash(token) % 1000000}"
            except Exception:
                pass

        # Fallback to IP address for unauthenticated requests
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return f"ip_{forwarded_for.split(',')[0].strip()}"

        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return f"ip_{real_ip}"

        if request.client:
            return f"ip_{request.client.host}"

        return "unknown"
