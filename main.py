from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import os
from dotenv import load_dotenv
from pathlib import Path

from database import get_db, init_db
from routers import leads, reports, visuals, boussole, webhooks
from services.twilio_service import TwilioService
from services.meta_service import MetaService

load_dotenv()

app = FastAPI(title="Automatisation Urgente API", version="1.0.0")

# CORS
cors_origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "https://*.netlify.app",  # Netlify
    "https://*.onrender.com",  # Render
]
# Ajoutez votre domaine Netlify spécifique si nécessaire
if os.getenv("FRONTEND_URL"):
    cors_origins.append(os.getenv("FRONTEND_URL"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["webhooks"])
app.include_router(leads.router, prefix="/api/leads", tags=["leads"])
app.include_router(reports.router, prefix="/api/reports", tags=["reports"])
app.include_router(visuals.router, prefix="/api/visuals", tags=["visuals"])
app.include_router(boussole.router, prefix="/api/boussole", tags=["boussole"])

# Static files for generated visuals
uploads_dir = Path("uploads")
uploads_dir.mkdir(exist_ok=True)
visuals_dir = uploads_dir / "visuals"
visuals_dir.mkdir(exist_ok=True)
app.mount("/api/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    init_db()
    print("✅ Database initialized")

@app.get("/")
async def root():
    return {"message": "Automatisation Urgente API", "status": "running"}

@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

