
import time

from config import (
    SQUAT_START_ANGLE,
    SQUAT_BOTTOM_ANGLE,
    SQUAT_RISING_ANGLE,
    SQUAT_STANDING_ANGLE,
    CORRECT_DEPTH_THRESHOLD
)


class SquatCounter:

    def __init__(self):

        self.reps = 0

        self.state = "STANDING"

        self.form_status = "WAITING"

        self.rep_start_time = None

        self.minimum_knee_angle = 180

        self.rep_times = []

        self.correct_depth_threshold = (
            CORRECT_DEPTH_THRESHOLD
        )

    def update(self, knee_angle):
        """
        Update squat state using the current knee angle.

        Returns True when a complete repetition is detected.
        Otherwise returns False.
        """

        if knee_angle is None:
            return False

        current_time = time.perf_counter()

        # -----------------------------------------------
        # STATE 1: STANDING
        # -----------------------------------------------

        if self.state == "STANDING":

            if knee_angle < SQUAT_START_ANGLE:

                self.state = "DESCENDING"

                self.rep_start_time = current_time

                self.minimum_knee_angle = knee_angle

        # -----------------------------------------------
        # STATE 2: DESCENDING
        # -----------------------------------------------

        elif self.state == "DESCENDING":

            self.minimum_knee_angle = min(
                self.minimum_knee_angle,
                knee_angle
            )

            if knee_angle <= SQUAT_BOTTOM_ANGLE:

                self.state = "BOTTOM"

            # Also allow shallow squats to be counted.
            elif (
                knee_angle >=
                self.minimum_knee_angle + SQUAT_RISING_ANGLE
            ):

                self.state = "ASCENDING"

        # -----------------------------------------------
        # STATE 3: BOTTOM
        # -----------------------------------------------

        elif self.state == "BOTTOM":

            self.minimum_knee_angle = min(
                self.minimum_knee_angle,
                knee_angle
            )

            # Detect that the user has started rising.
            if (
                knee_angle >=
                self.minimum_knee_angle + SQUAT_RISING_ANGLE
            ):

                self.state = "ASCENDING"

        # -----------------------------------------------
        # STATE 4: ASCENDING
        # -----------------------------------------------

        elif self.state == "ASCENDING":

            self.minimum_knee_angle = min(
                self.minimum_knee_angle,
                knee_angle
            )

            # Complete repetition after returning to standing.
            if knee_angle >= SQUAT_STANDING_ANGLE:

                self.reps += 1

                # Calculate repetition duration.
                duration = (
                    current_time - self.rep_start_time
                )

                self.rep_times.append(duration)

                # Basic form evaluation.
                if (
                    self.minimum_knee_angle
                    <= self.correct_depth_threshold
                ):

                    self.form_status = "CORRECT"

                else:

                    self.form_status = "INCORRECT"

                # Debug information.
                print(
                    f"Rep: {self.reps} | "
                    f"Form: {self.form_status} | "
                    f"Duration: {duration:.2f}s"
                )

                # Reset for the next repetition.
                self.state = "STANDING"

                self.rep_start_time = None

                self.minimum_knee_angle = 180

                # Notify main.py that a rep was completed.
                return True

        return False

    def get_average_rep_time(self):
        """
        Calculate average repetition duration.
        """

        if not self.rep_times:
            return 0

        return sum(self.rep_times) / len(self.rep_times)
