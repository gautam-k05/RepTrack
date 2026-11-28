
from pydantic import BaseModel, Field


class ExerciseStart(BaseModel):
    exercise_name: str = Field(min_length=1)


class RepetitionCreate(BaseModel):
    form_status: str


class SessionResponse(BaseModel):
    session_id: int


class ExerciseResponse(BaseModel):
    record_id: int


class RepetitionResponse(BaseModel):
    rep_number: int
    message: str
