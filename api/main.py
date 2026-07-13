"""
FastAPI entry point.

Run locally with:
    uvicorn api.main:app --reload
"""
from dotenv import load_dotenv
load_dotenv()  # reads .env and sets environment variables, before anything else runs

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import dishes, menu

app = FastAPI(title="MenuAI API")

# Allow the Next.js dev server (localhost:3000) to call this API.
# In production, replace "*" with your actual deployed frontend URL.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://menuai-snowy.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(dishes.router)
app.include_router(menu.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}