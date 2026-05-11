"""
AgriFlow Application Entry Point
=================================

This module defines the FastAPI application factory, including:

- **Lifespan handler**: Seeds the database with default roles (admin, manager, user)
  on first startup if the roles table is empty.
- **CORS middleware**: Configured from environment-based allowed origins so the
  Vue frontend can communicate with the API during development and production.
- **Router mounting**: All domain routers (auth, users, personnel, plantation,
  expense, settings, general, weather) are registered here.
- **Health/diagnostic endpoints**: Root (/), health (/health), and database
  connection check (/connection) endpoints for monitoring and debugging.

Run directly with ``python -m app.main`` for local development, or use
``uvicorn app.main:app --reload`` via the CLI.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .config import settings
from .database import SessionLocal, engine
from .models.user import Role
from .routers import (
    approval,
    auth,
    batch,
    consumable,
    customer,
    dashboard,
    expense,
    general,
    personnel,
    plantation,
    reports,
    sale,
    transformation,
    users,
    vehicle,
    weather_google,
)
from .routers.invite import router as invite_router
from .routers.onboarding import router as onboarding_router
from .routers.demo import router as demo_router

# Aliased to avoid collision with the stdlib/app-level `settings` object
from .routers import settings as settings_route
from .routers.plantation import locations_router
from .routers.transformation import types_router
from .routers.weather_google import location_weather_router

# Ensure upload directories exist
upload_root = Path(settings.UPLOAD_DIR)
upload_root.mkdir(exist_ok=True)
(upload_root / "personnel").mkdir(parents=True, exist_ok=True)
print(f"Upload directory ready: {upload_root.resolve()}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan context manager (replaces deprecated on_event hooks).

    **Startup phase** (before ``yield``):
      - Opens a synchronous DB session and seeds three default roles
        (admin, manager, user) when the roles table is empty.  This ensures
        a freshly-migrated database has usable roles for the first-user
        auto-admin registration flow.

    **Shutdown phase** (after ``yield``):
      - Currently only logs a shutdown message; add cleanup logic here
        (e.g., closing connection pools) if needed in the future.
    """
    # --- Startup ---
    print("Application starting up...")

    from .core.operation_scope import unscoped

    # Use a short-lived session purely for the seeding operation.
    # All seeds run inside unscoped() — they are cross-Operation startup writes.
    db = SessionLocal()

    with unscoped():
        # Seed global Roles (admin, manager, superadmin) — shared across all Operations
        print("Creating base roles if necessary...")
        try:
            roles_exist = db.query(Role).count() > 0
            if not roles_exist:
                db.add(Role(name="admin", description="Administrator with full access"))
                db.add(Role(name="manager", description="Manager with limited access"))
                db.add(Role(name="superadmin", description="Platform superadmin with cross-operation access"))
                db.commit()
                print("Base roles created.")
            else:
                from .models.user import user_roles as user_roles_table
                user_role = db.query(Role).filter(Role.name == "user").first()
                if user_role:
                    assigned_count = db.query(user_roles_table).filter(
                        user_roles_table.c.role_id == user_role.id
                    ).count()
                    if assigned_count == 0:
                        db.delete(user_role)
                        db.commit()
                        print("Orphaned 'user' role removed.")
                # Ensure the superadmin role exists even on upgraded deployments
                superadmin_role = db.query(Role).filter(Role.name == "superadmin").first()
                if superadmin_role is None:
                    db.add(Role(name="superadmin", description="Platform superadmin with cross-operation access"))
                    db.commit()
                    print("'superadmin' role added.")
                print("Base roles already exist, skipping creation.")
        except Exception as e:
            print(f"Error during role creation: {e}")

        # Seed global AppConfig (unit conversion rates)
        from .models.settings import AppConfig

        try:
            rate_exists = (
                db.query(AppConfig)
                .filter(AppConfig.key == "hectares_to_acres_rate")
                .first()
            )
            if not rate_exists:
                db.add(AppConfig(key="hectares_to_acres_rate", value="2.47105"))
                db.commit()
                print("Hectares-to-acres conversion rate seeded (2.47105).")
            else:
                print("Hectares-to-acres conversion rate already exists.")
        except Exception as e:
            print(f"Error seeding conversion rate: {e}")

    # NOTE: Per-Operation seeds (Labour/Lease Cost expense categories, wage types)
    # are now created by the registration route when a new Operation is formed.

    db.close()

    # --- Demo sweeper (only in demo deployments) ---
    scheduler = None
    if settings.DEPLOYMENT_MODE == "demo":
        from datetime import datetime, timezone

        from apscheduler.schedulers.background import BackgroundScheduler

        from .core.operation_scope import unscoped as _unscoped
        from .models.operation import Operation as _Operation

        def _sweep_expired_demo_operations():
            """Delete demo Operations whose TTL has elapsed (runs every minute)."""
            sweep_db = SessionLocal()
            try:
                now = datetime.now(timezone.utc)
                with _unscoped():
                    expired = (
                        sweep_db.query(_Operation)
                        .filter(
                            _Operation.is_demo == True,
                            _Operation.expires_at != None,
                            _Operation.expires_at < now,
                        )
                        .all()
                    )
                    for op in expired:
                        print(f"[demo sweeper] Deleting expired demo operation id={op.id} slug={op.slug!r}")
                        sweep_db.delete(op)
                    if expired:
                        sweep_db.commit()
            except Exception as exc:
                sweep_db.rollback()
                print(f"[demo sweeper] Error: {exc}")
            finally:
                sweep_db.close()

        scheduler = BackgroundScheduler()
        scheduler.add_job(_sweep_expired_demo_operations, "interval", minutes=1)
        scheduler.start()
        print(f"[demo sweeper] Started — TTL={settings.DEMO_TTL_MINUTES}min, sweeping every 60s")

    yield

    # --- Shutdown ---
    if scheduler is not None:
        scheduler.shutdown(wait=False)
        print("[demo sweeper] Stopped.")
    print("Application shutting down...")


# ---------------------------------------------------------------------------
# FastAPI application instance
# ---------------------------------------------------------------------------
# The ``lifespan`` parameter replaces the older @app.on_event decorators and
# ensures startup/shutdown logic is handled via a single async context manager.
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="FastAPI backend with PostgreSQL",
    docs_url="/api/docs",  # Swagger UI available at /api/docs
    redoc_url="/api/redoc",  # ReDoc alternative docs at /api/redoc
    lifespan=lifespan,
)

# Serve uploaded files as static assets
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# ---------------------------------------------------------------------------
# CORS middleware — allows the Vue 3 frontend (default localhost:5173) to
# make cross-origin requests.  Origins are read from the ALLOWED_ORIGINS
# env var (comma-separated string) and parsed by ``settings.cors_origins``.
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,  # Parsed list from ALLOWED_ORIGINS env var
    allow_credentials=True,  # Allow cookies / Authorization headers
    allow_methods=["*"],  # Allow all HTTP methods (GET, POST, PUT, DELETE, etc.)
    allow_headers=["*"],  # Allow all request headers
)

# ---------------------------------------------------------------------------
# Router registration — each router handles a distinct domain area.
# Routers define their own URL prefixes and tags internally.
# ---------------------------------------------------------------------------
app.include_router(approval.router)  # /approvals — approval workflow
app.include_router(auth.router)  # /auth — login, registration, token refresh
app.include_router(users.router)  # /users — user management
app.include_router(personnel.router)  # /personnel — farm worker records
app.include_router(plantation.router)  # /plantations — plantation/crop tracking
app.include_router(locations_router)  # /locations — location search and resolve
app.include_router(expense.router)  # /expenses — expense tracking
app.include_router(settings_route.router)  # /settings — application settings
app.include_router(consumable.router)  # /consumables — consumable items and purchases
app.include_router(consumable.categories_router)  # /consumable-categories
app.include_router(vehicle.router)  # /vehicles — vehicle management
app.include_router(batch.router)  # /batches — batch CRUD + genealogy
app.include_router(transformation.router)  # /transformations — transformation CRUD
app.include_router(types_router)  # /transformation-types — lookup
app.include_router(sale.router)  # /sales — sales CRUD + approval
app.include_router(customer.router)  # /customers — customer search + create
app.include_router(dashboard.router)  # /dashboard — aggregations
app.include_router(reports.router)  # /reports — analytics for reports page
app.include_router(general.router)  # /general — shared/utility endpoints
app.include_router(weather_google.router)  # /api/weather — pass-through to Google API
app.include_router(
    location_weather_router
)  # /api/weather — location-centric cached weather
app.include_router(invite_router)  # /invites — invite code management
app.include_router(onboarding_router)  # /onboarding — wizard step tracking
app.include_router(demo_router)  # /demo — demo-mode registration + config


# Root endpoint
@app.get("/")
def read_root():
    """Root endpoint - API health check."""
    return {
        "message": "Welcome to FastAPI Backend",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "docs": "/api/docs",
    }


# Health check endpoint
@app.get("/health")
def health_check():
    """Health check endpoint for monitoring."""
    return {"status": "healthy"}


@app.get("/connection")
def root():
    """Database connectivity check — executes ``SELECT 1`` to verify the
    PostgreSQL connection is alive.  Useful during deployment debugging."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        print(result.scalar())


if __name__ == "__main__":
    # Convenience entry point: ``python -m app.main``
    # Hot-reload is enabled automatically when ENVIRONMENT=development.
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development",
    )
