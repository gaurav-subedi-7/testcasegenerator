import io
import logging

logger = logging.getLogger("firstfintech")


def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    """
    Extract plain text content from an uploaded file.
    Supports: .txt, .pdf, .docx
    """
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if ext == "txt":
        return _extract_txt(file_bytes)
    elif ext == "pdf":
        return _extract_pdf(file_bytes)
    elif ext == "docx":
        return _extract_docx(file_bytes)
    else:
        logger.warning(f"Unsupported file type: .{ext}")
        return f"[Unsupported file type: .{ext}]"


def _extract_txt(file_bytes: bytes) -> str:
    """Decode raw bytes as UTF-8 text."""
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1")


def _extract_pdf(file_bytes: bytes) -> str:
    """Extract text from a PDF using PyPDF2."""
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        pages_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)
        return "\n".join(pages_text)
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        return f"[Error extracting PDF: {e}]"


def _extract_docx(file_bytes: bytes) -> str:
    """Extract text from a DOCX using python-docx."""
    try:
        from docx import Document
        doc = Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return f"[Error extracting DOCX: {e}]"
