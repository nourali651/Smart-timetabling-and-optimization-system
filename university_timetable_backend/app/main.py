from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from app.core.database import engine, Base

from app.routers.health import router as health_router
from app.routers.staff_upload import router as staff_upload_router
from app.routers.auth import router as auth_router
from app.routers.dataset import router as dataset_router
from app.routers.import_data import router as import_data_router
from app.routers.timetable import router as timetable_router
from app.routers.student import router as student_router

# =========================================
# NEW IMPORT FOR STUDENT OPTIMIZATION
# =========================================
from app.routers.student_optimizer import (
    router as student_optimizer_router
)

app = FastAPI(
    title="University Timetable Backend",
    description="Backend API for timetable generation",
    version="1.0.0"
)


# =========================================
# DATABASE STARTUP
# =========================================
@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


# =========================================
# CORS
# =========================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================
# ROUTERS
# =========================================

app.include_router(
    health_router,
    prefix="/api",
    tags=["health"]
)

app.include_router(
    staff_upload_router,
    prefix="/api/staff",
    tags=["staff"]
)

app.include_router(
    auth_router,
    prefix="/api/auth",
    tags=["auth"]
)

app.include_router(
    dataset_router,
    prefix="/api/datasets",
    tags=["datasets"]
)

app.include_router(
    import_data_router,
    prefix="/api/import",
    tags=["import"]
)

app.include_router(
    timetable_router,
    prefix="/api/timetable",
    tags=["timetable"]
)

app.include_router(
    student_router,
    prefix="/api",
    tags=["student"]
)

# =========================================
# NEW OPTIMIZATION ROUTER
# =========================================
app.include_router(
    student_optimizer_router,
    prefix="/api",
    tags=["student optimization"]
)


# =========================================
# OPENAPI AUTH
# =========================================
def custom_openapi():

    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    components = openapi_schema.setdefault(
        "components",
        {}
    )

    security_schemes = components.setdefault(
        "securitySchemes",
        {}
    )

    security_schemes["BearerAuth"] = {
        "type": "apiKey",
        "in": "header",
        "name": "Authorization",
        "description": "Enter: Bearer <token>"
    }

    app.openapi_schema = openapi_schema

    return app.openapi_schema


app.openapi = custom_openapi