
import time


class JumpingJackCounter:

    def __init__(self):

        self.reps = 0
        self.state = "WAITING"

        self.form_status = "WAITING"

        self.rep_start_time = None
        self.rep_times = []

        self.open_frames = 0
        self.required_open_frames = 3

        self.minimum_rep_duration = 0.5

    def update(self, features):

        if features is None:
            return False

        current_time = time.perf_counter()

        arms_up = features["arms_up"]
        arms_down = features["arms_down"]

        legs_apart = features["legs_apart"]
        legs_together = features["legs_together"]

        # Wait for the initial closed position
        if self.state == "WAITING":

            if arms_down and legs_together:
                self.state = "CLOSED"

            return False

        # Start a repetition
        if self.state == "CLOSED":

            if arms_up or legs_apart:

                self.state = "OPENING"

                self.rep_start_time = current_time

                self.open_frames = 0

        # Both arms and legs must reach the open position
        elif self.state == "OPENING":

            if arms_up and legs_apart:

                self.open_frames += 1

                if self.open_frames >= self.required_open_frames:

                    self.state = "OPEN"

            else:

                self.open_frames = 0

        # Wait for both arms and legs to return
        elif self.state == "OPEN":

            if arms_down and legs_together:

                self.state = "CLOSING"

        elif self.state == "CLOSING":

            if arms_up and legs_apart:

                # User has moved back into the open position
                self.state = "OPEN"

            elif arms_down and legs_together:

                duration = current_time - self.rep_start_time

                if duration >= self.minimum_rep_duration:

                    self.reps += 1

                    self.rep_times.append(duration)

                    self.form_status = "CORRECT"

                    print(
                        f"Rep: {self.reps} | "
                        f"Form: {self.form_status} | "
                        f"Duration: {duration:.2f}s"
                    )

                    self.state = "CLOSED"

                    self.rep_start_time = None

                    self.open_frames = 0

                    return True

                self.state = "CLOSED"

                self.rep_start_time = None

                self.open_frames = 0

        return False

    def get_average_rep_time(self):

        if not self.rep_times:
            return 0

        return sum(self.rep_times) / len(self.rep_times)
