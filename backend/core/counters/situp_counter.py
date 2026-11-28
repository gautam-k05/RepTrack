
import time


class SitupCounter:

    def __init__(self):
        self.reps = 0
        self.state = "WAITING"

        self.top_frames = 0
        self.bottom_frames = 0

        self.min_angle = 180
        self.rep_start_time = None

        self.form_status = "WAITING"

    def update(self, angle):

        if angle is None:
            return False

        rep_completed = False

        # Initial lying position
        if self.state == "WAITING":

            if angle >= 120:
                self.state = "DOWN"

        # Starting to sit up
        elif self.state == "DOWN":

            if angle < 100:
                self.state = "RISING"
                self.min_angle = angle
                self.rep_start_time = time.time()

        # Moving towards upright position
        elif self.state == "RISING":

            self.min_angle = min(self.min_angle, angle)

            if angle <= 80:
                self.top_frames += 1
            else:
                self.top_frames = 0

            if self.top_frames >= 3:
                self.state = "TOP"
                self.top_frames = 0

        # Reached upright position
        elif self.state == "TOP":

            self.min_angle = min(self.min_angle, angle)

            if angle > 95:
                self.state = "LOWERING"

        # Returning to lying position
        elif self.state == "LOWERING":

            if angle >= 120:
                self.bottom_frames += 1
            else:
                self.bottom_frames = 0

            if self.bottom_frames >= 3:

                duration = time.time() - self.rep_start_time

                if duration >= 0.5:
                    self.reps += 1
                    rep_completed = True

                    if self.min_angle <= 70:
                        self.form_status = "CORRECT"
                    else:
                        self.form_status = "INCORRECT"

                self.state = "DOWN"
                self.bottom_frames = 0
                self.min_angle = 180
                self.rep_start_time = None

        return rep_completed
