import logging
from uuid import uuid4

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api import admin, auth, billing, budget, catalog, communications, customer_accounts, documents, guest_invites, invites, meetings, members, notifications, participants, project_functions, project_guests, projects, reports, staff, tasks, testimonials, timeline, vendor_portal, vendors
from app.core.config import settings
from app.db.session import SessionLocal

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Multi-tenant event coordination API for weddings and introduction ceremonies.",
)

logger = logging.getLogger("ellenor_events.api")


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or str(uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.info("Request validation failed: %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": {
                "code": "VALIDATION_ERROR",
                "message": "Please check the highlighted fields and correct the information.",
            },
            "code": "VALIDATION_ERROR",
        },
    )


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.exception("Database request failed: %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": {
                "code": "DATABASE_ERROR",
                "message": "Something went wrong while processing your request. Please try again.",
            },
            "code": "DATABASE_ERROR",
        },
    )


@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled request failed: %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": {
                "code": "INTERNAL_ERROR",
                "message": "Something went wrong while processing your request. Please try again.",
            },
            "code": "INTERNAL_ERROR",
        },
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(catalog.router, prefix="/catalog", tags=["catalog"])
app.include_router(billing.router, prefix="/billing", tags=["billing"])
app.include_router(admin.router, prefix="/admin", tags=["admin"])
app.include_router(customer_accounts.router, prefix="/customer-accounts", tags=["customer-accounts"])
app.include_router(projects.router, prefix="/projects", tags=["projects"])
app.include_router(members.router, prefix="/projects/{project_id}/members", tags=["members"])
app.include_router(participants.router, prefix="/projects/{project_id}/participants", tags=["participants"])
app.include_router(guest_invites.router, prefix="/projects/{project_id}/guest-invites", tags=["guest-invites"])
app.include_router(guest_invites.public_router, prefix="/guest-invites", tags=["guest-invites"])
app.include_router(project_guests.router, prefix="/projects/{project_id}/guests", tags=["project-guests"])
app.include_router(project_functions.router, prefix="/projects/{project_id}/functions", tags=["project-functions"])
app.include_router(project_guests.public_router, prefix="/guest-rsvps", tags=["project-guests"])
app.include_router(tasks.router, prefix="/projects/{project_id}/tasks", tags=["tasks"])
app.include_router(timeline.router, prefix="/projects/{project_id}/timeline", tags=["timeline"])
app.include_router(communications.router, prefix="/projects/{project_id}/communications", tags=["communications"])
app.include_router(documents.router, prefix="/projects/{project_id}/documents", tags=["documents"])
app.include_router(vendors.router, prefix="/projects/{project_id}/vendors", tags=["vendors"])
app.include_router(testimonials.router, prefix="/projects/{project_id}/testimonials", tags=["testimonials"])
app.include_router(meetings.router, prefix="/projects/{project_id}/meetings", tags=["meetings"])
app.include_router(notifications.router, prefix="/projects/{project_id}/notifications", tags=["notifications"])
app.include_router(budget.router, prefix="/projects/{project_id}/budget", tags=["budget"])
app.include_router(reports.router, prefix="/projects/{project_id}/reports", tags=["reports"])
app.include_router(invites.router, prefix="/invites", tags=["invites"])
app.include_router(vendor_portal.router, prefix="/vendors", tags=["vendor-portal"])
app.include_router(staff.router, prefix="/staff", tags=["staff"])


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "eecs-api"}


@app.get("/health/readiness", tags=["system"])
def readiness_check():
    config_errors = settings.deployment_config_errors
    database_configured = settings.has_configured_database_url and not settings.database_points_to_localhost
    database_connected = False
    database_error = None
    if database_configured:
        try:
            with SessionLocal() as db:
                db.execute(text("select 1"))
            database_connected = True
        except SQLAlchemyError:
            database_error = "database_unavailable"
        except RuntimeError:
            database_error = "database_configuration_invalid"

    supabase_auth_configured = settings.uses_remote_supabase_auth
    ready = database_connected and supabase_auth_configured and not config_errors
    payload = {
        "status": "ok" if ready else "degraded",
        "service": "eecs-api",
        "database_configured": database_configured,
        "database_connected": database_connected,
        "database_error": database_error,
        "supabase_auth_configured": supabase_auth_configured,
        "payment_provider": settings.payment_provider,
        "configuration_errors": config_errors,
    }
    if ready:
        return payload
    return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=payload)
