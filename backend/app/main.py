from app.api.routes.customers import router as customers_router
from sqlalchemy import text
from app.database import engine
from fastapi import Depends,FastAPI
from sqlalchemy.orm import Session
from app.database import get_db


app = FastAPI(
    title="E-commerce AI Support Agent",
    description="A voice-first AI agent for e-commerce post-purchase support.",
    version="0.1.0",
)
app.include_router(customers_router)


@app.get("/")
def root():
    return {
        "message": "E-commerce AI Support Agent is running!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
@app.get("/health/db")
def database_health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception:
        return {
            "status": "unhealthy",
            "database": "disconnected"
        }