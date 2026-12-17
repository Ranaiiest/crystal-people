from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from people.config import WEB_ORIGIN
from people.routes import router

app = FastAPI(title="Crystal People API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[WEB_ORIGIN],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(router)
