"""
Main entry point for the Career Compass FastAPI application.

This module initializes the FastAPI app instance, configures CORS middleware,
registers API routers with key-based authentication dependencies, sets up global
exception handlers, and defines core system health check endpoints.
"""
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

from app import config
from app.api import career, interview, portfolio, resume, roadmap, skill_gap
from app.utils.logger import logger

load_dotenv()

# ── App instance ──────────────────────────────────────────
app = FastAPI(
    title="Career Compass",
    description=(
        "AI-powered career guidance — recommendations, skill gap analysis, "
        "learning roadmaps, and interview coaching."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    debug=config.DEBUG
)

# ── CORS middleware ───────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if config.APP_ENV == "development" else [
        "https://career-compass.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API Key Authentication Dependency ────────────────────
def verify_api_key(api_key: str = Depends(lambda: config.GEMINI_API_KEY)):
    """Validate incoming requests against the configured Gemini API key."""
    if api_key != config.GEMINI_API_KEY:
        logger.warning("Invalid API Key provided")
        raise HTTPException(
            status_code=401,
            detail="Invalid API Key"
        )

# ── Routers ───────────────────────────────────────────────
app.include_router(
    career.router,
    prefix="/career",
    tags=["Career"],
    dependencies=[Depends(verify_api_key)]
)

app.include_router(
    skill_gap.router,
    prefix="/skill-gap",
    tags=["Skill Gap"]
)

app.include_router(
    roadmap.router,
    prefix="/roadmap",
    tags=["Roadmap"]
)

app.include_router(
    interview.router,
    prefix="/interview",
    tags=["Interview"]
)

app.include_router(
    resume.router,
    prefix="/resume",
    tags=["Resume"]
)

app.include_router(
    portfolio.router,
    prefix="/portfolio",
    tags=["Portfolio"]
)

# ── Global error handlers ─────────────────────────────────
@app.exception_handler(ValueError)
async def value_error_handler(_: Request, exc: ValueError):
    """Handle application-wide ValueError exceptions, returning a 400 Bad Request."""
    logger.info("Value error: %s", str(exc))
    return JSONResponse(
        status_code=400,
        content={"error": "Bad request", "detail": str(exc)}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Intercept payload validation anomalies, log full request details,
    and return standard unprocessable entity metadata to clients.
    """
    # Log the exact body that failed validation
    try:
        body = await request.json()
    except Exception: # pylint: disable=broad-exception-caught
        body = "Could not parse request body as JSON"

    logger.error("Validation Error for path: %s", request.url.path)
    logger.error("Request Body: %s", body)
    logger.error("Errors Detail: %s", exc.errors())

    # `exc.errors()` can contain non-JSON-serializable values (e.g. the
    # ValueError instance raised by a custom @field_validator lands in
    # `ctx.error`). `jsonable_encoder` walks the structure and converts
    # those to plain strings so the JSONResponse can render.
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, # or HTTP_400_BAD_REQUEST
        content={"detail": jsonable_encoder(exc.errors())},
    )


@app.exception_handler(Exception)
async def generic_error_handler(_: Request, exc: Exception):
    """Handle any unhandled generic exceptions, returning a 500 Internal Server Error."""
    logger.info("Unhandled error: %s", str(exc))
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if config.DEBUG else "Something went wrong"
        }
    )

# ── Health check ──────────────────────────────────────────
@app.get("/health", tags=["System"])
async def health_check():
    """Execute a system health check and return app metadata."""
    logger.info("Health check for System accessed")
    return {
        "status": "ok",
        "app": "Career Compass",
        "env": config.APP_ENV,
        "ai_provider": config.AI_PROVIDER
    }

# ── Root ──────────────────────────────────────────────────
@app.get("/", tags=["System"])
async def root():
    """Return welcome message and primary system operational directory paths."""
    logger.info("Home for System accessed")
    return {
        "message": "Welcome to Career Compass API",
        "docs": "/docs",
        "health": "/health"
    }

# ── Entry point ───────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=config.APP_HOST,
        port=config.APP_PORT,
        reload=config.DEBUG
    )
