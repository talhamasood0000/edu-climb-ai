"""
Document text extraction processors.
"""
import os
from typing import Optional
from pypdf import PdfReader
import docx
from django.core.files.uploadedfile import UploadedFile


class DocumentProcessor:
    """
    Base class for document processing.
    """

    @staticmethod
    def extract_text_from_file(file_path: str) -> Optional[str]:
        """
        Extract text from a file based on its extension.
        """
        ext = os.path.splitext(file_path)[1].lower()

        if ext == '.pdf':
            return DocumentProcessor.extract_from_pdf(file_path)
        elif ext in ['.doc', '.docx']:
            return DocumentProcessor.extract_from_docx(file_path)
        elif ext == '.txt':
            return DocumentProcessor.extract_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    @staticmethod
    def extract_from_pdf(file_path: str) -> str:
        """
        Extract text from PDF file.
        """
        text = []
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text.append(page_text)
        except Exception as e:
            raise Exception(f"Error extracting PDF: {str(e)}")

        return '\n'.join(text)

    @staticmethod
    def extract_from_docx(file_path: str) -> str:
        """
        Extract text from DOCX file.
        """
        try:
            doc = docx.Document(file_path)
            text = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
            return '\n'.join(text)
        except Exception as e:
            raise Exception(f"Error extracting DOCX: {str(e)}")

    @staticmethod
    def extract_from_txt(file_path: str) -> str:
        """
        Extract text from TXT file.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1') as file:
                    return file.read()
            except Exception as e:
                raise Exception(f"Error extracting TXT: {str(e)}")
        except Exception as e:
            raise Exception(f"Error extracting TXT: {str(e)}")

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        """
        Split text into chunks with overlap.
        Simple sentence-based chunking.
        """
        # Split by sentences (simple approach)
        sentences = text.replace('\n', ' ').split('. ')
        sentences = [s.strip() + '.' for s in sentences if s.strip()]

        chunks = []
        current_chunk = []
        current_size = 0

        for sentence in sentences:
            words = sentence.split()
            sentence_size = len(words)

            if current_size + sentence_size > chunk_size and current_chunk:
                # Save current chunk
                chunks.append(' '.join(current_chunk))

                # Start new chunk with overlap
                overlap_words = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
                current_chunk = overlap_words
                current_size = len(overlap_words)

            current_chunk.extend(words)
            current_size += sentence_size

        # Add the last chunk
        if current_chunk:
            chunks.append(' '.join(current_chunk))

        return chunks
