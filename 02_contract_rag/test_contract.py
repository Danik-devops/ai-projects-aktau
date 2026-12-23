import unittest
from io import BytesIO
from unittest.mock import patch

from docx import Document
from pypdf import PdfWriter
from fastapi.testclient import TestClient

from app import app
from parser import parse_document
from rag_engine import chunk_pages, search


class ContractTests(unittest.TestCase):
    def test_parser(self):
        doc = Document()
        doc.add_paragraph('п. 4.2 Оплата в течение 10 дней.')
        buffer = BytesIO()
        doc.save(buffer)
        chunks = chunk_pages(parse_document(buffer.getvalue(), 'test.docx'))
        self.assertEqual(chunks[0].section, 'п. 4.2')
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        buffer = BytesIO()
        writer.write(buffer)
        with self.assertRaisesRegex(ValueError, 'скан'):
            parse_document(buffer.getvalue(), 'scan.pdf')

    def test_search(self):
        chunks = chunk_pages(parse_document('Раздел 5 Оплата 10 дней\n6. Штраф за просрочку'.encode(), 'test.txt'))
        matches = search(chunks, 'Штраф')
        self.assertEqual(matches[0][0].section, '6')
        self.assertGreater(matches[0][1], 0)

    def test_routes(self):
        client = TestClient(app)
        response = client.post('/api/upload', files={'file': ('test.txt', '4.2 Оплата 10 дней'.encode())})
        self.assertEqual(response.status_code, 200)
        doc_id = response.json()['document_id']
        with patch('gemini_service.answer', side_effect=lambda q, chunks: {'answer': '10 дней', 'sources': chunks}):
            response = client.post('/api/ask', json={'document_id': doc_id, 'question': 'Оплата'})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['sources'][0]['section'], '4.2')
        with patch('gemini_service.audit', return_value={'risks': []}):
            self.assertEqual(client.post('/api/audit', json={'document_id': doc_id}).status_code, 200)
        self.assertEqual(client.post('/api/ask', json={'document_id': 'unknown', 'question': 'x'}).status_code, 404)
        self.assertEqual(client.get('/').status_code, 200)


if __name__ == '__main__':
    unittest.main()
