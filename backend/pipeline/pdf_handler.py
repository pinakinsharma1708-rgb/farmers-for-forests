"""
PDF -> image conversion utilities.
Uses pdf2image (requires poppler-utils installed on the system) as the
primary path, with a PyMuPDF (fitz) fallback that has no external
system dependency, so the system keeps working even if poppler isn't
installed.
"""
import os
import tempfile
import shutil

from utils.logger import get_logger

log = get_logger(__name__)

DPI = 300


def _convert_with_pdf2image(pdf_path: str, out_dir: str):
    from pdf2image import convert_from_path

    pages = convert_from_path(pdf_path, dpi=DPI)
    paths = []
    for i, page in enumerate(pages):
        out_path = os.path.join(out_dir, f"page_{i + 1}.png")
        page.save(out_path, "PNG")
        paths.append(out_path)
    return paths


def _convert_with_fitz(pdf_path: str, out_dir: str):
    import fitz  # PyMuPDF

    paths = []
    doc = fitz.open(pdf_path)
    zoom = DPI / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=matrix)
        out_path = os.path.join(out_dir, f"page_{i + 1}.png")
        pix.save(out_path)
        paths.append(out_path)
    doc.close()
    return paths


def pdf_to_images(pdf_path: str, out_dir: str = None) -> list:
    """
    Convert every page of a PDF to a PNG image at 300 DPI.
    Returns a list of absolute image paths (page_1.png, page_2.png, ...).
    If out_dir is None, a temp directory is created (caller should clean it
    up with cleanup_temp_dir when done).
    """
    if out_dir is None:
        out_dir = tempfile.mkdtemp(prefix="pdf2img_")
    else:
        os.makedirs(out_dir, exist_ok=True)

    try:
        paths = _convert_with_pdf2image(pdf_path, out_dir)
        if paths:
            return paths
    except Exception as e:
        log.warning(f"pdf2image failed ({e}), falling back to PyMuPDF")

    try:
        paths = _convert_with_fitz(pdf_path, out_dir)
        return paths
    except Exception as e:
        log.error(f"PyMuPDF conversion also failed: {e}")
        raise RuntimeError(f"Could not convert PDF to image: {e}")


def pdf_first_page_to_image(pdf_path: str, out_dir: str = None) -> str:
    """Convenience helper: returns only the first page image path."""
    pages = pdf_to_images(pdf_path, out_dir)
    if not pages:
        raise RuntimeError("PDF produced zero pages")
    return pages[0]


def cleanup_temp_dir(dir_path: str):
    try:
        if dir_path and os.path.isdir(dir_path) and tempfile.gettempdir() in os.path.abspath(dir_path):
            shutil.rmtree(dir_path, ignore_errors=True)
    except Exception as e:
        log.warning(f"Failed to clean temp dir {dir_path}: {e}")
