import pymupdf as fitz
from app.services.documents import extract_pdf

def test_pdf_text_extraction_and_limits():
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), 'Role: Software Intern\nSalary: ₹45,000 per month')
    result = extract_pdf(document.tobytes())
    assert result['pages'] == 1
    assert 'Software Intern' in result['text']
