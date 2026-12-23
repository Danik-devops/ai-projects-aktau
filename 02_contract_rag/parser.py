import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn
from pypdf import PdfReader


@dataclass
class Page:
    number: int | None
    text: str


def docx_blocks(parent):
    """Read paragraphs and tables in XML order, recursively including cell tables."""
    element = parent.element.body if hasattr(parent, 'element') else parent._tc
    lines = []
    for child in element:
        if child.tag == qn('w:p'):
            lines.append(Paragraph(child, parent).text)
        elif child.tag == qn('w:tbl'):
            table = Table(child, parent)
            for row in table.rows:
                cells = []
                seen = set()
                for cell in row.cells:
                    if cell._tc in seen:
                        continue
                    seen.add(cell._tc)
                    cells.append(' '.join(docx_blocks(cell)))
                lines.append(' | '.join(cells))
    return lines


def parse_document(data: bytes, filename: str) -> list[Page]:
    suffix = Path(filename).suffix.lower()
    try:
        if suffix == '.pdf':
            pages = [Page(i, p.extract_text() or '') for i, p in
                     enumerate(PdfReader(BytesIO(data)).pages, 1)]
            if not any(p.text.strip() for p in pages):
                raise ValueError('PDF похож на скан без текстового слоя. Выполните OCR и загрузите файл снова.')
        elif suffix == '.docx':
            pages = [Page(None, '\n'.join(docx_blocks(Document(BytesIO(data)))))]
        elif suffix == '.txt':
            pages = [Page(None, data.decode('utf-8-sig'))]
        else:
            raise ValueError('Поддерживаются PDF, DOCX и TXT.')
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('Не удалось прочитать файл. Проверьте его формат и целостность.') from exc
    if not any(p.text.strip() for p in pages):
        raise ValueError('В документе отсутствует текст.')
    return pages
