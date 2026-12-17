import base64
from django.core.files.base import ContentFile

# ...existing code...
import base64
import uuid
from django.core.files.base import ContentFile

def base64_to_image(value):
    if not value:
        return None

    # already uploaded file (multipart)
    if hasattr(value, "read"):
        return value

    if not isinstance(value, str):
        return None

    raw = value.strip()
    if not raw:
        return None

    header = ""
    encoded = raw

    # data URI format: data:image/png;base64,AAAA...
    if "," in raw:
        header, encoded = raw.split(",", 1)

    try:
        decoded = base64.b64decode(encoded)
    except Exception:
        return None

    ext = "jpg"
    if "data:image/" in header:
        try:
            ext = header.split(";")[0].split("/")[1].lower()
            if ext == "jpeg":
                ext = "jpg"
        except Exception:
            ext = "jpg"

    return ContentFile(decoded, name=f"{uuid.uuid4().hex}.{ext}")





