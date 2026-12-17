from io import BytesIO

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 40

def extract_pdf(content: bytes) -> dict:
    if len(content) > MAX_BYTES:
        raise ValueError('PDF exceeds the 10 MB limit')
    if not content.startswith(b'%PDF'):
        raise ValueError('Only PDF documents are accepted')
    import pymupdf as fitz
    try:
        document = fitz.open(stream=BytesIO(content), filetype='pdf')
        if document.page_count > MAX_PAGES:
            raise ValueError('PDF exceeds the 40 page limit')
        pages = [page.get_text('text') for page in document]
        text = '\n\n'.join(pages).strip()
        if not text:
            raise ValueError('PDF contains no extractable text; upload a screenshot for OCR')
        if len(text)>50000:
            raise ValueError('Extracted text exceeds 50,000 characters. Split the PDF into smaller files.')
        return {'text': text, 'pages': document.page_count}
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('PDF could not be parsed') from exc
