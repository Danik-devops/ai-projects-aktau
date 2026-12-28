import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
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

    def test_price_list_local_and_fallback(self):
        self.assertEqual(config.get_price_list_path(), config.BASE_DIR / 'price_list.json')
        missing_local = Path(self.temp.name) / 'missing_price_list.json'
        with patch.object(config, 'PRICE_LIST_PATH', missing_local):
            self.assertEqual(config.get_price_list_path(), config.FALLBACK_PRICE_LIST_PATH)

    def test_api_key_prefers_env(self):
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'from-env'}, clear=False), patch.object(
            config, 'load_dotenv'
        ) as mock_load:
            self.assertEqual(config.get_api_key(), 'from-env')
            mock_load.assert_not_called()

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

    def test_health_endpoint(self):
        import app as application
        client = TestClient(application.app)
        with patch.object(config, 'get_api_key', side_effect=AssertionError('Must not call Gemini')):
            response = client.get('/health')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})

    def test_rate_limit_and_message_length(self):
        import app as application
        application.rate_limiter.reset()
        client = TestClient(application.app)

        too_long = client.post(
            '/api/chat',
            json={'session_id': 'len-test', 'message': 'а' * 1501},
            headers={'X-Forwarded-For': '203.0.113.10'},
        )
        self.assertEqual(too_long.status_code, 429)
        self.assertIn('1500', too_long.json()['detail'])

        fake_result = {'text': 'ok', 'tool_calls': [], 'model': 'gemini-3-flash-preview'}
        with patch.object(application.agent, 'chat', return_value=fake_result):
            for i in range(10):
                res = client.post(
                    '/api/chat',
                    json={'session_id': f's-{i}', 'message': 'Привет'},
                    headers={'X-Forwarded-For': '198.51.100.5, 10.0.0.1'},
                )
                self.assertEqual(res.status_code, 200)

            blocked = client.post(
                '/api/chat',
                json={'session_id': 's-11', 'message': 'Привет'},
                headers={'X-Forwarded-For': '198.51.100.5, 10.0.0.1'},
            )
            self.assertEqual(blocked.status_code, 429)
            self.assertIn('лимит', blocked.json()['detail'].lower())

            other_ip = client.post(
                '/api/chat',
                json={'session_id': 's-other', 'message': 'Привет'},
                headers={'X-Forwarded-For': '198.51.100.99'},
            )
            self.assertEqual(other_ip.status_code, 200)

    def test_chat_routes(self):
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
        application.rate_limiter.reset()
        client = TestClient(application.app)
        with patch.object(config, 'get_api_key', return_value='test'), patch.object(
            agent_service.genai, 'Client', return_value=SimpleNamespace(models=Models())
        ), patch.object(application, 'agent', agent_service.AgentService()):
            res = client.post(
                '/api/chat',
                json={'session_id': 'test', 'message': 'Сколько кран?'},
                headers={'X-Forwarded-For': '192.0.2.1'},
            )
            self.assertEqual(res.status_code, 200)
            result = res.json()
            self.assertEqual(result['tool_calls'][0]['name'], 'calculate_quote')
            self.assertEqual(result['tool_calls'][0]['result']['total_kzt'], 156800)
            self.assertEqual(client.get('/api/leads').json(), [])
            self.assertTrue(client.post('/api/reset', json={'session_id': 'test'}).json()['ok'])
            paths = {route.path for route in application.app.routes}
            self.assertTrue({'/', '/health', '/api/chat', '/api/reset', '/api/leads'} <= paths)

if __name__ == '__main__':
    unittest.main()

