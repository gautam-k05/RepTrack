
import time


class BicepCurlCounter:

    def __init__(self):

        self.reps = 0
        self.state = "WAITING"

        self.form_status = "WAITING"

        self.left_min_angle = 180
        self.right_min_angle = 180

        self.rep_start_time = None
        self.rep_times = []

        self.start_angle = 130
        self.return_angle = 145

        # Both arms must bend below this angle
        # to qualify as participating in the rep.
        self.activation_angle = 120

        # Basic full-curl depth threshold
        self.correct_depth_threshold = 70

        self.minimum_rep_duration = 0.5

    def update(self, left_angle, right_angle):

        # Both arms must be visible
        if left_angle is None or right_angle is None:
            return False

        current_time = time.perf_counter()

        if not (35 <= left_angle <= 180):
            return False

        if not (35 <= right_angle <= 180):
            return False

        # Wait until both arms are extended
        if self.state == "WAITING":

            if (
                left_angle >= self.return_angle
                and right_angle >= self.return_angle
            ):
                self.state = "EXTENDED"

            return False

        # Start a new bilateral curl
        if self.state == "EXTENDED":

            if (
                left_angle < self.start_angle
                or right_angle < self.start_angle
            ):

                self.state = "CURLING"

                self.rep_start_time = current_time

                self.left_min_angle = left_angle
                self.right_min_angle = right_angle

        # Track both arms throughout the curl
        elif self.state == "CURLING":

            self.left_min_angle = min(
                self.left_min_angle,
                left_angle
            )

            self.right_min_angle = min(
                self.right_min_angle,
                right_angle
            )

            # Both arms must return to the extended position
            if (
                left_angle >= self.return_angle
                and right_angle >= self.return_angle
            ):

                duration = current_time - self.rep_start_time

                # Verify that both arms actually participated
                left_used = (
                    self.left_min_angle <= self.activation_angle
                )

                right_used = (
                    self.right_min_angle <= self.activation_angle
                )

                if left_used and right_used and duration >= self.minimum_rep_duration:

                    self.reps += 1

                    self.rep_times.append(duration)

                    # Both arms must achieve sufficient curl depth
                    if (
                        self.left_min_angle <= self.correct_depth_threshold
                        and self.right_min_angle <= self.correct_depth_threshold
                    ):
                        self.form_status = "CORRECT"
                    else:
                        self.form_status = "INCORRECT"

                    print(
                        f"Rep: {self.reps} | "
                        f"Form: {self.form_status} | "
                        f"Left minimum: {self.left_min_angle:.1f} | "
                        f"Right minimum: {self.right_min_angle:.1f}"
                    )

                    self.state = "EXTENDED"

                    self.rep_start_time = None

                    self.left_min_angle = 180
                    self.right_min_angle = 180

                    return True

                # Reset after an incomplete or one-arm movement
                self.state = "EXTENDED"

                self.rep_start_time = None

                self.left_min_angle = 180
                self.right_min_angle = 180

        return False

    def get_average_rep_time(self):

        if not self.rep_times:
            return 0

        return sum(self.rep_times) / len(self.rep_times)
