"""Bounded PDF text extraction and in-memory, per-session retrieval.

Uploaded content is never added to curriculum indexes, datasets or model training.
"""
from dataclasses import dataclass
from io import BytesIO
import hashlib
import json
import re
import uuid

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PAGES = 60
MAX_TEXT = 180000
MAX_FILES = 4
REVISION = 'session-pdf-20261118-v1'


class DocumentError(ValueError):
    pass


@dataclass(frozen=True)
class Page:
    number: int
    text: str
    ocr: bool = False
    table_rows: tuple = ()


@dataclass(frozen=True)
class Document:
    id: str
    name: str
    pages: tuple
    total_pages: int
    warnings: tuple


def extract_pdf(name, data, *, permitted=False, ocr=None):
    """Accept authorized bytes. OCR is an explicitly supplied local callback."""
    if not permitted:
        raise DocumentError('Confirm permission to process the uploaded content before extraction.')
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_FILE_BYTES or not data.startswith(b'%PDF-'):
        raise DocumentError('Provide a valid PDF of at most 10 MiB.')
    from pypdf import PdfReader
    try:
        reader = PdfReader(BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise DocumentError('Encrypted PDFs are unsupported. Upload an authorized unencrypted copy.')
        if not 1 <= len(reader.pages) <= MAX_PAGES:
            raise DocumentError('PDFs must contain 1–60 pages.')
        pages, warnings, count = [], [], 0
        for index, page in enumerate(reader.pages):
            text = page.extract_text(extraction_mode='layout') or ''
            used_ocr = False
            if not text.strip() and ocr is not None:
                if index >= 10:
                    warnings.append(f'Page {index+1}: OCR limited to the first ten pages.')
                else:
                    text = ocr(data, index)
                    used_ocr = True
            if not isinstance(text, str):
                raise DocumentError('The local OCR provider returned invalid text.')
            count += len(text)
            if count > MAX_TEXT:
                raise DocumentError('Extracted text exceeds the 180,000 character session-file limit.')
            # Preserve obvious layout rows without inferring table semantics.
            rows = tuple(tuple(c.strip() for c in re.split(r'\s{2,}', line.strip()))
                         for line in text.splitlines() if len(re.split(r'\s{2,}', line.strip())) >= 2)
            if not text.strip():
                warnings.append(f'Page {index+1} contains no extractable text; optional local OCR may be needed.')
            pages.append(Page(index+1, text.strip(), used_ocr, rows[:100]))
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError('The PDF could not be parsed safely as supported text pages.') from exc
    if not any(p.text for p in pages):
        raise DocumentError('No text was extracted. Use a searchable PDF or configure optional local OCR.')
    safe_name = re.sub(r'[\x00-\x1f<>]', '', str(name).replace('\\', '/').split('/')[-1])[:100] or 'Uploaded PDF'
    return Document(hashlib.sha256(data).hexdigest(), safe_name, tuple(pages), len(pages), tuple(warnings))


class TesseractOCR:
    """Optional adapter. Requires separately installed PyMuPDF, pytesseract and Tesseract."""
    def __call__(self, data, page):
        try:
            import fitz
            import pytesseract
            from PIL import Image
            with fitz.open(stream=data, filetype='pdf') as pdf:
                pix = pdf[page].get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
                if pix.width * pix.height > 12000000:
                    raise DocumentError('OCR page exceeds the supported image size.')
                image = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
                return pytesseract.image_to_string(image, timeout=12)
        except DocumentError:
            raise
        except Exception as exc:
            raise DocumentError('Local OCR is unavailable or failed. Install and verify its optional dependencies.') from exc


class SessionDocuments:
    def __init__(self):
        self.session_id = uuid.uuid4().hex
        self.documents = {}
        self.version = 0

    def add(self, document):
        if document.id not in self.documents and len(self.documents) >= MAX_FILES:
            raise DocumentError('Use at most four PDFs per session.')
        if document.id in self.documents:
            return
        self.documents[document.id] = document
        self.version += 1

    def clear(self):
        self.documents.clear()
        self.version += 1

    def signature(self):
        value = [REVISION, self.session_id, self.version, sorted(self.documents)]
        return hashlib.sha256(json.dumps(value).encode()).hexdigest()


class DocumentRetriever:
    """Adapter for the existing answer generator's bounded retrieval interface."""
    is_uploaded = True
    requires_grounding = True

    def __init__(self, session, selected, *, summary=False):
        from sklearn.feature_extraction.text import TfidfVectorizer

        if not selected or any(key not in session.documents for key in selected):
            raise DocumentError('Select at least one available PDF.')
        self.session = session
        self.signature = session.signature()
        self.selected = tuple(sorted(set(selected)))
        self.summary = summary
        self.documents = []
        for key in self.selected:
            doc = session.documents[key]
            for page in doc.pages:
                # Each chunk stays within one page; long tokens cannot expand a context.
                for offset in range(0, len(page.text), 800):
                    text = page.text[offset:offset+800].strip()
                    if text:
                        self.documents.append(dict(id=f'{key}_{page.number}_{offset}', title=doc.name,
                            document_id=key, page=page.number, text=text, subject='Uploaded document',
                            chapter=f'Page {page.number}', sha256=hashlib.sha256(text.encode()).hexdigest()))
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words='english', max_features=10000)
        try:
            self.matrix = self.vectorizer.fit_transform([d['text'] for d in self.documents])
        except ValueError as exc:
            raise DocumentError('The selected PDFs contain no searchable words.') from exc

    def assert_current(self):
        if self.signature != self.session.signature():
            raise DocumentError('Uploaded documents changed. Submit the question again.')

    def retrieve(self, question, subject='', chapter='', top_k=3, budget=3200, **unused):
        from rag_index import prompt_context

        self.assert_current()
        if not isinstance(question, str) or not 1 <= len(question) <= 4000:
            raise DocumentError('Invalid document question.')
        if type(top_k) is not int or not 1 <= top_k <= 3 or type(budget) is not int or not 500 <= budget <= 3600:
            raise DocumentError('Invalid document retrieval limits.')
        scores = (self.matrix @ self.vectorizer.transform([question]).T).toarray().ravel()
        ranked = sorted(range(len(scores)), key=lambda i: (-float(scores[i]), self.documents[i]['id']))
        if self.summary:
            # Spread a bounded summary sample across the selected material.
            count = len(self.documents)
            ranked = list(dict.fromkeys([0, count//2, count-1]))
        evidence = []
        for i in ranked:
            if not self.summary and scores[i] < .12:
                continue
            doc = dict(self.documents[i], citation_id='R'+str(len(evidence)+1), relevance=float(scores[i]))
            if len(prompt_context(evidence+[doc])) > budget:
                continue
            evidence.append(doc)
            if len(evidence) == top_k:
                break
        return dict(origin='uploaded_pdf', evidence=evidence, fingerprint=self.signature,
                    status='retrieved' if evidence else 'no_coverage', index_status='session_memory',
                    coverage=f'{len(evidence)} chunks selected from {len(self.documents)}. '
                             'Summary mode samples material and can omit pages. Uploaded claims require review.',
                    selected_documents=list(self.selected))
