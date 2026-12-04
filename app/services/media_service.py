from enum import Enum as PythonEnum

import cloudinary
import cloudinary.uploader
from cloudinary.exceptions import Error as CloudinaryError
from fastapi import HTTPException, UploadFile

from app.core.config import settings

ALLOWED_IMAGE_CONTENT_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024


class WorkoutImageSlot(str, PythonEnum):
    START = "start"
    END = "end"


def _is_cloudinary_configured() -> bool:
    return bool(
        settings.CLOUDINARY_CLOUD_NAME
        and settings.CLOUDINARY_API_KEY
        and settings.CLOUDINARY_API_SECRET
    )


def _configure_cloudinary() -> None:
    if not _is_cloudinary_configured():
        raise HTTPException(503, "El servicio de almacenamiento de imágenes no está configurado")
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True,
    )


def _has_valid_image_signature(content: bytes) -> bool:
    if content.startswith(b"\xff\xd8\xff"):
        return True
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return True
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return True
    return False


def _build_public_id(workout_id: int, slot: WorkoutImageSlot) -> tuple[str, str]:
    folder = f"{settings.CLOUDINARY_UPLOAD_FOLDER.strip('/')}/{workout_id}"
    return folder, slot.value


def is_cloudinary_url(url: str | None) -> bool:
    return bool(url and "res.cloudinary.com" in url)


def upload_workout_image(file: UploadFile, workout_id: int, slot: WorkoutImageSlot) -> str:
    if file.content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise HTTPException(422, "Formato de imagen no soportado. Usa JPEG, PNG o WebP")

    file.file.seek(0)
    content = file.file.read(MAX_IMAGE_SIZE_BYTES + 1)
    if not content:
        raise HTTPException(422, "El archivo de imagen está vacío")
    if len(content) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(413, "La imagen supera el tamaño máximo permitido de 5 MB")
    if not _has_valid_image_signature(content):
        raise HTTPException(422, "El archivo no corresponde a una imagen válida (JPEG, PNG o WebP)")

    _configure_cloudinary()
    folder, public_id = _build_public_id(workout_id, slot)

    try:
        result = cloudinary.uploader.upload(
            content,
            folder=folder,
            public_id=public_id,
            overwrite=True,
            invalidate=True,
            resource_type="image",
            format="webp",
            transformation=[{"width": 512, "height": 512, "crop": "limit", "quality": "auto"}],
        )
    except CloudinaryError as exc:
        raise HTTPException(502, "Error al subir la imagen al servicio de almacenamiento") from exc

    secure_url = result.get("secure_url")
    if not secure_url:
        raise HTTPException(502, "El servicio de almacenamiento no devolvió una URL válida")
    return str(secure_url)


def delete_workout_image(workout_id: int, slot: WorkoutImageSlot, current_url: str | None = None) -> None:
    if not is_cloudinary_url(current_url) or not _is_cloudinary_configured():
        return
    _configure_cloudinary()
    folder, public_id = _build_public_id(workout_id, slot)
    try:
        cloudinary.uploader.destroy(f"{folder}/{public_id}", resource_type="image", invalidate=True)
    except CloudinaryError:
        return
