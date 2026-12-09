from io import BytesIO

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_FILE = 10 * 1024 * 1024
MAX_BODY = 2 * MAX_FILE + 64 * 1024
MAX_PIXELS = 20_000_000
FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


async def read_upload(upload: UploadFile, label: str):
    if upload.content_type not in FORMATS.values():
        raise HTTPException(415, f"{label} için JPEG, PNG veya WebP seçin.")
    payload = await upload.read(MAX_FILE + 1)
    if len(payload) > MAX_FILE:
        raise HTTPException(413, f"{label} en fazla 10 MB olabilir.")
    return payload


def decode_image(payload: bytes, mime: str, label: str):
    try:
        with Image.open(BytesIO(payload), formats=list(FORMATS)) as source:
            if FORMATS.get(source.format) != mime or getattr(source, "is_animated", False):
                raise HTTPException(415, f"{label} tek kareli bir JPEG, PNG veya WebP olmalıdır.")
            if source.width * source.height > MAX_PIXELS:
                raise HTTPException(413, f"{label} en fazla 20 megapiksel olabilir.")
            if min(source.size) < 32:
                raise HTTPException(422, f"{label} en az 32 × 32 piksel olmalıdır.")
            oriented = ImageOps.exif_transpose(source)
            oriented.thumbnail((1536, 1536), Image.Resampling.LANCZOS)
            if "A" in oriented.getbands() or "transparency" in oriented.info:
                rgba = oriented.convert("RGBA")
                image = Image.new("RGB", rgba.size, "white")
                image.paste(rgba, mask=rgba.getchannel("A"))
            else:
                image = oriented.convert("RGB")
            image.info.clear()
            return image
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise HTTPException(413, f"{label} çözünürlüğü çok yüksek.") from None
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        raise HTTPException(422, f"{label} okunamadı. Geçerli bir görsel yükleyin.") from None
