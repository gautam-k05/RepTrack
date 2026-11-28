
import time


class LateralRaiseCounter:

    def __init__(self):

        self.reps = 0
        self.state = "WAITING"

        self.form_status = "WAITING"

        self.left_max_angle = 0
        self.right_max_angle = 0

        self.rep_start_time = None
        self.rep_times = []

        self.start_angle = 25
        self.raise_angle = 65
        self.correct_angle = 80

        self.minimum_rep_duration = 0.5

    def update(self, left_angle, right_angle):

        if left_angle is None or right_angle is None:
            return False

        if not (0 <= left_angle <= 180):
            return False

        if not (0 <= right_angle <= 180):
            return False

        current_time = time.perf_counter()

        if self.state == "WAITING":

            if (
                left_angle <= self.start_angle
                and right_angle <= self.start_angle
            ):
                self.state = "DOWN"

            return False

        elif self.state == "DOWN":

            if (
                left_angle > self.raise_angle
                or right_angle > self.raise_angle
            ):

                self.state = "RAISING"

                self.rep_start_time = current_time

                self.left_max_angle = left_angle
                self.right_max_angle = right_angle

        elif self.state == "RAISING":

            self.left_max_angle = max(
                self.left_max_angle,
                left_angle
            )

            self.right_max_angle = max(
                self.right_max_angle,
                right_angle
            )

            if (
                left_angle <= self.start_angle
                and right_angle <= self.start_angle
            ):

                duration = current_time - self.rep_start_time

                if duration >= self.minimum_rep_duration:

                    self.reps += 1

                    self.rep_times.append(duration)

                    if (
                        self.left_max_angle >= self.correct_angle
                        and self.right_max_angle >= self.correct_angle
                    ):
                        self.form_status = "CORRECT"
                    else:
                        self.form_status = "INCORRECT"

                    print(
                        f"Rep: {self.reps} | "
                        f"Form: {self.form_status} | "
                        f"Left max: {self.left_max_angle:.1f} | "
                        f"Right max: {self.right_max_angle:.1f}"
                    )

                    self.state = "DOWN"

                    self.rep_start_time = None

                    self.left_max_angle = 0
                    self.right_max_angle = 0

                    return True

                self.state = "DOWN"
                self.rep_start_time = None
                self.left_max_angle = 0
                self.right_max_angle = 0

        return False

    def get_average_rep_time(self):

        if not self.rep_times:
            return 0

        return sum(self.rep_times) / len(self.rep_times)
