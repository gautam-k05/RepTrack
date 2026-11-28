
import cv2
import time
import threading

from config import CAMERA_INDEX
from ..core.pose_detector import PoseDetector


class CameraManager:

    def __init__(self, workout_manager):

        self.workout_manager = workout_manager

        self.camera = None
        self.detector = None

        self.thread = None
        self.stop_event = threading.Event()

        self.lock = threading.Lock()

        self.running = False
        self.latest_frame = None
        self.latest_status = None
        self.error = None

        self.camera_index = CAMERA_INDEX


    # =====================================
    # START CAMERA
    # =====================================

    def start(self, camera_index=None):

        with self.lock:

            if self.running:
                raise RuntimeError(
                    "Camera is already running."
                )

            if camera_index is not None:
                self.camera_index = camera_index

            self.camera = cv2.VideoCapture(
                self.camera_index
            )

            if not self.camera.isOpened():

                self.camera.release()
                self.camera = None

                raise RuntimeError(
                    "Could not open webcam. "
                    "Check your camera connection."
                )

            # Set webcam resolution
            self.camera.set(
                cv2.CAP_PROP_FRAME_WIDTH,
                640
            )

            self.camera.set(
                cv2.CAP_PROP_FRAME_HEIGHT,
                480
            )

            self.stop_event.clear()

            self.latest_frame = None
            self.latest_status = None
            self.error = None

            self.running = True

            self.thread = threading.Thread(
                target=self._process_camera,
                daemon=True,
                name="RepTrackCamera"
            )

            self.thread.start()

        print("[CAMERA] Camera started.")

        return {
            "message": "Camera started",
            "camera_index": self.camera_index
        }


    # =====================================
    # CAMERA PROCESSING LOOP
    # =====================================

    def _process_camera(self):

        try:

            # Initialize MediaPipe detector
            self.detector = PoseDetector()

            while not self.stop_event.is_set():

                success, frame = self.camera.read()

                if not success:
                    raise RuntimeError(
                        "Could not read frame from webcam."
                    )

                # Mirror the webcam image
                frame = cv2.flip(frame, 1)

                # Generate timestamp in milliseconds
                timestamp_ms = (
                    time.perf_counter_ns() // 1_000_000
                )

                # Detect body landmarks
                landmarks = self.detector.detect(
                    frame,
                    timestamp_ms
                )

                # Process landmarks through WorkoutManager
                status = self.workout_manager.process_landmarks(
                    landmarks
                )

                if status is None:
                    status = self.workout_manager.get_status()

                # Draw skeleton if a pose was detected
                if landmarks is not None:

                    self.detector.draw_skeleton(
                        frame,
                        landmarks
                    )

                # Draw workout information
                self._draw_workout_info(
                    frame,
                    status
                )

                # Encode frame as JPEG for frontend streaming
                success, encoded_frame = cv2.imencode(
                    ".jpg",
                    frame,
                    [
                        int(cv2.IMWRITE_JPEG_QUALITY),
                        80
                    ]
                )

                if success:

                    with self.lock:

                        self.latest_frame = (
                            encoded_frame.tobytes()
                        )

                        self.latest_status = status

        except Exception as error:

            self.error = str(error)

            print(
                "[CAMERA ERROR]",
                self.error
            )

        finally:

            # Release MediaPipe resources
            if self.detector is not None:

                self.detector.close()
                self.detector = None

            # Release webcam
            if self.camera is not None:

                self.camera.release()
                self.camera = None

            with self.lock:
                self.running = False

            print("[CAMERA] Camera stopped.")


    # =====================================
    # DRAW WORKOUT INFORMATION
    # =====================================

    def _draw_workout_info(self, frame, status):

        reps = status.get("reps", 0)

        exercise = status.get(
            "exercise",
            "No exercise selected"
        )

        form_status = status.get(
            "form_status",
            "WAITING"
        )

        cv2.putText(
            frame,
            f"Exercise: {exercise}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"Reps: {reps}",
            (20, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Form: {form_status}",
            (20, 115),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2
        )


    # =====================================
    # GET LATEST CAMERA FRAME
    # =====================================

    def get_latest_frame(self):

        with self.lock:
            return self.latest_frame


    # =====================================
    # GET LATEST WORKOUT STATUS
    # =====================================

    def get_status(self):

        with self.lock:

            if self.latest_status is None:
                return self.workout_manager.get_status()

            return self.latest_status.copy()


    # =====================================
    # GET CAMERA ERROR
    # =====================================

    def get_error(self):

        return self.error


    # =====================================
    # STOP CAMERA
    # =====================================

    def stop(self):

        self.stop_event.set()

        if self.thread is not None:

            self.thread.join(timeout=5)

        if self.running:

            raise RuntimeError(
                "Camera processing did not stop within 5 seconds."
            )

        print("[CAMERA] Camera released.")

        return {
            "message": "Camera stopped"
        }
