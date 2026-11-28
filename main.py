
import cv2
import time

from config import CAMERA_INDEX
from pose_detector import PoseDetector
from geometry import get_situp_angle
from backend.core.counters.situp_counter import SitupCounter
from backend.core.voice_feedback import VoiceFeedback


def main():

    # Initialize webcam
    cap = cv2.VideoCapture(CAMERA_INDEX)

    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    # Initialize pose detector
    detector = PoseDetector()

    # Initialize sit-up counter
    counter = SitupCounter()

    # Initialize voice feedback
    voice = VoiceFeedback()
    voice.start()
    voice.speak("Sit ups workout started")

    print("Sit-up counter started.")
    print("Press Q to quit.")

    try:

        while True:

            ret, frame = cap.read()

            if not ret:
                print("Error: Could not read webcam frame.")
                break

            # Flip frame for mirror view
            frame = cv2.flip(frame, 1)

            # Generate timestamp for MediaPipe
            timestamp_ms = int(time.perf_counter() * 1000)

            # Detect pose landmarks
            landmarks = detector.detect(frame, timestamp_ms)

            angle = None

            if landmarks is not None:

                # Draw pose skeleton
                detector.draw_skeleton(frame, landmarks)

                # Calculate shoulder-hip-knee angle
                angle = get_situp_angle(landmarks)

            # Update sit-up counter
            rep_completed = counter.update(angle)

            # Announce completed repetition
            if rep_completed:

                print(
                    f"Sit-ups: {counter.reps} | "
                    f"Form: {counter.form_status}"
                )

                voice.speak(
                    f"Rep {counter.reps}. "
                    f"{counter.form_status.lower()} form."
                )

            # Display repetition count
            cv2.putText(
                frame,
                f"Sit-ups: {counter.reps}",
                (30, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

            # Display angle
            angle_text = (
                f"Angle: {angle:.1f}"
                if angle is not None
                else "Angle: Not detected"
            )

            cv2.putText(
                frame,
                angle_text,
                (30, 95),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
            )

            # Display current state
            cv2.putText(
                frame,
                f"State: {counter.state}",
                (30, 135),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2
            )

            # Display form status
            cv2.putText(
                frame,
                f"Form: {counter.form_status}",
                (30, 175),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )

            cv2.imshow("AI Sit-up Form Checker", frame)

            # Quit when Q is pressed
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    finally:

        cap.release()
        cv2.destroyAllWindows()

        detector.close()
        voice.shutdown()

        print("Sit-up workout ended.")
        print(f"Total sit-ups: {counter.reps}")


if __name__ == "__main__":
    main()
