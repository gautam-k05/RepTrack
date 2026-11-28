from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database.connection import create_tables
from .database import models  # noqa: F401 - registers SQLAlchemy models
from .api.routes import router
from .api.websocket import router as websocket_router
from .core.voice_feedback import VoiceFeedback
from .services.workout_manager import WorkoutManager
from .services.camera_manager import CameraManager


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()

    # Start the Windows voice engine in the backend process.
    voice_feedback = VoiceFeedback()
    voice_feedback.start()

    workout_manager = WorkoutManager(voice_feedback=voice_feedback)
    camera_manager = CameraManager(workout_manager)

    app.state.voice_feedback = voice_feedback
    app.state.workout_manager = workout_manager
    app.state.camera_manager = camera_manager

    print("RepTrack backend started.")
    print("Database connected successfully.")
    print("Workout, camera, and voice managers initialized.")

    try:
        yield
    finally:
        if camera_manager.running:
            camera_manager.stop()
        voice_feedback.shutdown()
        print("RepTrack backend shutting down.")


app = FastAPI(
    title="RepTrack API",
    description="Workout and Repetition Tracking System",
    version="1.0.0",
    lifespan=lifespan,
)

# Directly opened frontend files send Origin: null.
# Keep the existing local development-server origins too.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "null",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(websocket_router)


@app.get("/")
def home():
    return {
        "application": "RepTrack",
        "status": "Running",
        "message": "Workout Tracking Backend is operational"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy", "database": "SQLite"}
