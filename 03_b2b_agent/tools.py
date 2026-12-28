from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import re

import config
import db


def catalog():
    return json.loads(config.get_price_list_path().read_text(encoding='utf-8-sig'))


def stems(text):
    words = re.findall(r'[а-яёa-z0-9]+', text.lower().replace('ё', 'е'))
    return {word[:max(4, len(word) - 3)] if len(word) > 5 else word for word in words}


def get_price_catalog(query: str = '') -> list:
    """Найти тарифы в тенге по названию или коду услуги."""
    prices = catalog()
    terms = stems(query)
    matches = [p for p in prices if terms & stems(p['name'] + ' ' + p['code'])]
    return matches or prices


def money(value):
    return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def calculate_quote(items: list, include_vat: bool = True) -> dict:
    """Рассчитать смету по позициям с code и qty из каталога, с НДС 12% по запросу."""
    prices = {p['code']: p for p in catalog()}
    if not items:
        raise ValueError('Укажите позиции сметы')
    rows = []
    subtotal = Decimal(0)
    for item in items:
        price = prices.get(item.get('code'))
        if not price:
            raise ValueError('Неизвестный код услуги')
        try:
            qty = Decimal(str(item['qty']))
            if not qty.is_finite() or qty <= 0:
                raise ValueError('Количество должно быть положительным')
        except (KeyError, InvalidOperation) as exc:
            raise ValueError('Некорректное количество') from exc
        amount = money(qty * Decimal(str(price['price'])))
        subtotal += amount
        rows.append({**price, 'qty': float(qty), 'amount': float(amount)})
    vat = money(subtotal * Decimal('0.12')) if include_vat else Decimal(0)
    return {'items': rows, 'subtotal_kzt': float(subtotal), 'vat_kzt': float(vat),
            'total_kzt': float(subtotal + vat), 'include_vat': include_vat}


def save_lead(company_name: str, contact_name: str, phone: str, items_summary: str,
              total_kzt: float, include_vat: bool = True) -> dict:
    """Сохранить оформленную заявку клиента со статусом «Новая»."""
    if not all(s.strip() for s in (company_name, contact_name, phone, items_summary)):
        raise ValueError('Заполните данные заявки')
    amount = Decimal(str(total_kzt))
    if not amount.is_finite() or amount <= 0:
        raise ValueError('Некорректная сумма')
    return {'id': db.add_lead(company_name, contact_name, phone, items_summary,
                              float(amount), include_vat), 'status': 'Новая'}


def get_recent_leads(limit: int = 10) -> list:
    """Получить последние сохранённые заявки."""
    return db.recent_leads(limit)
