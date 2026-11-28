
import os

# Project directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# MediaPipe model location
MODEL_PATH = os.path.join(
    BASE_DIR,
    "models",
    "pose_landmarker_lite.task"
)

# Webcam configuration
CAMERA_INDEX = 0

# MediaPipe confidence thresholds
POSE_DETECTION_CONFIDENCE = 0.5
POSE_PRESENCE_CONFIDENCE = 0.5
POSE_TRACKING_CONFIDENCE = 0.5

# Squat detection thresholds
SQUAT_START_ANGLE = 150
SQUAT_BOTTOM_ANGLE = 135
SQUAT_RISING_ANGLE = 10
SQUAT_STANDING_ANGLE = 160

# Basic form evaluation
CORRECT_DEPTH_THRESHOLD = 100

# Landmark visibility threshold
MIN_VISIBILITY = 0.5

# Voice settings
VOICE_RATE = 175
VOICE_VOLUME = 1.0

# Application window
WINDOW_NAME = "AI Workout Form Checker"
