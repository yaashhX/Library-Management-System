from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import auth, books, borrowings, fines, users, reservations, dashboard


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Library Management System API",
    description="A REST API for managing library operations",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS configuration — allow local development from file:// and localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(books.router)
app.include_router(borrowings.router)
app.include_router(fines.router)
app.include_router(users.router)
app.include_router(reservations.router)
app.include_router(dashboard.router)


@app.get("/")
def root():
    return {"message": "Library Management System API"}


@app.get("/api/health")
def health_check():
    return {"status": "healthy"}
