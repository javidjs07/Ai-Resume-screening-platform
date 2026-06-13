from fastapi import APIRouter

from app.api.v1.endpoints import auth, users, resumes, jobs, scoring, dashboard

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(resumes.router, prefix="/resumes", tags=["Resumes"])
api_router.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])
api_router.include_router(scoring.router, prefix="/scoring", tags=["ATS Scoring"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
