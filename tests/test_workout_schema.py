import pytest
from pydantic import ValidationError

from app.models.workout_model import ExerciseType
from app.schemas.workout_schema import WorkoutCreate, WorkoutResponse, WorkoutUpdate


def test_creation_preserves_database_defaults_and_trims_name():
    payload = WorkoutCreate(name="  Squat  ", type=ExerciseType.DYNAMIC, created_by=1)
    assert payload.name == "Squat"
    assert payload.type is ExerciseType.DYNAMIC
    assert payload.model_dump() == {
        "name": "Squat", "description": None, "type": ExerciseType.DYNAMIC,
        "is_bodyweight": False, "allow_positive_ballast": True,
        "allow_negative_ballast": False, "public": False, "state": True,
        "image_start_url": None, "image_end_url": None, "created_by": 1,
    }


@pytest.mark.parametrize("changes", [
    {"name": ""}, {"name": "   "}, {"name": "x" * 201},
    {"type": "INVALID"}, {"created_by": 0},
    {"allow_negative_ballast": True}, {"id": 5},
    {"image_start_url": "ftp://example.com/a.webp"},
    {"image_start_url": "javascript:alert(1)"},
    {"image_end_url": "   "},
    {"image_end_url": "https://example.com/" + "a" * 500},
])
def test_creation_rejects_invalid_input(changes):
    with pytest.raises(ValidationError):
        WorkoutCreate.model_validate({"name": "Squat", "type": "DINAMICO", "created_by": 1} | changes)


def test_creation_accepts_valid_image_urls():
    payload = WorkoutCreate(
        name="Bench Press",
        type=ExerciseType.DYNAMIC,
        created_by=1,
        image_start_url="  https://example.com/start.webp  ",
        image_end_url="https://example.com/end.webp",
    )
    assert payload.image_start_url == "https://example.com/start.webp"
    assert payload.image_end_url == "https://example.com/end.webp"


def test_creation_allows_optional_creator():
    item = WorkoutCreate.model_validate({"name": "Squat", "type": "DINAMICO"})
    assert item.created_by is None


def test_bodyweight_exercise_can_allow_assistance():
    payload = WorkoutCreate(name="Pull-up", type=ExerciseType.DYNAMIC, created_by=1, is_bodyweight=True,
                            allow_negative_ballast=True)
    assert payload.allow_negative_ballast


@pytest.mark.parametrize("field_name",
                         ["name", "type", "created_by", "state", "public", "is_bodyweight", "allow_positive_ballast",
                          "allow_negative_ballast"])
def test_update_rejects_explicit_null(field_name):
    with pytest.raises(ValidationError):
        WorkoutUpdate.model_validate({field_name: None})


def test_update_preserves_omissions_and_allows_clearing_nullable_fields():
    assert WorkoutUpdate().model_dump(exclude_unset=True) == {}
    assert WorkoutUpdate(description=None).model_dump(exclude_unset=True) == {"description": None}
    assert WorkoutUpdate(image_start_url=None, image_end_url=None).model_dump(exclude_unset=True) == {
        "image_start_url": None,
        "image_end_url": None,
    }


def test_response_supports_anonymized_creator():
    result = WorkoutResponse(id=1, name="Plank", type=ExerciseType.ISOMETRIC, created_by=None)
    assert result.created_by is None
    assert "created_at" not in result.model_dump()
