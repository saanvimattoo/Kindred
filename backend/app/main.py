
from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.api.routes.customers import router as customers_router
from app.api.routes.orders import router as orders_router
from app.api.routes.shipments import router as shipments_router


app = FastAPI(
    title="E-commerce AI Support Agent",
    description="A voice-first AI agent for e-commerce post-purchase support.",
    version="0.1.0",
)

app.include_router(customers_router)
app.include_router(orders_router)
app.include_router(shipments_router)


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
