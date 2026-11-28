# RepTrack --- Workout Tracking & Form Monitoring

RepTrack is a computer-vision-based workout assistant that uses a webcam
to track exercise repetitions and provide real-time feedback. It detects
body pose landmarks, analyses joint and body angles, and uses
exercise-specific logic to recognise repetition movements. Workout
sessions are saved so users can review their activity and progress
through a dashboard.

## Features

-   **Real-time pose detection:** Detects body landmarks from the webcam
    using MediaPipe Pose Landmarker.
-   **Automatic repetition counting:** Tracks repetitions for six
    supported exercises using rule-based state machines.
-   **Exercise-specific form feedback:** Evaluates movement conditions
    where form checks are implemented and displays feedback during a
    workout.
-   **Live workout interface:** Shows the camera feed, detected
    pose/skeleton, selected exercise, repetition count, and workout
    status.
-   **Voice feedback:** Announces workout events and repetition/form
    messages using Windows text-to-speech. Voice feedback runs in the
    backend; the computer running the backend produces the audio.
-   **Workout session management:** Starts and ends sessions and
    individual exercise records.
-   **Progress dashboard:** Displays workout statistics, activity over
    time, exercise breakdown, form accuracy, and recent sessions.
    Supports 7-day, 30-day, 90-day, and all-time views.
-   **Workout history storage:** Saves session, exercise, and
    repetition-level information in a local SQLite database.
-   **Clear progress option:** Allows stored workout progress to be
    cleared through the dashboard, with a confirmation step.

## Supported Exercises

RepTrack currently supports:

1.  **Squats** --- uses knee-angle changes to identify the lowering and
    standing phases.
2.  **Push-ups** --- uses elbow-angle changes to identify repetitions.
3.  **Bicep curls** --- analyses left and right elbow angles to track
    curling movements.
4.  **Lateral raises** --- analyses arm angles to identify raising and
    lowering phases.
5.  **Jumping jacks** --- uses pose-derived body and limb features to
    recognise the open and closed positions.
6.  **Sit-ups** --- uses torso-angle changes to detect the movement
    cycle.

The counters use exercise-specific thresholds and movement states.
Performance and accuracy can vary with camera placement, lighting,
visibility of landmarks, and the user's position.

## Technology Stack

  -----------------------------------------------------------------------
  Area                    Technologies            Purpose
  ----------------------- ----------------------- -----------------------
  Programming language    Python                  Backend, pose
                                                  processing, exercise
                                                  logic, and database
                                                  operations

  Computer vision         OpenCV                  Webcam capture, frame
                                                  processing, drawing,
                                                  and JPEG streaming

  Pose estimation         MediaPipe Pose          Detecting body
                          Landmarker (Lite model) landmarks from video
                                                  frames

  Backend API             FastAPI                 Exposing workout,
                                                  camera, and progress
                                                  functionality

  Real-time communication WebSockets              Sending live workout
                                                  updates to the frontend

  Frontend                HTML, CSS, JavaScript   Workout interface and
                                                  progress dashboard

  Database                SQLite                  Local persistence of
                                                  sessions, exercises,
                                                  and repetitions

  ORM                     SQLAlchemy              Database models,
                                                  relationships, and
                                                  queries

  Voice feedback          Windows SAPI through    Spoken workout
                          `pywin32` (`pythoncom`, announcements
                          `win32com.client`)      
  -----------------------------------------------------------------------

## How It Works

RepTrack follows a webcam-to-feedback processing pipeline:

1.  **Camera input:** OpenCV captures frames from the user's webcam.
2.  **Pose estimation:** Each frame is passed to MediaPipe Pose
    Landmarker, which detects body landmarks such as shoulders, elbows,
    hips, knees, and ankles.
3.  **Geometry calculations:** The project extracts relevant landmarks
    and calculates exercise-specific angles or pose features. For
    example, knee angles are used for squats, elbow angles for push-ups
    and curls, and torso angle for sit-ups.
4.  **Repetition detection:** The relevant measurements are passed to
    the selected exercise counter. Each counter maintains movement
    states (such as the starting, lowering, and completed phases) and
    increments the repetition count when a valid movement cycle is
    completed.
5.  **Feedback and display:** The backend sends workout updates to the
    browser over a WebSocket. The camera feed is streamed separately as
    an MJPEG image stream. The frontend updates the live counters and
    status, while the voice module can announce selected events.
6.  **Workout logging:** Session and exercise events are stored in
    SQLite through SQLAlchemy. Repetition records include the repetition
    number, timestamp, and form status where available.
7.  **Progress analysis:** The dashboard requests aggregated workout
    history and statistics from the backend and presents the user's
    activity and performance over the selected time period.

### High-Level Architecture

``` text
Webcam
  |
  v
OpenCV frame capture
  |
  v
MediaPipe Pose Landmarker
  |
  v
Landmark geometry / angle calculation
  |
  v
Exercise-specific repetition counter
  |
  +------> Voice feedback
  |
  +------> Workout manager ------> SQLite database
  |
  v
FastAPI
  |
  +------> WebSocket workout updates ------> Frontend
  |
  +------> MJPEG camera stream ------------> Frontend
  |
  +------> Progress / history API ---------> Dashboard
```

## Project Structure

``` text
form-check/
├── backend/
│   ├── api/
│   │   ├── routes.py
│   │   └── websocket.py
│   ├── core/
│   │   ├── geometry.py
│   │   ├── pose_detector.py
│   │   ├── voice_feedback.py
│   │   └── counters/
│   │       ├── squat_counter.py
│   │       ├── pushup_counter.py
│   │       ├── bicep_curl_counter.py
│   │       ├── lateral_raise_counter.py
│   │       ├── jumping_jack_counter.py
│   │       └── situp_counter.py
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── operations.py
│   ├── services/
│   │   ├── camera_manager.py
│   │   └── workout_manager.py
│   ├── main.py
│   └── schemas.py
├── frontend/
│   ├── css/
│   │   └── styles.css
│   ├── js/
│   │   └── app.js
│   └── index.html
├── models/
│   └── pose_landmarker_lite.task
├── config.py
├── main.py
└── workouts.db
```

-   `backend/core/` contains pose detection, geometry calculations,
    voice feedback, and exercise counters.
-   `backend/services/` coordinates camera processing and workout state.
-   `backend/api/` exposes HTTP endpoints and the WebSocket connection.
-   `backend/database/` defines the database connection, SQLAlchemy
    models, and persistence operations.
-   `frontend/` contains the browser interface, styles, and client-side
    logic.
-   `models/` stores the MediaPipe task model.
-   `workouts.db` is the local SQLite database and may be created
    automatically when the backend initializes.

## Setup and Running

### Requirements

-   Python 3.13 (or a compatible Python version supported by the
    installed dependencies)
-   Windows for the configured SAPI voice-feedback implementation
-   A webcam
-   The MediaPipe task model at `models/pose_landmarker_lite.task`

Install the project's Python dependencies. If the repository includes a
`requirements.txt`, use:

``` bash
pip install -r requirements.txt
```

If no dependency file is included, install the packages used by the
backend and ensure compatible versions are selected:

``` bash
pip install fastapi "uvicorn[standard]" opencv-python mediapipe sqlalchemy pywin32
```

### Start the Backend

Run this command from the project root:

``` bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The API documentation is available at:

``` text
http://127.0.0.1:8000/docs
```

### Open the Frontend

Open `frontend/index.html` directly in a browser. The frontend connects
to the local backend at `http://127.0.0.1:8000`. Keep the backend
running while using the application.

> **Note:** The direct-file frontend setup relies on the backend's CORS
> configuration allowing the browser's `file://` origin (`null`). If you
> change the backend host or port, update the corresponding API and
> WebSocket addresses in `frontend/js/app.js`.

## Data Storage

RepTrack uses SQLite with SQLAlchemy. Its main records are:

-   **WorkoutSession:** session start/end times, duration, total
    repetitions, number of exercises, and session status.
-   **ExerciseRecord:** exercise name, duration, total repetitions, and
    correct/incorrect repetition counts.
-   **RepHistory:** repetition number, form status, and timestamp for
    each logged repetition.

The records are related so repetitions belong to an exercise record, and
exercise records belong to a workout session. This supports session
history and dashboard summaries without requiring an external database
server.

## Screenshots



  ----------------------------------------------
  Workout interface                              
  ---------------------------------------------- 
  ![RepTrack live workout                        
  screen](docs/screenshots/workout-screen.png)   

  -----------------------------------------------------
  Progress dashboard
  ------------------------------------------------------
  ![RepTrack progress
  dashboard](docs/screenshots/progress-dashboard.png)
  ------------------------------------------------------


## Notes and Limitations

-   Rep counting is based on pose landmarks, geometric measurements, and
    rule-based movement states; it is not a medical or professional
    coaching system.
-   Results depend on camera angle, distance, lighting, clothing, and
    whether the required body landmarks remain visible.
-   Form classification is exercise-specific. Where a counter does not
    implement a detailed form evaluation, the application should not be
    interpreted as providing a complete form assessment.
-   The configured voice engine uses Windows SAPI and requires the
    relevant Windows/`pywin32` environment. Jumping-jack voice
    announcements are intentionally disabled to avoid audio-processing
    lag during fast repetitions.

## Future Improvements

Potential extensions include more robust form analysis, configurable
camera guidance, additional exercises, user profiles, exportable workout
reports, and model-based movement classification.

------------------------------------------------------------------------

**RepTrack** --- real-time workout tracking powered by computer vision.
