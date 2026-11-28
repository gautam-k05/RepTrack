import time
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from ..schemas import ExerciseStart
from ..database.operations import get_workout_history, get_dashboard_stats, get_progress_report, clear_all_progress

router = APIRouter(prefix="/api", tags=["Workout API"])

def get_managers(request):
    return request.app.state.workout_manager, request.app.state.camera_manager

@router.get("/exercises")
def get_exercises():
    return {"exercises": ["Squats", "Push-ups", "Bicep Curls", "Lateral Raises", "Jumping Jacks", "Sit-ups"]}

@router.post("/sessions")
def create_session(request: Request):
    try: session_id = request.app.state.workout_manager.start_session()
    except RuntimeError as error: raise HTTPException(status_code=409, detail=str(error))
    return {"message": "Workout session started", "session_id": session_id}

@router.post("/sessions/{session_id}/exercises")
def create_exercise(session_id: int, data: ExerciseStart, request: Request):
    workout_manager, camera_manager = get_managers(request)
    if workout_manager.session_id != session_id: raise HTTPException(status_code=409, detail="This is not the active workout session.")
    if camera_manager.running: raise HTTPException(status_code=409, detail="An exercise is already running. Stop it before changing exercises.")
    try:
        result = workout_manager.start_exercise(data.exercise_name)
        try: camera_result = camera_manager.start()
        except Exception:
            workout_manager.finish_exercise(); raise
        return {"message": "Exercise started and camera is running", **result, "camera": camera_result}
    except (ValueError, RuntimeError) as error: raise HTTPException(status_code=400, detail=str(error))

@router.post("/exercises/finish")
def finish_exercise(request: Request):
    workout_manager, camera_manager = get_managers(request)
    if workout_manager.record_id is None: raise HTTPException(status_code=409, detail="There is no active exercise to finish.")
    try:
        if camera_manager.running: camera_manager.stop()
        return {"message": "Exercise completed", "duration_seconds": workout_manager.finish_exercise()}
    except RuntimeError as error: raise HTTPException(status_code=500, detail=str(error))

@router.post("/sessions/{session_id}/finish")
def finish_session(session_id: int, request: Request):
    workout_manager, camera_manager = get_managers(request)
    if workout_manager.session_id != session_id: raise HTTPException(status_code=409, detail="This is not the active workout session.")
    try:
        if camera_manager.running: camera_manager.stop()
        return {"message": "Workout session completed", **workout_manager.finish_session()}
    except RuntimeError as error: raise HTTPException(status_code=500, detail=str(error))

@router.get("/workout/status")
def workout_status(request: Request):
    workout_manager, camera_manager = get_managers(request)
    return {**camera_manager.get_status(), "session_id": workout_manager.session_id,
            "session_active": workout_manager.session_id is not None,
            "exercise_active": workout_manager.record_id is not None,
            "camera_running": camera_manager.running, "camera_error": camera_manager.get_error()}

@router.get("/camera/stream")
def camera_stream(request: Request):
    _, camera_manager = get_managers(request)
    def generate_frames():
        while camera_manager.running:
            frame = camera_manager.get_latest_frame()
            if frame is None: time.sleep(0.05); continue
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
            time.sleep(0.03)
    return StreamingResponse(generate_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

@router.get("/history")
def workout_history(): return get_workout_history()

@router.get("/dashboard")
def dashboard(): return get_dashboard_stats()

@router.get("/progress")
def progress_report(days: int = 30):
    if days not in (7, 30, 90, 0): raise HTTPException(status_code=400, detail="days must be 7, 30, 90, or 0 (all time)")
    return get_progress_report(days if days else None)

@router.delete("/progress")
def reset_progress(request: Request):
    workout_manager, camera_manager = get_managers(request)
    if workout_manager.session_id is not None or workout_manager.record_id is not None or camera_manager.running:
        raise HTTPException(status_code=409, detail="Finish the active workout and stop the camera before clearing progress.")
    try: return {"message": "All workout progress has been permanently deleted.", **clear_all_progress()}
    except Exception as error: raise HTTPException(status_code=500, detail=f"Could not clear workout progress: {error}")
