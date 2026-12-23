from app.api.users import router as users_router
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import get_db, check_database_connection

from app.api.auth import router as auth_router
from app.api.analytics import router as analytics_router
from app.api.quotations import router as quotations_router
from app.api.assistant import router as assistant_router
from app.api.instructions import router as instructions_router


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Enterprise AI Sales Assistant API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(analytics_router)
app.include_router(quotations_router)
app.include_router(assistant_router)
app.include_router(instructions_router)
app.include_router(users_router)

@app.get("/")
def root():
    return {
        "message": "Enterprise AI Sales Assistant is running",
        "status": "ok",
    }


@app.get("/health")
def health(db: Session = Depends(get_db)):
    if not check_database_connection():
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )

    return {
        "status": "healthy",
        "database": "connected",
    }
