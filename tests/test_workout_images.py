from io import BytesIO
from unittest.mock import patch

from cloudinary.exceptions import Error as CloudinaryError
from fastapi import HTTPException, UploadFile
import pytest
from starlette.datastructures import Headers

from app.models.app_user_model import AppUserModel
from app.models.audit_model import AuditAction, AuditModel
from app.models.workout_model import WorkoutModel
from app.services import media_service
from app.services.media_service import MAX_IMAGE_SIZE_BYTES, WorkoutImageSlot
from tests.conftest import create_auth_headers

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 32
WEBP_BYTES = b"RIFF\x24\x00\x00\x00WEBP" + b"\x00" * 32


def _make_upload(filename: str, content: bytes, content_type: str) -> UploadFile:
    return UploadFile(
        file=BytesIO(content),
        filename=filename,
        headers=Headers({"content-type": content_type}),
    )


def _create_workout(db, user, **overrides) -> WorkoutModel:
    data = {
        "name": "Custom Curl",
        "type": "DINAMICO",
        "created_by": user.id,
        "public": False,
        "state": True,
    } | overrides
    workout = WorkoutModel(**data)
    db.add(workout)
    db.commit()
    db.refresh(workout)
    return workout


def test_upload_both_images_updates_workout_and_audits(workout_api):
    client, db, user = workout_api
    workout = _create_workout(db, user)

    def fake_upload(file, workout_id, slot):
        return f"https://res.cloudinary.com/demo/image/upload/volumelab/workouts/{workout_id}/{slot.value}.webp"

    with patch("app.controllers.workout_controller.media_service.upload_workout_image", side_effect=fake_upload) as mock_upload:
        response = client.post(
            f"/workouts/{workout.id}/images",
            files={
                "image_start": ("start.png", PNG_BYTES, "image/png"),
                "image_end": ("end.webp", WEBP_BYTES, "image/webp"),
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["image_start_url"].endswith(f"/{workout.id}/start.webp")
    assert body["image_end_url"].endswith(f"/{workout.id}/end.webp")
    assert mock_upload.call_count == 2

    audits = db.query(AuditModel).filter(AuditModel.entity == "workout", AuditModel.record_id == str(workout.id)).all()
    assert len(audits) == 1
    assert audits[0].action == AuditAction.UPDATE


def test_upload_single_image_keeps_other_slot_unchanged(workout_api):
    client, db, user = workout_api
    workout = _create_workout(db, user, image_start_url="https://example.com/original-start.webp")

    with patch(
        "app.controllers.workout_controller.media_service.upload_workout_image",
        return_value="https://res.cloudinary.com/demo/image/upload/v1/end.webp",
    ):
        response = client.post(
            f"/workouts/{workout.id}/images",
            files={"image_end": ("end.jpg", JPEG_BYTES, "image/jpeg")},
        )

    assert response.status_code == 200
    assert response.json()["image_start_url"] == "https://example.com/original-start.webp"
    assert response.json()["image_end_url"] == "https://res.cloudinary.com/demo/image/upload/v1/end.webp"


def test_upload_without_files_returns_422(workout_api):
    client, db, user = workout_api
    workout = _create_workout(db, user)

    response = client.post(f"/workouts/{workout.id}/images")
    assert response.status_code == 422


def test_upload_enforces_ownership_and_admin_access(workout_api):
    client, db, owner = workout_api
    public_workout = _create_workout(db, owner, name="Public Lift", public=True)
    private_workout = _create_workout(db, owner, name="Private Lift", public=False)

    other_client = AppUserModel(
        name="Other",
        email="other-client@example.com",
        password_hash="hash",
        role="CLIENTE",
        status="ACTIVO",
    )
    admin = AppUserModel(
        name="Admin",
        email="admin-img@example.com",
        password_hash="hash",
        role="ADMIN",
        status="ACTIVO",
    )
    db.add_all([other_client, admin])
    db.commit()

    with patch(
        "app.controllers.workout_controller.media_service.upload_workout_image",
        return_value="https://res.cloudinary.com/demo/image/upload/v1/start.webp",
    ) as mock_upload:
        client.headers.update(create_auth_headers(other_client))
        assert client.post(
            f"/workouts/{public_workout.id}/images",
            files={"image_start": ("start.png", PNG_BYTES, "image/png")},
        ).status_code == 403
        assert client.post(
            f"/workouts/{private_workout.id}/images",
            files={"image_start": ("start.png", PNG_BYTES, "image/png")},
        ).status_code == 404
        mock_upload.assert_not_called()

        client.headers.update(create_auth_headers(admin))
        resp = client.post(
            f"/workouts/{private_workout.id}/images",
            files={"image_start": ("start.png", PNG_BYTES, "image/png")},
        )
        assert resp.status_code == 200
        assert mock_upload.call_count == 1


def test_delete_image_slot_clears_field_and_calls_cloudinary_only_for_cloudinary_url(workout_api):
    client, db, user = workout_api
    workout = _create_workout(
        db,
        user,
        image_start_url="https://raw.githubusercontent.com/RepDB/exercise-dataset/main/images/flat/bench-press-start.webp",
        image_end_url="https://res.cloudinary.com/demo/image/upload/v1/volumelab/workouts/1/end.webp",
    )

    with patch("app.services.media_service.cloudinary.uploader.destroy") as mock_destroy, patch(
        "app.services.media_service._is_cloudinary_configured", return_value=True
    ), patch("app.services.media_service._configure_cloudinary"):
        resp_start = client.delete(f"/workouts/{workout.id}/images/start")
        assert resp_start.status_code == 200
        assert resp_start.json()["image_start_url"] is None
        assert resp_start.json()["image_end_url"] is not None
        mock_destroy.assert_not_called()

        resp_end = client.delete(f"/workouts/{workout.id}/images/end")
        assert resp_end.status_code == 200
        assert resp_end.json()["image_end_url"] is None
        mock_destroy.assert_called_once()


def test_delete_invalid_slot_returns_422(workout_api):
    client, db, user = workout_api
    workout = _create_workout(db, user)
    assert client.delete(f"/workouts/{workout.id}/images/middle").status_code == 422


def test_media_service_rejects_invalid_mime_empty_oversize_and_spoofed_bytes():
    with pytest.raises(HTTPException) as exc:
        media_service.upload_workout_image(_make_upload("doc.pdf", b"%PDF-1.4", "application/pdf"), 1, WorkoutImageSlot.START)
    assert exc.value.status_code == 422

    with pytest.raises(HTTPException) as exc:
        media_service.upload_workout_image(_make_upload("empty.png", b"", "image/png"), 1, WorkoutImageSlot.START)
    assert exc.value.status_code == 422

    with pytest.raises(HTTPException) as exc:
        media_service.upload_workout_image(
            _make_upload("huge.png", PNG_BYTES + b"\x00" * MAX_IMAGE_SIZE_BYTES, "image/png"),
            1,
            WorkoutImageSlot.START,
        )
    assert exc.value.status_code == 413

    with pytest.raises(HTTPException) as exc:
        media_service.upload_workout_image(_make_upload("fake.png", b"not-a-real-png", "image/png"), 1, WorkoutImageSlot.START)
    assert exc.value.status_code == 422


def test_media_service_handles_unconfigured_and_cloudinary_errors(monkeypatch):
    monkeypatch.setattr(media_service.settings, "CLOUDINARY_CLOUD_NAME", None)
    with pytest.raises(HTTPException) as exc:
        media_service.upload_workout_image(_make_upload("ok.png", PNG_BYTES, "image/png"), 1, WorkoutImageSlot.START)
    assert exc.value.status_code == 503

    monkeypatch.setattr(media_service.settings, "CLOUDINARY_CLOUD_NAME", "demo")
    monkeypatch.setattr(media_service.settings, "CLOUDINARY_API_KEY", "key")
    monkeypatch.setattr(media_service.settings, "CLOUDINARY_API_SECRET", "secret")

    with patch("app.services.media_service.cloudinary.uploader.upload", side_effect=CloudinaryError("boom")):
        with pytest.raises(HTTPException) as exc:
            media_service.upload_workout_image(_make_upload("ok.jpg", JPEG_BYTES, "image/jpeg"), 1, WorkoutImageSlot.END)
        assert exc.value.status_code == 502

    with patch(
        "app.services.media_service.cloudinary.uploader.upload",
        return_value={"secure_url": "https://res.cloudinary.com/demo/image/upload/v1/volumelab/workouts/7/start.webp"},
    ) as mock_upload:
        url = media_service.upload_workout_image(_make_upload("ok.webp", WEBP_BYTES, "image/webp"), 7, WorkoutImageSlot.START)
        assert url.endswith("/7/start.webp")
        _, kwargs = mock_upload.call_args
        assert kwargs["public_id"] == "start"
        assert kwargs["folder"].endswith("/7")
        assert kwargs["format"] == "webp"
