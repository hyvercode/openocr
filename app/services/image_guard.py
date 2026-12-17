import io
import base64
from typing import Tuple
from PIL import Image, ImageOps
import mimetypes

# Allowed MIME types
ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"]
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

def validate_and_process_image(file_content: bytes) -> Tuple[str, str]:
    """
    Validates, strips metadata, and returns base64 encoded image.
    Returns (success_bool, message/data).
    """
    if len(file_content) > MAX_FILE_SIZE:
        return False, "File size exceeds 5MB limit."

    # Validate MIME type using magic bytes via Pillow
    try:
        with Image.open(io.BytesIO(file_content)) as img:
            format_type = img.format.lower()
            if format_type not in ["jpeg", "png", "webp"]:
                return False, f"Unsupported image format: {format_type}"
            
            # Strip EXIF metadata by creating a new image object
            # This ensures zero-retention as we don't save to disk
            processed_img = ImageOps.exif_transpose(img)
            
            # Save to memory buffer
            buffer = io.BytesIO()
            # Use the original format to save
            processed_img.save(buffer, format=format_type)
            
            encoded_string = base64.b64encode(buffer.getvalue()).decode("utf-8")
            return True, encoded_string
    except Exception as e:
        return False, f"Image processing failed: {str(e)}"
