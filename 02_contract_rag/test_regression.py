import unittest
from io import BytesIO
from unittest.mock import patch

from docx import Document
from fastapi.testclient import TestClient

from app import app
from parser import parse_document
from rag_engine import chunk_pages, search
from gemini_service import AuditResult, parse_json


class ContractTests(unittest.TestCase):
    def document(self):
        doc = Document()
        doc.add_paragraph('Раздел 4 Расчеты')
        table = doc.add_table(rows=1, cols=2)
        table.cell(0, 0).text = '4.2 Транспортное средство'
        table.cell(0, 1).text = 'Арендная плата 25000 тенге в час'
        nested = table.cell(0, 1).add_table(rows=1, cols=1)
        nested.cell(0, 0).text = 'НДС включен'
        doc.add_paragraph('4.3 Оплата в течение 10 дней.')
        doc.add_paragraph('5.1 За простой и поломку ответственность несет арендатор.')
        buf = BytesIO()
        doc.save(buf)
        return buf.getvalue()

    def test_docx_search(self):
        chunks = chunk_pages(parse_document(self.document(), 'test.docx'))
        text = '\n'.join(c.text for c in chunks)
        self.assertLess(text.index('Раздел 4'), text.index('25000'))
        self.assertLess(text.index('25000'), text.index('4.3'))
        self.assertIn('НДС включен', text)
        matches = search(chunks, 'Какая стоимость аренды экскаватора и ответственность за поломку?')
        self.assertIn('25000', ' '.join(c.text for c, _ in matches))
        self.assertIn('поломку', ' '.join(c.text for c, _ in matches))

    def test_audit_route(self):
        client = TestClient(app)
        upload = client.post('/api/upload', files={'file': ('test.docx', self.document())})
        self.assertEqual(upload.status_code, 200)
        doc_id = upload.json()['document_id']
        def fake_generate(instruction, chunks, schema, question=''):
            self.assertLessEqual(len(chunks), 15)
            c = chunks[0]
            return AuditResult.model_validate({'risks': [{'level': 'Внимание', 'summary': 'Проверить',
                'id': c.id, 'quote': c.text}]}), 'test'
        with patch('gemini_service.generate', side_effect=fake_generate):
            response = client.post('/api/audit', json={'document_id': doc_id})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['risks'][0]['source'])

    def test_fenced_json(self):
        fence = chr(96) * 3
        result = parse_json(fence + 'json\n{"risks":[]}\n' + fence, AuditResult)
        self.assertEqual(result.risks, [])


if __name__ == '__main__':
    unittest.main()
