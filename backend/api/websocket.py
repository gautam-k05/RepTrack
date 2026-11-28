
import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect


router = APIRouter()


@router.websocket("/api/ws/workout")
async def workout_websocket(websocket: WebSocket):

    await websocket.accept()

    # The WorkoutManager and CameraManager are attached
    # to the FastAPI application during startup.
    workout_manager = websocket.app.state.workout_manager
    camera_manager = websocket.app.state.camera_manager

    try:

        while True:

            status = camera_manager.get_status()

            await websocket.send_json({
                "type": "workout_update",
                "data": status,
                "camera_running": camera_manager.running,
                "camera_error": camera_manager.get_error()
            })

            await asyncio.sleep(0.2)

    except WebSocketDisconnect:

        print("[WEBSOCKET] Client disconnected.")

    except Exception as error:

        print("[WEBSOCKET ERROR]", error)
