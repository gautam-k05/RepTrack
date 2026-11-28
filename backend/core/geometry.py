
import numpy as np

from config import MIN_VISIBILITY


def calculate_angle(point1, point2, point3):
    """
    Calculate the angle formed by three points.

    Example:
    Hip -> Knee -> Ankle

    The knee is the middle point.
    """

    a = np.array(point1, dtype=float)
    b = np.array(point2, dtype=float)
    c = np.array(point3, dtype=float)

    vector1 = a - b
    vector2 = c - b

    norm1 = np.linalg.norm(vector1)
    norm2 = np.linalg.norm(vector2)

    if norm1 == 0 or norm2 == 0:
        return None

    cosine_angle = np.dot(vector1, vector2) / (
        norm1 * norm2
    )

    cosine_angle = np.clip(
        cosine_angle,
        -1.0,
        1.0
    )

    angle = np.degrees(
        np.arccos(cosine_angle)
    )

    return angle


def get_landmark_visibility(landmark):
    """
    Get landmark visibility.

    If visibility is unavailable, treat the
    landmark as having default visibility.
    """

    value = getattr(landmark, "visibility", 1.0)

    if value is None:
        return 0.0

    return float(value)


def get_knee_angle(landmarks):
    """
    Calculate the knee angle of the more visible leg.

    Left:
    Hip = 23
    Knee = 25
    Ankle = 27

    Right:
    Hip = 24
    Knee = 26
    Ankle = 28
    """

    left_indices = [23, 25, 27]
    right_indices = [24, 26, 28]

    def get_visibility(indices):

        return min(
            get_landmark_visibility(landmarks[i])
            for i in indices
        )

    left_visibility = get_visibility(left_indices)
    right_visibility = get_visibility(right_indices)

    # Select the more visible leg.
    if left_visibility >= right_visibility:

        indices = left_indices
        side = "Left"
        confidence = left_visibility

    else:

        indices = right_indices
        side = "Right"
        confidence = right_visibility

    if confidence < MIN_VISIBILITY:
        return None, side

    # Normalized landmark coordinates.
    hip = [
        landmarks[indices[0]].x,
        landmarks[indices[0]].y
    ]

    knee = [
        landmarks[indices[1]].x,
        landmarks[indices[1]].y
    ]

    ankle = [
        landmarks[indices[2]].x,
        landmarks[indices[2]].y
    ]

    angle = calculate_angle(
        hip,
        knee,
        ankle
    )

    return angle, side




from config import MIN_VISIBILITY


def get_elbow_angle(landmarks):

    left_ids = [11, 13, 15]   # Shoulder, elbow, wrist
    right_ids = [12, 14, 16]

    def check_arm(ids):

        points = [landmarks[i] for i in ids]

        # All three landmarks must be confidently detected
        visibility = min(
            get_landmark_visibility(point)
            for point in points
        )

        if visibility < 0.65:
            return None

        # Reject landmarks outside the camera frame
        for point in points:
            if not (0 <= point.x <= 1 and 0 <= point.y <= 1):
                return None

        shoulder, elbow, wrist = points

        angle = calculate_angle(
            (shoulder.x, shoulder.y),
            (elbow.x, elbow.y),
            (wrist.x, wrist.y)
        )

        return angle

    left_angle = check_arm(left_ids)
    right_angle = check_arm(right_ids)

    # Neither arm is sufficiently visible
    if left_angle is None and right_angle is None:
        return None, None

    # Use the available arm
    if left_angle is not None and right_angle is None:
        return left_angle, "LEFT"

    if right_angle is not None and left_angle is None:
        return right_angle, "RIGHT"

    # Both arms visible: select the arm with better landmark visibility
    left_visibility = min(
        get_landmark_visibility(landmarks[i])
        for i in left_ids
    )

    right_visibility = min(
        get_landmark_visibility(landmarks[i])
        for i in right_ids
    )

    if left_visibility >= right_visibility:
        return left_angle, "LEFT"

    return right_angle, "RIGHT"


def get_both_elbow_angles(landmarks):

    left_ids = [11, 13, 15]
    right_ids = [12, 14, 16]

    def calculate_arm_angle(ids):

        points = [landmarks[i] for i in ids]

        visibility = min(
            get_landmark_visibility(point)
            for point in points
        )

        if visibility < 0.65:
            return None

        for point in points:
            if not (0 <= point.x <= 1 and 0 <= point.y <= 1):
                return None

        shoulder, elbow, wrist = points

        return calculate_angle(
            (shoulder.x, shoulder.y),
            (elbow.x, elbow.y),
            (wrist.x, wrist.y)
        )

    left_angle = calculate_arm_angle(left_ids)
    right_angle = calculate_arm_angle(right_ids)

    return left_angle, right_angle


def get_lateral_raise_angles(landmarks):

    left_ids = [11, 13, 15]
    right_ids = [12, 14, 16]

    def calculate_arm_angle(ids):

        points = [landmarks[i] for i in ids]

        visibility = min(
            get_landmark_visibility(point)
            for point in points
        )

        if visibility < 0.65:
            return None

        for point in points:
            if not (0 <= point.x <= 1 and 0 <= point.y <= 1):
                return None

        shoulder, elbow, wrist = points

        # Angle between upper arm and downward vertical direction
        vertical_point = (
            shoulder.x,
            shoulder.y + 0.2
        )

        angle = calculate_angle(
            vertical_point,
            (shoulder.x, shoulder.y),
            (elbow.x, elbow.y)
        )

        return angle

    left_angle = calculate_arm_angle(left_ids)
    right_angle = calculate_arm_angle(right_ids)

    return left_angle, right_angle


def get_jumping_jack_features(landmarks):

    required_ids = [11, 12, 15, 16, 23, 24, 27, 28]

    # Check visibility of all required landmarks
    for landmark_id in required_ids:

        landmark = landmarks[landmark_id]

        if get_landmark_visibility(landmark) < 0.65:
            return None

        if not (0 <= landmark.x <= 1 and 0 <= landmark.y <= 1):
            return None

    left_shoulder = landmarks[11]
    right_shoulder = landmarks[12]

    left_wrist = landmarks[15]
    right_wrist = landmarks[16]

    left_hip = landmarks[23]
    right_hip = landmarks[24]

    left_ankle = landmarks[27]
    right_ankle = landmarks[28]

    # Both hands must rise above their respective shoulders
    arms_up = (
        left_wrist.y < left_shoulder.y - 0.05
        and right_wrist.y < right_shoulder.y - 0.05
    )

    # Both hands must return below their respective shoulders
    arms_down = (
        left_wrist.y > left_shoulder.y + 0.05
        and right_wrist.y > right_shoulder.y + 0.05
    )

    # Calculate foot separation relative to hip width
    hip_width = abs(left_hip.x - right_hip.x)

    if hip_width < 0.02:
        return None

    ankle_distance = abs(left_ankle.x - right_ankle.x)

    foot_separation_ratio = ankle_distance / hip_width

    legs_apart = foot_separation_ratio >= 1.5

    legs_together = foot_separation_ratio <= 1.15

    return {
        "arms_up": arms_up,
        "arms_down": arms_down,
        "legs_apart": legs_apart,
        "legs_together": legs_together,
        "foot_ratio": foot_separation_ratio
    }

def get_situp_angle(landmarks):
    """
    Calculates the torso-to-thigh angle using the more visible side.

    Landmarks:
    Shoulder -> Hip -> Knee
    """

    left_ids = [11, 23, 25]
    right_ids = [12, 24, 26]

    def calculate_side_angle(ids):
        shoulder_id, hip_id, knee_id = ids

        points = [landmarks[i] for i in ids]

        # Check visibility
        if any(point.visibility < 0.65 for point in points):
            return None

        # Check landmark coordinates
        if any(
            not (0 <= point.x <= 1 and 0 <= point.y <= 1)
            for point in points
        ):
            return None

        shoulder = points[0]
        hip = points[1]
        knee = points[2]

        return calculate_angle(
            (shoulder.x, shoulder.y),
            (hip.x, hip.y),
            (knee.x, knee.y)
        )

    left_angle = calculate_side_angle(left_ids)
    right_angle = calculate_side_angle(right_ids)

    if left_angle is None and right_angle is None:
        return None

    if left_angle is None:
        return right_angle

    if right_angle is None:
        return left_angle

    # Select the side with better landmark visibility
    left_visibility = sum(landmarks[i].visibility for i in left_ids)
    right_visibility = sum(landmarks[i].visibility for i in right_ids)

    return left_angle if left_visibility >= right_visibility else right_angle