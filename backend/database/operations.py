from datetime import datetime, timedelta
from sqlalchemy import func
from .connection import SessionLocal
from .models import WorkoutSession, ExerciseRecord, RepHistory

VALID_EXERCISES = {"Squats", "Push-ups", "Bicep Curls", "Lateral Raises", "Jumping Jacks", "Sit-ups"}

def start_session():
    db = SessionLocal()
    try:
        session = WorkoutSession()
        db.add(session); db.commit(); db.refresh(session)
        return session.session_id
    except Exception:
        db.rollback(); raise
    finally: db.close()

def start_exercise(session_id, exercise_name):
    db = SessionLocal()
    try:
        if exercise_name not in VALID_EXERCISES: raise ValueError("Unsupported exercise")
        session = db.query(WorkoutSession).filter_by(session_id=session_id).first()
        if session is None: raise ValueError("Workout session not found")
        if session.status != "active": raise ValueError("Workout session is not active")
        exercise = ExerciseRecord(session_id=session_id, exercise_name=exercise_name)
        db.add(exercise); db.commit(); db.refresh(exercise)
        return exercise.record_id
    except Exception:
        db.rollback(); raise
    finally: db.close()

def log_repetition(record_id, form_status):
    db = SessionLocal()
    try:
        exercise = db.query(ExerciseRecord).filter_by(record_id=record_id).first()
        if exercise is None: raise ValueError("Exercise record not found")
        session = db.query(WorkoutSession).filter_by(session_id=exercise.session_id).first()
        if session is None or session.status != "active": raise ValueError("Workout session is not active")
        if exercise.end_time is not None: raise ValueError("Exercise has already ended")
        form_status = form_status.upper()
        if form_status not in {"CORRECT", "INCORRECT"}: raise ValueError("Form status must be CORRECT or INCORRECT")
        rep_number = exercise.total_reps + 1
        db.add(RepHistory(record_id=record_id, rep_number=rep_number, form_status=form_status))
        exercise.total_reps += 1
        if form_status == "CORRECT": exercise.correct_reps += 1
        else: exercise.incorrect_reps += 1
        session.total_reps += 1
        db.commit()
        return rep_number
    except Exception:
        db.rollback(); raise
    finally: db.close()

def finish_exercise(record_id):
    db = SessionLocal()
    try:
        exercise = db.query(ExerciseRecord).filter_by(record_id=record_id).first()
        if exercise is None: raise ValueError("Exercise record not found")
        if exercise.end_time is not None: return exercise.duration
        exercise.end_time = datetime.now()
        exercise.duration = int((exercise.end_time - exercise.start_time).total_seconds())
        session = db.query(WorkoutSession).filter_by(session_id=exercise.session_id).first()
        if session is not None: session.exercises_completed += 1
        db.commit(); return exercise.duration
    except Exception:
        db.rollback(); raise
    finally: db.close()

def finish_session(session_id):
    db = SessionLocal()
    try:
        session = db.query(WorkoutSession).filter_by(session_id=session_id).first()
        if session is None: raise ValueError("Workout session not found")
        if session.status == "completed": return session.duration
        now = datetime.now()
        for exercise in session.exercises:
            if exercise.end_time is None:
                exercise.end_time = now
                exercise.duration = int((now - exercise.start_time).total_seconds())
                session.exercises_completed += 1
        session.end_time = now
        session.duration = int((now - session.start_time).total_seconds())
        session.status = "completed"
        db.commit(); return session.duration
    except Exception:
        db.rollback(); raise
    finally: db.close()

def get_workout_history():
    db = SessionLocal()
    try:
        sessions = db.query(WorkoutSession).filter_by(status="completed").order_by(WorkoutSession.start_time.desc()).all()
        return [{"session_id": s.session_id, "start_time": s.start_time.isoformat(),
                 "end_time": s.end_time.isoformat() if s.end_time else None,
                 "duration": s.duration, "total_reps": s.total_reps,
                 "exercises_completed": s.exercises_completed} for s in sessions]
    finally: db.close()

def get_dashboard_stats():
    db = SessionLocal()
    try:
        completed = db.query(WorkoutSession).filter_by(status="completed")
        return {"total_sessions": completed.count(),
                "total_reps": db.query(func.coalesce(func.sum(WorkoutSession.total_reps), 0)).filter_by(status="completed").scalar(),
                "total_duration_seconds": db.query(func.coalesce(func.sum(WorkoutSession.duration), 0)).filter_by(status="completed").scalar(),
                "total_exercises": db.query(func.coalesce(func.sum(WorkoutSession.exercises_completed), 0)).filter_by(status="completed").scalar()}
    finally: db.close()

def get_progress_report(days=30):
    db = SessionLocal()
    try:
        cutoff = datetime.now() - timedelta(days=days) if days else None
        query = db.query(WorkoutSession).filter_by(status="completed")
        if cutoff: query = query.filter(WorkoutSession.start_time >= cutoff)
        sessions = query.order_by(WorkoutSession.start_time.desc()).all()
        ids = [s.session_id for s in sessions]
        exercises = db.query(ExerciseRecord).filter(ExerciseRecord.session_id.in_(ids)).all() if ids else []
        record_ids = [e.record_id for e in exercises]
        reps = db.query(RepHistory).filter(RepHistory.record_id.in_(record_ids)).all() if record_ids else []
        correct = sum(r.form_status == "CORRECT" for r in reps)
        incorrect = sum(r.form_status == "INCORRECT" for r in reps)
        by_exercise = {}
        for e in exercises:
            item = by_exercise.setdefault(e.exercise_name, {"exercise_name": e.exercise_name, "sessions": 0, "reps": 0, "correct_reps": 0, "incorrect_reps": 0, "duration_seconds": 0})
            item["sessions"] += 1; item["reps"] += e.total_reps or 0
            item["correct_reps"] += e.correct_reps or 0; item["incorrect_reps"] += e.incorrect_reps or 0
            item["duration_seconds"] += e.duration or 0
        daily = {}
        for s in sessions:
            key = s.start_time.date().isoformat()
            item = daily.setdefault(key, {"date": key, "sessions": 0, "reps": 0})
            item["sessions"] += 1; item["reps"] += s.total_reps or 0
        total_logged = correct + incorrect
        return {
            "period_days": days,
            "summary": {"sessions": len(sessions), "reps": sum(s.total_reps or 0 for s in sessions),
                        "exercises": sum(s.exercises_completed or 0 for s in sessions),
                        "duration_seconds": sum(s.duration or 0 for s in sessions),
                        "correct_reps": correct, "incorrect_reps": incorrect,
                        "form_accuracy_percent": round(correct / total_logged * 100, 1) if total_logged else None},
            "daily_activity": sorted(daily.values(), key=lambda x: x["date"]),
            "exercise_breakdown": sorted(by_exercise.values(), key=lambda x: x["reps"], reverse=True),
            "recent_sessions": [{"session_id": s.session_id, "date": s.start_time.isoformat(),
                                 "duration_seconds": s.duration or 0, "reps": s.total_reps or 0,
                                 "exercises": s.exercises_completed or 0} for s in sessions[:10]]
        }
    finally: db.close()

def clear_all_progress():
    db = SessionLocal()
    try:
        deleted_reps = db.query(RepHistory).delete(synchronize_session=False)
        deleted_exercises = db.query(ExerciseRecord).delete(synchronize_session=False)
        deleted_sessions = db.query(WorkoutSession).delete(synchronize_session=False)
        db.commit()
        return {"deleted_sessions": deleted_sessions, "deleted_exercises": deleted_exercises, "deleted_repetitions": deleted_reps}
    except Exception:
        db.rollback(); raise
    finally: db.close()
