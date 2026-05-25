from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router as api_router
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not settings.USE_MOCKS:
        from app.agents.checkpointer import get_checkpointer

        async with get_checkpointer() as saver:
            app.state.checkpointer = saver
            yield
    else:
        app.state.checkpointer = None
        yield


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")
