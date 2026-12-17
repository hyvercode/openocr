import base64
import io

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class ImageValidationError(Exception):
    pass


def validate_and_process_image(file_content: bytes) -> str:
    if not file_content:
        raise ImageValidationError("Empty image file.")

    if len(file_content) > settings.max_image_bytes:
        raise ImageValidationError(
            f"File size exceeds {settings.MAX_IMAGE_MB:g}MB limit."
        )

    try:
        with Image.open(io.BytesIO(file_content)) as img:
            image_format = (img.format or "").upper()
            if image_format not in ALLOWED_FORMATS:
                raise ImageValidationError(
                    f"Unsupported image format: {img.format or 'unknown'}. "
                    f"Allowed: {', '.join(sorted(ALLOWED_FORMATS))}."
                )

            if img.width * img.height > settings.MAX_IMAGE_PIXELS:
                raise ImageValidationError("Image resolution is too large.")

            img.load()
            processed = ImageOps.exif_transpose(img)

            if image_format == "JPEG" and processed.mode not in ("RGB", "L"):
                processed = processed.convert("RGB")

            buffer = io.BytesIO()
            processed.save(buffer, format=image_format)
            return base64.b64encode(buffer.getvalue()).decode("ascii")
    except ImageValidationError:
        raise
    except UnidentifiedImageError as exc:
        raise ImageValidationError("Unsupported or corrupt image file.") from exc
    except (OSError, ValueError) as exc:
        raise ImageValidationError("Failed to process image.") from exc
