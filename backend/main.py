"""
Axiom — FastAPI Backend Entry Point.

Wraps the existing workflow/agents logic as REST API endpoints.
"""

import sys
import os

# Add parent directory to path so we can import existing modules
# (workflow, agents, core, config, data, utils)
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# Also ensure the backend directory itself is on the path so `api.routes` resolves
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router

app = FastAPI(
    title="Axiom",
    description="Multi-Agent SAR Narrative Generation API",
    version="1.0.0",
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    return {
        "name": "Axiom API",
        "version": "1.0.0",
        "docs": "/docs",
    }
