"""Routes, CORS, rate limit, error handlers (spec sections 3 and 10)."""
from __future__ import annotations

import logging
import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from slowapi import Limiter  # noqa: E402
from slowapi.errors import RateLimitExceeded  # noqa: E402

from .errors import ApiError, input_too_long  # noqa: E402
from .models import ErrorResponse, HealthResponse, ReviewRequest, ReviewResponse  # noqa: E402
from .pipeline import run_review  # noqa: E402
from .validate import MAX_CHARS  # noqa: E402

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"),
                    format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("briefready.main")

RATE_LIMIT = os.getenv("RATE_LIMIT", "10/minute")
# JSON-escaped 4000 chars is well under this; anything bigger is rejected before parsing.
MAX_BODY_BYTES = 64 * 1024


def client_ip(request: Request) -> str:
    """Render sits behind a proxy, so use the first X-Forwarded-For entry when present."""
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


limiter = Limiter(key_func=client_ip)

app = FastAPI(title="BriefReady API", version="1.0")
app.state.limiter = limiter


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
        e = input_too_long(MAX_CHARS)
        return error_response(e.status, e.code, e.message)
    return await call_next(request)


# Added after the middleware above, so CORS is outermost and covers every response.
origins = [o for o in (os.getenv("FRONTEND_ORIGIN"), "http://localhost:5173") if o]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "OPTIONS"],
                   allow_headers=["Content-Type"])


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError):
    return error_response(exc.status, exc.code, exc.message)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return error_response(429, "RATE_LIMITED", "Too many requests. Try again in a minute.")


@app.exception_handler(RequestValidationError)
async def bad_body_handler(request: Request, exc: RequestValidationError):
    return error_response(400, "INPUT_TOO_SHORT",
                          'Send JSON like {"request_text": "the client\'s message"}.')


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse()


ERRORS = {400: {"model": ErrorResponse}, 413: {"model": ErrorResponse},
          429: {"model": ErrorResponse}, 500: {"model": ErrorResponse},
          502: {"model": ErrorResponse}}


@app.post("/api/review", response_model=ReviewResponse, responses=ERRORS)
@limiter.limit(RATE_LIMIT)
async def review(request: Request, body: ReviewRequest):
    try:
        return await run_review(body.request_text)
    except ApiError:
        raise
    except Exception as e:  # caught here so the 500 still gets CORS headers
        log.error("internal error: %s", type(e).__name__)  # type only, never request text
        return error_response(500, "INTERNAL", "Something went wrong. Please try again.")


# Must stay last: serves the built frontend if backend/static exists (single deployment).
from .static import mount_frontend  # noqa: E402

mount_frontend(app)