from fastapi import FastAPI

app = FastAPI(
    title="CareerPilot AI",
    description="AI Resume Analyzer & Job Matching System",
    version="1.0.0"
)


@app.get("/")
async def home():
    return {
        "project": "CareerPilot AI",
        "message": "Welcome to CareerPilot AI",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy"
    }