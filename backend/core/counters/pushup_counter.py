
import time


class PushupCounter:

    def __init__(self):

        self.reps = 0
        self.state = "WAITING"

        self.form_status = "WAITING"

        self.minimum_elbow_angle = 180

        self.rep_start_time = None
        self.rep_times = []

        # Angle thresholds
        self.start_angle = 150
        self.descending_angle = 140
        self.bottom_angle = 100
        self.return_angle = 150

        # Require a minimum time between repetitions
        self.last_rep_time = 0
        self.rep_cooldown = 0.8

        # Require consecutive valid frames
        self.bottom_frames = 0
        self.required_bottom_frames = 3

    def update(self, elbow_angle):

        if elbow_angle is None:
            return False

        current_time = time.perf_counter()

        # Ignore implausible angle readings
        if elbow_angle < 35 or elbow_angle > 180:
            return False

        # WAITING: Wait for a stable starting position
        if self.state == "WAITING":

            if elbow_angle >= self.start_angle:
                self.state = "UP"

            return False

        # UP: Start a new repetition
        if self.state == "UP":

            if elbow_angle < self.descending_angle:

                self.state = "DOWN"

                self.rep_start_time = current_time

                self.minimum_elbow_angle = elbow_angle

                self.bottom_frames = 0

        # DOWN: Track the lowest elbow angle
        elif self.state == "DOWN":

            self.minimum_elbow_angle = min(
                self.minimum_elbow_angle,
                elbow_angle
            )

            if elbow_angle <= self.bottom_angle:

                self.bottom_frames += 1

                if self.bottom_frames >= self.required_bottom_frames:
                    self.state = "BOTTOM"

            else:
                self.bottom_frames = 0

        # BOTTOM: Wait until the user returns to the top
        elif self.state == "BOTTOM":

            self.minimum_elbow_angle = min(
                self.minimum_elbow_angle,
                elbow_angle
            )

            if elbow_angle >= self.return_angle:

                # Prevent accidental duplicate counting
                if current_time - self.last_rep_time >= self.rep_cooldown:

                    self.reps += 1

                    self.last_rep_time = current_time

                    duration = current_time - self.rep_start_time

                    self.rep_times.append(duration)

                    self.form_status = "CORRECT"

                    print(
                        f"Rep: {self.reps} | "
                        f"Form: {self.form_status} | "
                        f"Duration: {duration:.2f}s"
                    )

                    self.state = "UP"

                    self.rep_start_time = None

                    self.minimum_elbow_angle = 180

                    self.bottom_frames = 0

                    return True

        return False

    def get_average_rep_time(self):

        if not self.rep_times:
            return 0

        return sum(self.rep_times) / len(self.rep_times)
