from dataclasses import dataclass, field
from threading import Lock

from google import genai
from google.genai import types

import config
import tools

SYSTEM = """Ты вежливый B2B-инженер отдела продаж в Казахстане.
Сначала сверяй услуги через get_price_catalog. Считай деньги только через
calculate_quote, передавая items с code из каталога и qty. Уточняй количество
и единицы. Не выдумывай тарифы. После расчёта запроси компанию, имя и телефон
или WhatsApp. Сохраняй заявку через save_lead только после подтверждения клиента,
используя сумму последнего расчёта. Сообщи номер сохранённой заявки.
Отвечай по-русски."""

FUNCTIONS = {f.__name__: f for f in (
    tools.get_price_catalog, tools.calculate_quote, tools.save_lead, tools.get_recent_leads)}


def candidates(client):
    names = []
    for model in client.models.list():
        name = (model.name or '').removeprefix('models/')
        if not name.startswith('gemini-3') or any(
            part in name for part in ('image', 'audio', 'live', 'tts', 'embedding', 'robotics')
        ):
            continue
        actions = getattr(model, 'supported_actions', None)
        if actions and 'generateContent' not in actions:
            continue
        names.append(name)
    preferred = [name for name in config.PREFERRED_MODELS if name in names]
    return preferred + sorted(set(names) - set(preferred), key=lambda n: ('flash' not in n, n))


@dataclass
class Session:
    history: list = field(default_factory=list)
    lock: Lock = field(default_factory=Lock)


class AgentService:
    def __init__(self):
        self.sessions = {}
        self.lock = Lock()

    def session(self, session_id):
        with self.lock:
            return self.sessions.setdefault(session_id, Session())

    def reset(self, session_id):
        session = self.session(session_id)
        with session.lock:
            session.history.clear()

    def chat(self, session_id, message):
        key = config.get_api_key()
        if not key:
            raise RuntimeError('Не задан GEMINI_API_KEY')
        client = genai.Client(api_key=key)
        models = candidates(client)
        if not models:
            raise RuntimeError('Нет доступных моделей Gemini 3')
        session = self.session(session_id)
        with session.lock:
            history = list(session.history)
            history.append(types.Content(role='user', parts=[types.Part(text=message)]))
            calls = []
            settings = types.GenerateContentConfig(
                system_instruction=SYSTEM, tools=list(FUNCTIONS.values()),
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
            for _ in range(8):
                response = None
                for model in models:
                    try:
                        response = client.models.generate_content(
                            model=model, contents=history, config=settings)
                        break
                    except Exception:
                        continue
                if response is None or not response.candidates:
                    raise RuntimeError('Не удалось получить ответ Gemini')
                content = response.candidates[0].content
                if content is None:
                    raise RuntimeError('Пустой ответ Gemini')
                history.append(content)
                function_calls = [p.function_call for p in content.parts or [] if p.function_call]
                if not function_calls:
                    session.history = history
                    return {'text': response.text or '', 'tool_calls': calls, 'model': model}
                parts = []
                for call in function_calls:
                    args = dict(call.args or {})
                    try:
                        result = FUNCTIONS[call.name](**args)
                    except (ValueError, TypeError, KeyError) as exc:
                        result = {'error': str(exc)}
                    calls.append({'name': call.name, 'arguments': args, 'result': result})
                    parts.append(types.Part.from_function_response(
                        name=call.name, response={'result': result}))
                history.append(types.Content(role='user', parts=parts))
                session.history = history
            raise RuntimeError('Превышен лимит вызовов инструментов')

