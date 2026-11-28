
import cv2
import mediapipe as mp

from config import (
    MODEL_PATH,
    POSE_DETECTION_CONFIDENCE,
    POSE_PRESENCE_CONFIDENCE,
    POSE_TRACKING_CONFIDENCE
)


# Connections between MediaPipe's 33 landmarks.
POSE_CONNECTIONS = [

    # Face
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8),

    # Shoulders
    (9, 10),
    (11, 12),

    # Left arm
    (11, 13), (13, 15),
    (15, 17), (15, 19), (15, 21),

    # Right arm
    (12, 14), (14, 16),
    (16, 18), (16, 20), (16, 22),

    # Torso
    (11, 23), (12, 24),
    (23, 24),

    # Left leg
    (23, 25), (25, 27),
    (27, 29), (29, 31), (27, 31),

    # Right leg
    (24, 26), (26, 28),
    (28, 30), (30, 32), (28, 32)
]


class PoseDetector:

    def __init__(self):

        # Configure MediaPipe Tasks.
        options = mp.tasks.vision.PoseLandmarkerOptions(

            base_options=mp.tasks.BaseOptions(
                model_asset_path=MODEL_PATH
            ),

            running_mode=mp.tasks.vision.RunningMode.VIDEO,

            num_poses=1,

            min_pose_detection_confidence=
                POSE_DETECTION_CONFIDENCE,

            min_pose_presence_confidence=
                POSE_PRESENCE_CONFIDENCE,

            min_tracking_confidence=
                POSE_TRACKING_CONFIDENCE
        )

        # Initialize the pose detector.
        self.landmarker = (
            mp.tasks.vision.PoseLandmarker
            .create_from_options(options)
        )

        self.last_timestamp_ms = -1

    def detect(self, frame, timestamp_ms):
        """
        Detect body landmarks in a webcam frame.
        """

        # Ensure timestamps are strictly increasing.
        timestamp_ms = max(
            timestamp_ms,
            self.last_timestamp_ms + 1
        )

        self.last_timestamp_ms = timestamp_ms

        # Convert OpenCV BGR frame to RGB.
        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        # Create MediaPipe image.
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        # Perform pose estimation.
        results = self.landmarker.detect_for_video(
            mp_image,
            timestamp_ms
        )

        # Return first person's landmarks.
        if results.pose_landmarks:
            return results.pose_landmarks[0]

        return None

    def draw_skeleton(self, frame, landmarks):
        """
        Draw body landmarks and skeleton connections.
        """

        height, width, _ = frame.shape

        points = []

        # Convert normalized coordinates to pixels.
        for landmark in landmarks:

            x = int(landmark.x * width)
            y = int(landmark.y * height)

            points.append((x, y))

        # Draw connecting lines.
        for start, end in POSE_CONNECTIONS:

            cv2.line(
                frame,
                points[start],
                points[end],
                (0, 255, 0),
                2
            )

        # Draw landmark circles.
        for point in points:

            cv2.circle(
                frame,
                point,
                4,
                (0, 0, 255),
                -1
            )

    def close(self):
        """
        Release MediaPipe resources.
        """

        self.landmarker.close()
