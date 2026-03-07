from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.camera.router import router as camera_router
from src.auth.router import router as auth_router
from src.event.router import router as event_router
from src.ws.router import router as ws_router
from src.core.storage import storage
from src.person.router import router as person_router
from src.core.qdrant import qdrant
from src.face.router import router as face_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Vòng đời ứng dụng:
    - Trước yield: startup logic
    - Sau yield: shutdown logic
    """
    # === STARTUP ===
    print("🚀 Starting MiniVMS API...")
    await storage.connect()
    await qdrant.connect()
    print("MinIO + Qdrant connected")
    yield  
    # === SHUTDOWN ===
    print("🛑 Shutting down MiniVMS API...")


app = FastAPI(
    title="MiniVMS API",
    description="Mini Video Management System",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(camera_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(event_router, prefix="/api/v1")
app.include_router(ws_router)
app.include_router(person_router, prefix="/api/v1")
app.include_router(face_router, prefix="/api/v1")