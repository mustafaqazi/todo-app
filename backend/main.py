"""FastAPI application entry point"""

import asyncio
import logging
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, Response

from config import settings
from db import create_tables, close_db
from src.routes import tasks, auth
from src.routes import recurring, reminders, tags, search
from src.kafka import KafkaPublisher
from routes import chat

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize Kafka Publisher for Phase V event streaming
kafka_publisher: KafkaPublisher = None


def is_allowed_origin(origin: str) -> bool:
    """Check if origin is allowed (any localhost or 127.0.0.1 port)."""
    if not origin:
        return False
    pattern = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
    return bool(re.match(pattern, origin))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan context manager for startup and shutdown events.
    """
    global kafka_publisher

    logger.info("Starting FastAPI application")
    await create_tables()
    logger.info("Database tables created/verified")

    # Initialize Kafka Publisher for Phase V event streaming (T028)
    try:
        kafka_publisher = KafkaPublisher(brokers="localhost:9092")
        # Add timeout to avoid blocking startup if Kafka is unavailable
        try:
            await asyncio.wait_for(kafka_publisher.connect(), timeout=5.0)
            logger.info("Kafka Publisher initialized and connected")
        except asyncio.TimeoutError:
            logger.warning("Kafka Publisher connection timed out (5s), continuing in degraded mode")
            kafka_publisher = None
    except Exception as e:
        logger.warning(f"Failed to initialize Kafka Publisher (optional): {str(e)}")
        # Continue startup even if Kafka is unavailable (degraded mode)

    yield

    logger.info("Shutting down FastAPI application")

    # Disconnect Kafka Publisher
    if kafka_publisher:
        try:
            await kafka_publisher.disconnect()
            logger.info("Kafka Publisher disconnected")
        except Exception as e:
            logger.error(f"Error disconnecting Kafka Publisher: {str(e)}")

    await close_db()
    logger.info("Database connections closed")


# Create FastAPI app with lifespan
app = FastAPI(
    title=settings.TITLE,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    lifespan=lifespan,
)


# Simple CORS middleware using @app.middleware decorator
@app.middleware("http")
async def cors_middleware(request: Request, call_next):
    origin = request.headers.get("origin", "")

    # Log for debugging
    logger.debug(f"CORS: method={request.method}, origin={origin}, path={request.url.path}")

    # Handle preflight OPTIONS
    if request.method == "OPTIONS":
        response = Response(status_code=200)
        if is_allowed_origin(origin):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS, PATCH"
            response.headers["Access-Control-Allow-Headers"] = "*"
            response.headers["Access-Control-Max-Age"] = "600"
        return response

    # Handle actual request
    response = await call_next(request)

    if is_allowed_origin(origin):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"

    return response

# Include Phase II/III routers
app.include_router(tasks.router, prefix="/api/tasks")
app.include_router(auth.router, prefix="/api")
app.include_router(chat.router)  # Chat router has its own prefix

# Include Phase V (T016-T027) routers for advanced features
app.include_router(recurring.router, prefix="/api/tasks")
app.include_router(reminders.router, prefix="/api")
app.include_router(tags.router, prefix="/api")
app.include_router(search.router, prefix="/api/tasks")


# Health check endpoint
@app.get(
    "/health",
    status_code=status.HTTP_200_OK,
    tags=["health"],
    summary="Health check",
    description="Check if the API is running"
)
async def health_check():
    """Health check endpoint for monitoring."""
    return {"status": "ok", "version": settings.VERSION}


# Catch-all error handler for 404
@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handle 404 Not Found errors."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": "Endpoint not found"}
    )


# Catch-all error handler for 405
@app.exception_handler(405)
async def method_not_allowed_handler(request, exc):
    """Handle 405 Method Not Allowed errors."""
    return JSONResponse(
        status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
        content={"detail": "Method not allowed"}
    )


# Root endpoint
@app.get(
    "/",
    tags=["root"],
    summary="API Information",
    description="Get API information"
)
async def root():
    """Root endpoint with API information."""
    return {
        "title": settings.TITLE,
        "description": settings.DESCRIPTION,
        "version": settings.VERSION,
        "docs_url": "/docs",
        "openapi_url": "/openapi.json"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="debug"
    )
