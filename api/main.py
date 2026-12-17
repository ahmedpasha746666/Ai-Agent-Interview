"""
Advanced AI Interview Agent - REST API

Run with:
    python run_api.py
or:
    uvicorn api.main:app --host 127.0.0.1 --port 8000

Interactive docs: http://127.0.0.1:8000/docs
"""

import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from config import (
    APP_NAME,
    APP_VERSION,
    API_CORS_ORIGINS,
    LLM_MODEL
)

from api.container import (
    ServiceUnavailableError,
    container
)
from api import auth
from api.routes import (
    candidates,
    evaluations,
    interviews,
    reports,
    system
)

from services.auth_service import AccessDeniedError, AuthError
from services.persistent_runner import ConcurrentOperationError


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger("api")


# ==========================================
# Application Lifecycle
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    container.startup()

    logger.info("%s API started.", APP_NAME)

    try:

        yield

    finally:

        container.shutdown()

        logger.info("%s API stopped.", APP_NAME)


app = FastAPI(

    title=f"{APP_NAME} API",

    version=APP_VERSION,

    description=(
        "Backend for resume/JD analysis, personalized "
        "interview generation, text and voice interviews, "
        "answer evaluation and final report generation."
    ),

    lifespan=lifespan
)

app.add_middleware(

    CORSMiddleware,

    allow_origins=API_CORS_ORIGINS,

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"]
)


# ==========================================
# Error Handling
# ==========================================

def error_response(
    status_code: int,
    detail: str,
    error: Exception
) -> JSONResponse:

    return JSONResponse(

        status_code=status_code,

        content={
            "detail": detail,
            "error_type": type(error).__name__
        }
    )


@app.exception_handler(ServiceUnavailableError)
async def service_unavailable_handler(
    request: Request,
    error: ServiceUnavailableError
):

    return error_response(503, str(error), error)


@app.exception_handler(AuthError)
async def auth_error_handler(request: Request, error: AuthError):

    response = error_response(401, str(error), error)

    response.headers["WWW-Authenticate"] = "Bearer"

    return response


@app.exception_handler(AccessDeniedError)
async def access_denied_handler(request: Request, error: AccessDeniedError):

    # Same response as a missing record.

    return error_response(404, str(error), error)


@app.exception_handler(auth.TooManyAttemptsError)
async def throttle_handler(request: Request, error: Exception):

    return error_response(429, str(error), error)


@app.exception_handler(PermissionError)
async def permission_handler(request: Request, error: PermissionError):

    return error_response(403, str(error), error)


@app.exception_handler(ConcurrentOperationError)
async def conflict_handler(
    request: Request,
    error: ConcurrentOperationError
):

    return error_response(409, str(error), error)


@app.exception_handler(FileNotFoundError)
async def not_found_handler(
    request: Request,
    error: FileNotFoundError
):

    return error_response(404, str(error), error)


@app.exception_handler(ValidationError)
async def validation_handler(
    request: Request,
    error: ValidationError
):

    return JSONResponse(

        status_code=422,

        content={
            "detail": error.errors(
                include_url=False,
                include_context=False
            ),
            "error_type": "ValidationError"
        }
    )


@app.exception_handler(ValueError)
async def value_error_handler(
    request: Request,
    error: ValueError
):

    message = str(error)

    # Services report missing records as ValueError.

    status_code = (
        404 if "not found" in message.lower() else 400
    )

    return error_response(status_code, message, error)


def register_openai_handlers():

    try:

        import openai

    except ImportError:

        return

    mapping = (
        (openai.AuthenticationError, 503, "OpenAI authentication failed. Check OPENAI_API_KEY."),
        (openai.RateLimitError, 429, "OpenAI rate limit or quota exceeded."),
        (openai.APITimeoutError, 504, "OpenAI request timed out."),
        (openai.APIConnectionError, 502, "Unable to connect to OpenAI."),
        (openai.APIStatusError, 502, "OpenAI API error.")
    )

    for exception_type, status_code, detail in mapping:

        async def handler(
            request: Request,
            error: Exception,
            status_code=status_code,
            detail=detail
        ):

            logger.warning("%s: %s", detail, error)

            return error_response(status_code, detail, error)

        app.add_exception_handler(exception_type, handler)


register_openai_handlers()


@app.exception_handler(Exception)
async def unhandled_handler(
    request: Request,
    error: Exception
):

    logger.exception(
        "Unhandled error on %s %s",
        request.method,
        request.url.path
    )

    return error_response(
        500,
        "Internal server error.",
        error
    )


# ==========================================
# Routes
# ==========================================

@app.get("/", tags=["System"])
def root():

    return {

        "name": APP_NAME,

        "version": APP_VERSION,

        "docs": "/docs"
    }


@app.get("/api/health", tags=["System"])
def health():

    from database.repository import InterviewRepository

    try:

        InterviewRepository().get_statistics()

        database = "ok"

    except Exception as error:

        database = f"error: {type(error).__name__}"

    return {

        "status": "ok",

        "version": APP_VERSION,

        "llm_model": LLM_MODEL,

        "llm_configured": container.llm_available(),

        "database": database
    }


app.include_router(auth.router)

app.include_router(system.router)

app.include_router(candidates.router)

app.include_router(interviews.router)

app.include_router(evaluations.router)

app.include_router(reports.router)
