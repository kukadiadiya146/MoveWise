from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import cities, crime, healthcare, transportation, recommendations, advisor, pollution

app = FastAPI(
    title="MoveWise API",
    description="AI-Powered Safe Location & Migration Recommendation System for Indian Cities",
    version="1.0.0",
)

# CORS
origins = settings.CORS_ORIGINS.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(cities.router, prefix="/api/cities", tags=["Cities"])
app.include_router(crime.router, prefix="/api/crime", tags=["Crime"])
app.include_router(healthcare.router, prefix="/api/healthcare", tags=["Healthcare"])
app.include_router(transportation.router, prefix="/api/transportation", tags=["Transportation"])
app.include_router(recommendations.router, prefix="/api/recommendations", tags=["Recommendations"])
app.include_router(advisor.router, prefix="/api/advisor", tags=["AI Advisor"])
app.include_router(pollution.router, prefix="/api/pollution", tags=["Pollution (CPCB/OGD)"])


@app.get("/")
def root():
    return {"message": "MoveWise API is running", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}
