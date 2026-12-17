from io import BytesIO
from pathlib import Path
from functools import lru_cache

MAX_BYTES = 10 * 1024 * 1024
ALLOWED_TYPES = {'image/png', 'image/jpeg', 'image/webp'}

def extract_image(content: bytes, content_type: str) -> dict:
    if content_type not in ALLOWED_TYPES:
        raise ValueError('Only PNG, JPEG, and WebP images are accepted')
    if len(content) > MAX_BYTES:
        raise ValueError('Image exceeds the 10 MB limit')
    try:
        from PIL import Image
        image = Image.open(BytesIO(content))
        if image.format not in {'PNG','JPEG','WEBP'} or image.width * image.height > 16000000:
            raise ValueError('Unsupported image format or dimensions')
        image.verify()
        image = Image.open(BytesIO(content))
    except Exception as exc:
        raise ValueError('Image could not be parsed') from exc
    try:
        import pytesseract
        if not ocr_version():
            raise ImportError()
        text = pytesseract.image_to_string(image, timeout=20).strip()
    except ImportError as exc:
        raise RuntimeError('OCR is unavailable; install Tesseract and pytesseract') from exc
    except Exception as exc:
        raise RuntimeError('OCR engine could not process this image') from exc
    if not text:
        raise ValueError('No text was detected in the image')
    if len(text)>50000:
        raise ValueError('Extracted text exceeds 50,000 characters. Use a smaller screenshot.')
    return {'text': text}


@lru_cache(maxsize=1)
def ocr_version():
    try:
        import pytesseract
        if pytesseract.pytesseract.tesseract_cmd == 'tesseract':
            for base in ('Program Files', 'Program Files (x86)'):
                candidate = Path('C:/') / base / 'Tesseract-OCR' / 'tesseract.exe'
                if candidate.exists():
                    pytesseract.pytesseract.tesseract_cmd = str(candidate)
                    break
        return 'Tesseract ' + str(pytesseract.get_tesseract_version())
    except Exception:
        return None
