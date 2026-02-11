"""File parsing utilities for various document formats."""

import io
from pathlib import Path

from docx import Document as DocxDocument
from openpyxl import load_workbook
from pptx import Presentation
from PyPDF2 import PdfReader
from striprtf.striprtf import rtf_to_text

from src.app.core.exceptions import FileParsingError, UnsupportedFileTypeError


def extract_text_from_pdf(content: bytes) -> str:
    """Extract text content from a PDF file.

    Args:
        content: Raw bytes of the PDF file.

    Returns:
        Extracted text content.

    Raises:
        FileParsingError: If PDF parsing fails.
    """
    try:
        reader = PdfReader(io.BytesIO(content))
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n".join(text_parts)
    except Exception as e:
        raise FileParsingError(f"Failed to parse PDF: {e}") from e


def extract_text_from_docx(content: bytes) -> str:
    """Extract text content from a DOCX file.

    Args:
        content: Raw bytes of the DOCX file.

    Returns:
        Extracted text content.

    Raises:
        FileParsingError: If DOCX parsing fails.
    """
    try:
        doc = DocxDocument(io.BytesIO(content))
        text_parts = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    text_parts.append(row_text)
        return "\n".join(text_parts)
    except Exception as e:
        raise FileParsingError(f"Failed to parse DOCX: {e}") from e


def extract_text_from_txt(content: bytes) -> str:
    """Extract text content from a plain text file.

    Args:
        content: Raw bytes of the text file.

    Returns:
        Extracted text content.

    Raises:
        FileParsingError: If text decoding fails.
    """
    # Try common encodings
    encodings = ["utf-8", "utf-16", "latin-1", "cp1252"]
    for encoding in encodings:
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise FileParsingError("Failed to decode text file with any supported encoding")


def extract_text_from_rtf(content: bytes) -> str:
    """Extract text content from an RTF file.

    Args:
        content: Raw bytes of the RTF file.

    Returns:
        Extracted text content.

    Raises:
        FileParsingError: If RTF parsing fails.
    """
    try:
        text = content.decode("utf-8", errors="ignore")
        return rtf_to_text(text)
    except Exception as e:
        raise FileParsingError(f"Failed to parse RTF: {e}") from e


def extract_text_from_xlsx(content: bytes) -> str:
    """Extract text content from an Excel XLSX file.

    Args:
        content: Raw bytes of the Excel file.

    Returns:
        Extracted text content.

    Raises:
        FileParsingError: If Excel parsing fails.
    """
    try:
        workbook = load_workbook(io.BytesIO(content), data_only=True)
        text_parts = []
        for sheet in workbook.worksheets:
            text_parts.append(f"--- Sheet: {sheet.title} ---")
            for row in sheet.iter_rows(values_only=True):
                row_values = [str(cell) for cell in row if cell is not None]
                if row_values:
                    text_parts.append(" | ".join(row_values))
        return "\n".join(text_parts)
    except Exception as e:
        raise FileParsingError(f"Failed to parse Excel file: {e}") from e


def extract_text_from_pptx(content: bytes) -> str:
    """Extract text content from a PowerPoint PPTX file.

    Args:
        content: Raw bytes of the PowerPoint file.

    Returns:
        Extracted text content.

    Raises:
        FileParsingError: If PowerPoint parsing fails.
    """
    try:
        prs = Presentation(io.BytesIO(content))
        text_parts = []
        for slide_num, slide in enumerate(prs.slides, 1):
            text_parts.append(f"--- Slide {slide_num} ---")
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    text_parts.append(shape.text)
        return "\n".join(text_parts)
    except Exception as e:
        raise FileParsingError(f"Failed to parse PowerPoint: {e}") from e


def extract_text_from_file(content: bytes, filename: str) -> str:
    """Extract text from a file based on its extension.

    Args:
        content: Raw bytes of the file.
        filename: Original filename to determine file type.

    Returns:
        Extracted text content.

    Raises:
        UnsupportedFileTypeError: If file type is not supported.
        FileParsingError: If parsing fails.
    """
    extension = Path(filename).suffix.lower()

    extractors = {
        ".pdf": extract_text_from_pdf,
        ".docx": extract_text_from_docx,
        ".doc": extract_text_from_docx,  # May work for some .doc files saved as docx
        ".txt": extract_text_from_txt,
        ".md": extract_text_from_txt,
        ".rtf": extract_text_from_rtf,
        ".xlsx": extract_text_from_xlsx,
        ".xls": extract_text_from_xlsx,  # May work for some .xls files
        ".pptx": extract_text_from_pptx,
        ".ppt": extract_text_from_pptx,  # May work for some .ppt files
    }

    extractor = extractors.get(extension)
    if extractor is None:
        raise UnsupportedFileTypeError(
            f"Unsupported file type: {extension}",
            details=f"Supported types: {', '.join(extractors.keys())}",
        )

    return extractor(content)


def validate_file_size(content: bytes, max_size_mb: int) -> None:
    """Validate that file size is within limits.

    Args:
        content: Raw bytes of the file.
        max_size_mb: Maximum allowed size in megabytes.

    Raises:
        FileSizeLimitError: If file exceeds size limit.
    """
    from src.app.core.exceptions import FileSizeLimitError

    size_mb = len(content) / (1024 * 1024)
    if size_mb > max_size_mb:
        raise FileSizeLimitError(
            f"File size ({size_mb:.2f} MB) exceeds maximum allowed size ({max_size_mb} MB)"
        )
