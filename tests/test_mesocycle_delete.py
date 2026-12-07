from datetime import date
from uuid import uuid4

import pytest
from app.models.training_week_model import TrainingWeekModel
from app.models.workout_model import ExerciseType, WorkoutModel
from app.models.workout_session_model import WorkoutSessionModel
from app.models.workout_set_model import WorkoutSetModel
from tests.conftest import create_auth_headers


@pytest.mark.parametrize("load_weeks", [False, True])
def test_delete_mesocycle_with_weeks_preserves_sessions_and_sets(
    client, db_session, test_mesocycle, test_user, load_weeks
):
    week = TrainingWeekModel(
        mesocycle_id=test_mesocycle.id,
        week_order=1,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 7),
    )
    workout = WorkoutModel(
        name=f"Cascade exercise {uuid4().hex}",
        type=ExerciseType.DYNAMIC,
        created_by=test_user.id,
    )
    db_session.add_all([week, workout])
    db_session.flush()
    session = WorkoutSessionModel(
        user_id=test_user.id,
        week_id=week.id,
        session_date=date(2026, 1, 2),
        status="ABIERTO",
    )
    db_session.add(session)
    db_session.flush()
    workout_set = WorkoutSetModel(
        session_id=session.id,
        exercise_id=workout.id,
        exercise_order=1,
        set_number=1,
        added_weight_kg=20,
        reps=5,
        rir=0,
    )
    db_session.add(workout_set)
    db_session.commit()
    mesocycle_id, week_id = test_mesocycle.id, week.id
    session_id, set_id = session.id, workout_set.id
    if load_weeks:
        assert len(test_mesocycle.training_weeks) == 1
    client.headers.update(create_auth_headers(test_user))

    response = client.delete(f"/mesocycles/{mesocycle_id}")

    assert response.status_code == 204, response.text
    db_session.expire_all()
    assert client.get(f"/mesocycles/{mesocycle_id}").status_code == 404
    assert db_session.get(TrainingWeekModel, week_id) is None
    retained_session = db_session.get(WorkoutSessionModel, session_id)
    assert retained_session is not None
    assert retained_session.week_id is None
    retained_set = db_session.get(WorkoutSetModel, set_id)
    assert retained_set is not None
    assert retained_set.session_id == session_id
    assert retained_set.reps == 5
