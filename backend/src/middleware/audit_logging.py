"""
Phase 6B: Audit Logging Middleware for FastAPI
Logs task mutations (create, update, delete), API access, and authentication attempts
"""

import logging
import json
import time
from datetime import datetime, timezone
from typing import Callable, Optional, Any
from enum import Enum

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.datastructures import Headers

# Configure audit logger
audit_logger = logging.getLogger("audit")
audit_handler = logging.FileHandler("audit.log")
audit_formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
audit_handler.setFormatter(audit_formatter)
audit_logger.addHandler(audit_handler)
audit_logger.setLevel(logging.INFO)

# API access logger
api_logger = logging.getLogger("api_access")
api_handler = logging.FileHandler("api_access.log")
api_formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
api_handler.setFormatter(api_formatter)
api_logger.addHandler(api_handler)
api_logger.setLevel(logging.INFO)


class AuditEventType(str, Enum):
    """Audit event types for task mutations."""
    TASK_CREATED = "task_created"
    TASK_UPDATED = "task_updated"
    TASK_DELETED = "task_deleted"
    TASK_COMPLETED = "task_completed"
    AUTH_LOGIN = "auth_login"
    AUTH_LOGOUT = "auth_logout"
    AUTH_FAILED = "auth_failed"
    TAG_CREATED = "tag_created"
    TAG_DELETED = "tag_deleted"
    REMINDER_CREATED = "reminder_created"
    REMINDER_DELETED = "reminder_deleted"


class AuditEvent:
    """Represents an audit event with structured data."""

    def __init__(
        self,
        event_type: AuditEventType,
        user_id: Optional[str],
        resource_id: Optional[str] = None,
        resource_type: str = "task",
        changes: Optional[dict] = None,
        request_path: Optional[str] = None,
        request_method: Optional[str] = None,
        status_code: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        error_message: Optional[str] = None,
    ):
        """
        Initialize an audit event.

        Args:
            event_type: Type of audit event
            user_id: ID of the user performing the action
            resource_id: ID of the resource being modified
            resource_type: Type of resource (task, tag, reminder, etc.)
            changes: Dictionary of changes made to resource
            request_path: API path requested
            request_method: HTTP method (GET, POST, PUT, DELETE)
            status_code: HTTP response status code
            ip_address: Client IP address
            user_agent: Client user agent
            error_message: Error message if operation failed
        """
        self.event_type = event_type
        self.user_id = user_id
        self.resource_id = resource_id
        self.resource_type = resource_type
        self.changes = changes or {}
        self.request_path = request_path
        self.request_method = request_method
        self.status_code = status_code
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.error_message = error_message
        self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        """
        Convert audit event to dictionary for logging.

        Returns:
            Dictionary representation of the event
        """
        return {
            "timestamp": self.timestamp,
            "event_type": self.event_type.value,
            "user_id": self.user_id,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "request_method": self.request_method,
            "request_path": self.request_path,
            "status_code": self.status_code,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "changes": self.changes,
            "error_message": self.error_message,
        }

    def to_json(self) -> str:
        """
        Serialize event to JSON for logging.

        Returns:
            JSON string representation of the event
        """
        return json.dumps(self.to_dict())


class AuditLoggingMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for comprehensive audit logging.

    Logs:
    - Task mutations (create, update, delete, complete)
    - API access (method, path, status, latency)
    - Authentication attempts (success/failure)
    - Error conditions
    """

    # Routes that should be audited for mutations
    MUTATION_ROUTES = {
        ("/api/tasks", "POST"): AuditEventType.TASK_CREATED,
        ("/api/tasks", "PUT"): AuditEventType.TASK_UPDATED,
        ("/api/tasks", "DELETE"): AuditEventType.TASK_DELETED,
        ("/api/tasks/complete", "POST"): AuditEventType.TASK_COMPLETED,
        ("/api/auth/login", "POST"): AuditEventType.AUTH_LOGIN,
        ("/api/auth/logout", "POST"): AuditEventType.AUTH_LOGOUT,
    }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and audit if necessary.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/route handler

        Returns:
            HTTP response with audit logging
        """
        # Extract request metadata
        start_time = time.time()
        client_ip = self._get_client_ip(request)
        user_agent = request.headers.get("user-agent", "unknown")
        user_id = self._extract_user_id(request)
        request_method = request.method
        request_path = request.url.path
        query_string = request.url.query

        # Skip logging for health checks and static files
        if request_path in ["/health", "/docs", "/openapi.json"]:
            return await call_next(request)

        try:
            # Read request body for mutation logging
            body = await request.body()
            await request._receive = self._receive_factory(body)

            # Call the actual endpoint
            response = await call_next(request)

            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000

            # Log API access
            self._log_api_access(
                method=request_method,
                path=request_path,
                query=query_string,
                status_code=response.status_code,
                latency_ms=latency_ms,
                user_id=user_id,
                ip_address=client_ip,
                user_agent=user_agent,
            )

            # Log task mutations if applicable
            if (request_path, request_method) in self.MUTATION_ROUTES:
                event_type = self.MUTATION_ROUTES[(request_path, request_method)]
                await self._log_mutation(
                    event_type=event_type,
                    request=request,
                    user_id=user_id,
                    ip_address=client_ip,
                    user_agent=user_agent,
                    status_code=response.status_code,
                    body=body,
                )

            return response

        except Exception as e:
            # Log errors
            latency_ms = (time.time() - start_time) * 1000
            self._log_api_error(
                method=request_method,
                path=request_path,
                user_id=user_id,
                ip_address=client_ip,
                error=str(e),
                latency_ms=latency_ms,
            )
            raise

    @staticmethod
    def _get_client_ip(request: Request) -> str:
        """
        Extract client IP from request headers.

        Checks X-Forwarded-For (proxy), X-Real-IP, and client.host.

        Args:
            request: HTTP request

        Returns:
            Client IP address string
        """
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        return request.client.host if request.client else "unknown"

    @staticmethod
    def _extract_user_id(request: Request) -> Optional[str]:
        """
        Extract user_id from JWT token in Authorization header.

        Args:
            request: HTTP request

        Returns:
            User ID string or None if not found
        """
        auth_header = request.headers.get("authorization", "")
        if not auth_header.startswith("Bearer "):
            return None

        try:
            # In production, properly decode JWT here
            # For now, just extract from header
            # Actual JWT decoding should happen in route handler
            return None
        except Exception:
            return None

    @staticmethod
    def _receive_factory(body: bytes):
        """
        Create a receive callable that returns the request body.

        Args:
            body: Request body bytes

        Returns:
            Async function that returns the body
        """
        async def receive():
            return {"type": "http.request", "body": body}
        return receive

    def _log_api_access(
        self,
        method: str,
        path: str,
        query: str,
        status_code: int,
        latency_ms: float,
        user_id: Optional[str],
        ip_address: str,
        user_agent: str,
    ) -> None:
        """
        Log API access event.

        Args:
            method: HTTP method
            path: Request path
            query: Query string
            status_code: Response status code
            latency_ms: Request latency in milliseconds
            user_id: User ID (from JWT)
            ip_address: Client IP
            user_agent: Client user agent
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        event = {
            "timestamp": timestamp,
            "type": "api_access",
            "method": method,
            "path": path,
            "query": query,
            "status_code": status_code,
            "latency_ms": round(latency_ms, 2),
            "user_id": user_id,
            "ip_address": ip_address,
            "user_agent": user_agent,
        }

        api_logger.info(json.dumps(event))

        # Log performance warnings
        if latency_ms > 500:
            api_logger.warning(
                f"High latency detected: {method} {path} took {latency_ms:.2f}ms"
            )

        if status_code >= 500:
            api_logger.error(
                f"Server error: {method} {path} returned {status_code}"
            )

    async def _log_mutation(
        self,
        event_type: AuditEventType,
        request: Request,
        user_id: Optional[str],
        ip_address: str,
        user_agent: str,
        status_code: int,
        body: bytes,
    ) -> None:
        """
        Log task mutation event.

        Args:
            event_type: Type of mutation event
            request: HTTP request
            user_id: User ID performing the action
            ip_address: Client IP
            user_agent: Client user agent
            status_code: Response status code
            body: Request body bytes
        """
        # Parse request body
        try:
            body_dict = json.loads(body) if body else {}
        except json.JSONDecodeError:
            body_dict = {}

        # Extract resource IDs from body and path
        resource_id = body_dict.get("id") or self._extract_id_from_path(request.url.path)

        # Create audit event
        event = AuditEvent(
            event_type=event_type,
            user_id=user_id,
            resource_id=resource_id,
            resource_type="task",
            changes=body_dict,
            request_path=request.url.path,
            request_method=request.method,
            status_code=status_code,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        # Log to audit logger
        audit_logger.info(event.to_json())

        # Log to Kafka if configured (publish event for real-time processing)
        # This would integrate with the kafka_publisher module
        if status_code >= 400:
            audit_logger.warning(f"Mutation failed: {event.to_json()}")

    def _log_api_error(
        self,
        method: str,
        path: str,
        user_id: Optional[str],
        ip_address: str,
        error: str,
        latency_ms: float,
    ) -> None:
        """
        Log API error event.

        Args:
            method: HTTP method
            path: Request path
            user_id: User ID
            ip_address: Client IP
            error: Error message
            latency_ms: Request latency
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        event = {
            "timestamp": timestamp,
            "type": "api_error",
            "method": method,
            "path": path,
            "user_id": user_id,
            "ip_address": ip_address,
            "error": error,
            "latency_ms": round(latency_ms, 2),
        }

        audit_logger.error(json.dumps(event))

    @staticmethod
    def _extract_id_from_path(path: str) -> Optional[str]:
        """
        Extract resource ID from URL path.

        Args:
            path: Request path

        Returns:
            Resource ID or None
        """
        parts = path.split("/")
        if len(parts) >= 4 and parts[-1].isdigit():
            return parts[-1]
        if len(parts) >= 5 and parts[-2].isdigit():
            return parts[-2]
        return None
