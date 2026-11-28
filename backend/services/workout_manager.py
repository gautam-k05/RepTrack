from threading import RLock
import time

from ..core.geometry import (
    get_knee_angle,
    get_elbow_angle,
    get_both_elbow_angles,
    get_lateral_raise_angles,
    get_jumping_jack_features,
    get_situp_angle,
)
from ..core.counters.squat_counter import SquatCounter
from ..core.counters.pushup_counter import PushupCounter
from ..core.counters.bicep_curl_counter import BicepCurlCounter
from ..core.counters.lateral_raise_counter import LateralRaiseCounter
from ..core.counters.jumping_jack_counter import JumpingJackCounter
from ..core.counters.situp_counter import SitupCounter
from ..database.operations import (
    start_session as db_start_session,
    start_exercise as db_start_exercise,
    log_repetition,
    finish_exercise as db_finish_exercise,
    finish_session as db_finish_session,
)


class WorkoutManager:
    def __init__(self, voice_feedback=None):
        self.session_id = None
        self.record_id = None
        self.exercise_name = None
        self.counter = None
        self.voice_feedback = voice_feedback
        self.lock = RLock()
        self._last_form_warning = 0.0

        self.exercise_configs = {
            "Squats": {"counter": SquatCounter, "processor": self._process_squat},
            "Push-ups": {"counter": PushupCounter, "processor": self._process_pushup},
            "Bicep Curls": {"counter": BicepCurlCounter, "processor": self._process_bicep_curl},
            "Lateral Raises": {"counter": LateralRaiseCounter, "processor": self._process_lateral_raise},
            "Jumping Jacks": {"counter": JumpingJackCounter, "processor": self._process_jumping_jack},
            "Sit-ups": {"counter": SitupCounter, "processor": self._process_situp},
        }

    def _speak(self, message):
        if self.voice_feedback is not None:
            self.voice_feedback.speak(message)

    def start_session(self):
        with self.lock:
            if self.session_id is not None:
                raise RuntimeError("A workout session is already active.")
            self.session_id = db_start_session()
            self.record_id = self.exercise_name = self.counter = None
            print(f"[WORKOUT] Session started: {self.session_id}")
            self._speak("Workout session started. Choose your exercise.")
            return self.session_id

    def start_exercise(self, exercise_name):
        with self.lock:
            if self.session_id is None:
                raise RuntimeError("Start a workout session first.")
            if exercise_name not in self.exercise_configs:
                raise ValueError(f"Unsupported exercise: {exercise_name}")
            if self.record_id is not None:
                raise RuntimeError("Finish the current exercise before starting another.")

            config = self.exercise_configs[exercise_name]
            record_id = db_start_exercise(self.session_id, exercise_name)
            self.counter = config["counter"]()
            self.record_id = record_id
            self.exercise_name = exercise_name
            self._last_form_warning = 0.0
            print(f"[WORKOUT] Exercise started: {exercise_name}")
            self._speak(f"Starting {exercise_name}.")
            return {"record_id": record_id, "exercise": exercise_name}

    def _process_squat(self, landmarks):
        angle, side = get_knee_angle(landmarks)
        return self.counter.update(angle), angle

    def _process_pushup(self, landmarks):
        angle, side = get_elbow_angle(landmarks)
        return self.counter.update(angle), angle

    def _process_bicep_curl(self, landmarks):
        left_angle, right_angle = get_both_elbow_angles(landmarks)
        completed = self.counter.update(left_angle, right_angle)
        return completed, {"left_angle": left_angle, "right_angle": right_angle}

    def _process_lateral_raise(self, landmarks):
        left_angle, right_angle = get_lateral_raise_angles(landmarks)
        completed = self.counter.update(left_angle, right_angle)
        return completed, {"left_angle": left_angle, "right_angle": right_angle}

    def _process_jumping_jack(self, landmarks):
        features = get_jumping_jack_features(landmarks)
        return self.counter.update(features), features

    def _process_situp(self, landmarks):
        angle = get_situp_angle(landmarks)
        return self.counter.update(angle), angle

    def process_landmarks(self, landmarks):
        with self.lock:
            if self.counter is None:
                return None
            if landmarks is None:
                return self.get_status()

            processor = self.exercise_configs[self.exercise_name]["processor"]
            completed, features = processor(landmarks)
            rep_saved = False
            saved_rep_number = None

            if completed:
                form_status = self.counter.form_status
                saved_rep_number = log_repetition(self.record_id, form_status)
                rep_saved = True
                print(
                    f"[DATABASE] Saved {self.exercise_name}: Rep {saved_rep_number}, "
                    f"Form: {form_status}"
                )
                # Jumping jacks are deliberately excluded: their fast cadence can
                # make spoken announcements lag behind the movement.
                if self.exercise_name != "Jumping Jacks":
                    self._speak(f"{saved_rep_number} repetitions.")

            form_status = str(self.counter.form_status).upper()
            now = time.monotonic()
            if form_status in {"INCORRECT", "POOR", "BAD"} and now - self._last_form_warning >= 5:
                self._speak("Check your form.")
                self._last_form_warning = now

            return {
                "session_id": self.session_id,
                "record_id": self.record_id,
                "exercise": self.exercise_name,
                "reps": self.counter.reps,
                "form_status": self.counter.form_status,
                "state": self.counter.state,
                "rep_completed": rep_saved,
                "rep_number": saved_rep_number,
                "features": features,
            }

    def get_status(self):
        if self.counter is None:
            return {
                "session_id": self.session_id,
                "exercise": None,
                "reps": 0,
                "form_status": "WAITING",
                "state": "IDLE",
                "rep_completed": False,
            }
        return {
            "session_id": self.session_id,
            "record_id": self.record_id,
            "exercise": self.exercise_name,
            "reps": self.counter.reps,
            "form_status": self.counter.form_status,
            "state": self.counter.state,
            "rep_completed": False,
        }

    def _finish_current_exercise(self):
        if self.record_id is None:
            return None
        finished_name = self.exercise_name
        duration = db_finish_exercise(self.record_id)
        print(f"[WORKOUT] Exercise finished: {finished_name}")
        self.record_id = self.exercise_name = self.counter = None
        self._speak(f"{finished_name} completed.")
        return duration

    def finish_exercise(self):
        with self.lock:
            if self.record_id is None:
                raise RuntimeError("There is no active exercise to finish.")
            return self._finish_current_exercise()

    def finish_session(self):
        with self.lock:
            if self.session_id is None:
                raise RuntimeError("No active workout session.")
            if self.record_id is not None:
                self._finish_current_exercise()
            finished_session_id = self.session_id
            duration = db_finish_session(finished_session_id)
            self.session_id = self.record_id = self.exercise_name = self.counter = None
            print(f"[WORKOUT] Session completed: {finished_session_id}")
            self._speak("Workout session completed. Great work.")
            return {"session_id": finished_session_id, "duration_seconds": duration}
