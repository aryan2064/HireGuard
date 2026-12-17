from io import BytesIO
from PIL import Image, ImageDraw
from app.services.ocr import extract_image

def test_installed_tesseract_extracts_image_text():
    image = Image.new('RGB', (900, 180), 'white')
    ImageDraw.Draw(image).text((30, 60), 'URGENT PAYMENT REQUIRED', fill='black')
    buffer = BytesIO(); image.save(buffer, format='PNG')
    result = extract_image(buffer.getvalue(), 'image/png')
    assert 'PAYMENT' in result['text'].upper()
