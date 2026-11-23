"""
Files for "Trouver un exercice": a photo, an image from the gallery, or a document.

read_upload(f) -> (text, image) where image is (base64, media_type) or None.
- Images go to the model as they are.
- PDF: the text of the first pages; a scanned PDF (no text) sends its first page's picture instead.
- Word (.docx) and plain text: their text.
Nothing is stored: the file is read in memory and dropped.
"""
import base64
import io
import re
import zipfile

IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}
MAX_BYTES = 10 * 1024 * 1024
MAX_TEXT = 2000
PDF_PAGES = 3


class UploadError(Exception):
    """code: 'type' | 'size' | 'empty'"""
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _kind(f):
    ctype = (f.content_type or '').lower()
    name = (f.name or '').lower()
    if ctype in IMAGE_TYPES:
        return 'image', ctype
    if ctype == 'application/pdf' or name.endswith('.pdf'):
        return 'pdf', ctype
    if name.endswith('.docx') or 'wordprocessingml' in ctype:
        return 'docx', ctype
    if ctype == 'text/plain' or name.endswith('.txt'):
        return 'txt', ctype
    return None, ctype


def _clean(text):
    return re.sub(r'\s+', ' ', text or '').strip()[:MAX_TEXT]


def _pdf(data):
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    pages = reader.pages[:PDF_PAGES]
    text = _clean(' '.join((p.extract_text() or '') for p in pages))
    if len(text) >= 20:
        return text, None
    # scanned: the picture of the first page
    for p in pages:
        for img in getattr(p, 'images', []):
            name = (img.name or '').lower()
            media = 'image/png' if name.endswith('.png') else 'image/jpeg' if name.endswith(('.jpg', '.jpeg')) else None
            if media and img.data:
                return text, (base64.b64encode(img.data).decode('ascii'), media)
    raise UploadError('empty')


def _docx(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = z.read('word/document.xml').decode('utf-8', 'ignore')
    xml = re.sub(r'</w:p>', '\n', xml)
    return _clean(re.sub(r'<[^>]+>', '', xml))


def read_upload(f):
    kind, ctype = _kind(f)
    if not kind:
        raise UploadError('type')
    if f.size > MAX_BYTES:
        raise UploadError('size')
    data = f.read()
    try:
        if kind == 'image':
            return '', (base64.b64encode(data).decode('ascii'), ctype)
        if kind == 'pdf':
            return _pdf(data)
        text = _docx(data) if kind == 'docx' else _clean(data.decode('utf-8', 'ignore'))
    except UploadError:
        raise
    except Exception:
        raise UploadError('empty')
    if not text:
        raise UploadError('empty')
    return text, None
