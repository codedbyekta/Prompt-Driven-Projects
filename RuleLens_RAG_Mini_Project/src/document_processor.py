import io
import re
from typing import List, Dict, Any
import pymupdf  # PyMuPDF


class DocumentProcessor:
    """
    Handles PDF and TXT document loading, text extraction, page tracking,
    and sentence-aware text chunking with metadata.
    """

    def __init__(self, chunk_size: int = 850, chunk_overlap: int = 120):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def process_pdf(self, file_bytes: bytes, filename: str) -> List[Dict[str, Any]]:
        """
        Extracts text from PDF page by page using PyMuPDF (pymupdf).
        Returns a list of page objects with text and page numbers.
        """
        pages = []
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if text:
                pages.append({
                    "document_name": filename,
                    "page_number": page_num,
                    "text": text
                })
        doc.close()
        return pages

    def process_txt(self, text_content: str, filename: str) -> List[Dict[str, Any]]:
        """
        Extracts text from TXT files, partitioning into logical pages by 
        double newlines or page indicators (e.g. 'SECTION' or ~2000 characters).
        """
        raw_text = text_content.strip()
        if not raw_text:
            return []

        # Check if text has explicit section markers or split into ~2000 char blocks for logical paging
        page_blocks = re.split(r'\n(?=SECTION\s+\d+|====================)', raw_text)
        if len(page_blocks) <= 1:
            # Fallback to splitting every 2000 characters on paragraph boundaries
            paragraphs = raw_text.split('\n\n')
            page_blocks = []
            current_block = ""
            for p in paragraphs:
                if len(current_block) + len(p) > 2000 and current_block:
                    page_blocks.append(current_block.strip())
                    current_block = p
                else:
                    current_block += "\n\n" + p if current_block else p
            if current_block:
                page_blocks.append(current_block.strip())

        pages = []
        for idx, block in enumerate(page_blocks, start=1):
            if block.strip():
                pages.append({
                    "document_name": filename,
                    "page_number": idx,
                    "text": block.strip()
                })
        return pages

    def create_chunks(self, pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Splits extracted pages into text chunks (~700-1000 chars with ~100-150 overlap),
        preserving sentence and paragraph boundaries where possible.
        """
        chunks = []
        global_chunk_count = 0

        for page in pages:
            doc_name = page["document_name"]
            page_num = page["page_number"]
            page_text = page["text"]

            page_chunks = self._chunk_single_text(
                text=page_text,
                target_size=self.chunk_size,
                overlap=self.chunk_overlap
            )

            for c_idx, chunk_text in enumerate(page_chunks, start=1):
                global_chunk_count += 1
                chunk_id = f"{doc_name}_p{page_num}_c{c_idx}_{global_chunk_count}"
                chunks.append({
                    "chunk_id": chunk_id,
                    "document_name": doc_name,
                    "page_number": page_num,
                    "text": chunk_text,
                    "char_count": len(chunk_text)
                })

        return chunks

    def _chunk_single_text(self, text: str, target_size: int, overlap: int) -> List[str]:
        """
        Helper method to split text into overlapping chunks respecting sentence/paragraph breaks.
        """
        sentences = re.split(r'(?<=[.!?\n])\s+', text)
        chunks = []
        current_chunk = []
        current_length = 0

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            if current_length + len(sentence) > target_size and current_chunk:
                chunk_str = " ".join(current_chunk)
                chunks.append(chunk_str)

                overlap_chunk = []
                overlap_len = 0
                for s in reversed(current_chunk):
                    if overlap_len + len(s) <= overlap:
                        overlap_chunk.insert(0, s)
                        overlap_len += len(s)
                    else:
                        break

                current_chunk = overlap_chunk
                current_length = sum(len(s) for s in current_chunk)

            current_chunk.append(sentence)
            current_length += len(sentence)

        if current_chunk:
            chunk_str = " ".join(current_chunk)
            if not chunks or chunk_str != chunks[-1]:
                chunks.append(chunk_str)

        return chunks
