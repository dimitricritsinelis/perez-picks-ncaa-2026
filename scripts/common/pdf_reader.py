"""PDF reader utility. Opens the tournament PDF and provides page text by 1-indexed page number."""

import fitz  # PyMuPDF
import os

# Default PDF path relative to project root
DEFAULT_PDF = os.path.join(os.path.dirname(__file__), '..', '..', '2026 NCAA Tournament Guide.pdf')


class PDFReader:
    def __init__(self, pdf_path=None):
        self.pdf_path = pdf_path or DEFAULT_PDF
        self.doc = fitz.open(self.pdf_path)

    def get_page_text(self, page_num, method="text"):
        """Get text from a 1-indexed page number.

        Args:
            page_num: 1-indexed page number (matching PDF page numbers in CLAUDE.md and entity_map).
            method: "text" (default), "blocks", "dict", or "words".
        """
        idx = page_num - 1
        if idx < 0 or idx >= len(self.doc):
            raise ValueError(f"Page {page_num} out of range (1-{len(self.doc)})")
        page = self.doc[idx]
        if method == "text":
            return page.get_text()
        elif method == "blocks":
            return page.get_text("blocks")
        elif method == "dict":
            return page.get_text("dict")
        elif method == "words":
            return page.get_text("words")
        else:
            raise ValueError(f"Unknown method: {method}")

    def get_page_range_text(self, start, end):
        """Get text from a range of 1-indexed pages [start, end] inclusive."""
        return [self.get_page_text(p) for p in range(start, end + 1)]

    def page_count(self):
        return len(self.doc)

    def close(self):
        self.doc.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
