import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


from google.genai import types

import agent_service
import config
import db
import tools


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = patch.object(config, 'DB_PATH', Path(self.temp.name) / 'test.db')
        self.path.start()
        self.addCleanup(self.path.stop)
        db.init_db()

    def test_catalog(self):
        self.assertTrue(any(p['code'] == 'bus_50_month' for p in tools.get_price_catalog('автобуса')))
        self.assertEqual(tools.get_price_catalog('несуществующийтермин'), tools.catalog())

    def test_quote(self):
        quote = tools.calculate_quote([{'code': 'crane_25t', 'qty': 2}])
        self.assertEqual(quote['subtotal_kzt'], 280000)
        self.assertEqual(quote['vat_kzt'], 33600)
        self.assertEqual(quote['total_kzt'], 313600)
        self.assertEqual(tools.calculate_quote([{'code': 'crane_25t', 'qty': 1}], False)['vat_kzt'], 0)
        with self.assertRaises(ValueError):
            tools.calculate_quote([{'code': 'missing', 'qty': 1}])

    def test_leads(self):
        saved = tools.save_lead('ТОО Тест', 'Айжан', '+77010000000', 'Кран', 156800)
        rows = tools.get_recent_leads()
        self.assertEqual(rows[0]['id'], saved['id'])
        self.assertEqual(rows[0]['status'], 'Новая')
        self.assertEqual(rows[0]['total_kzt'], 156800)

    def test_chat_routes(self):
        from app import app
        responses = [
            types.Content(role='model', parts=[types.Part(function_call=types.FunctionCall(
                name='calculate_quote', args={'items': [{'code': 'crane_25t', 'qty': 1}]}))]),
            types.Content(role='model', parts=[types.Part(text='Итого 156 800 ₸')]),
        ]
        class Models:
            def list(self):
                return [SimpleNamespace(name='models/gemini-3-flash-preview'),
                        SimpleNamespace(name='models/gemini-2.5-flash')]
            def generate_content(self, **kwargs):
                if kwargs['model'] != 'gemini-3-flash-preview':
                    raise ValueError('Unexpected model')
                content = responses.pop(0)
                return SimpleNamespace(candidates=[SimpleNamespace(content=content)],
                                       text='Итого 156 800 ₸')
        import app as application
        with patch.object(config, 'get_api_key', return_value='test'), patch.object(
            agent_service.genai, 'Client', return_value=SimpleNamespace(models=Models())
        ), patch.object(application, 'agent', agent_service.AgentService()):
            result = application.chat(application.ChatRequest(session_id='test', message='Сколько кран?'))
            self.assertEqual(result['tool_calls'][0]['name'], 'calculate_quote')
            self.assertEqual(result['tool_calls'][0]['result']['total_kzt'], 156800)
            self.assertEqual(application.leads(), [])
            self.assertTrue(application.reset(application.ResetRequest(session_id='test'))['ok'])
            paths = {route.path for route in application.app.routes}
            self.assertTrue({'/', '/api/chat', '/api/reset', '/api/leads'} <= paths)

if __name__ == '__main__':
    unittest.main()

