
from fastapi import FastAPI

app = FastAPI(
    title="E-commerce AI Support Agent",
    description="A voice-first AI agent for e-commerce post-purchase support.",
    version="0.1.0",
)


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
