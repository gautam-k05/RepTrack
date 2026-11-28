
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey
)

from sqlalchemy.orm import relationship

from .connection import Base


# =====================================
# TABLE 1: WORKOUT SESSIONS
# =====================================

class WorkoutSession(Base):

    __tablename__ = "workout_sessions"

    session_id = Column(Integer, primary_key=True, index=True)

    start_time = Column(DateTime, default=datetime.now)

    end_time = Column(DateTime, nullable=True)

    duration = Column(Integer, default=0)

    total_reps = Column(Integer, default=0)

    exercises_completed = Column(Integer, default=0)

    status = Column(String, default="active")

    # Relationship with exercise records
    exercises = relationship(
        "ExerciseRecord",
        back_populates="session",
        cascade="all, delete-orphan"
    )


# =====================================
# TABLE 2: EXERCISE RECORDS
# =====================================

class ExerciseRecord(Base):

    __tablename__ = "exercise_records"

    record_id = Column(Integer, primary_key=True, index=True)

    session_id = Column(
        Integer,
        ForeignKey("workout_sessions.session_id"),
        nullable=False
    )

    exercise_name = Column(String, nullable=False)

    start_time = Column(DateTime, default=datetime.now)

    end_time = Column(DateTime, nullable=True)

    duration = Column(Integer, default=0)

    total_reps = Column(Integer, default=0)

    correct_reps = Column(Integer, default=0)

    incorrect_reps = Column(Integer, default=0)

    # Relationship with workout session
    session = relationship(
        "WorkoutSession",
        back_populates="exercises"
    )

    # Relationship with repetition history
    repetitions = relationship(
        "RepHistory",
        back_populates="exercise",
        cascade="all, delete-orphan"
    )


# =====================================
# TABLE 3: REPETITION HISTORY
# =====================================

class RepHistory(Base):

    __tablename__ = "rep_history"

    rep_id = Column(Integer, primary_key=True, index=True)

    record_id = Column(
        Integer,
        ForeignKey("exercise_records.record_id"),
        nullable=False
    )

    rep_number = Column(Integer, nullable=False)

    form_status = Column(String, nullable=False)

    timestamp = Column(DateTime, default=datetime.now)

    # Relationship with exercise record
    exercise = relationship(
        "ExerciseRecord",
        back_populates="repetitions"
    )
