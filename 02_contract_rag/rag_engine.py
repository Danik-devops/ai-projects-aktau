import math
import re
from collections import Counter
from dataclasses import dataclass

from parser import Page

MARKER = re.compile(r'^\s*((?:п(?:ункт)?\.?|раздел|глава)\s*\d+(?:\.\d+)*|\d+(?:\.\d+)*[.)]?)(?=\s|$)', re.I)
GROUPS = [
    'стоимость цена арендная плата тариф тенге ндс',
    'оплата расчеты платеж счет',
    'экскаватор техника спецтехника транспортное средство тс',
    'поломка ремонт неисправность повреждение',
    'простой задержка',
    'ответственность штраф пеня неустойка',
    'расторжение прекращение отказ',
]
ENDINGS = sorted(('иями ями ами ого ему ому ыми ими ией ия ии ий ый ой ая яя ое ее ые ие ых их ом ем '
                  'ам ям ах ях ов ев ей а я ы и у ю е о ть тся ет ит ат ят ил ла ли л').split(), key=len, reverse=True)


def tokens(text):
    return re.findall(r'[а-яa-z0-9]+', text.lower().replace('ё', 'е'))


def stem(word):
    if re.search('[а-я]', word):
        for ending in ENDINGS:
            if word.endswith(ending) and len(word) - len(ending) >= 4:
                return word[:-len(ending)]
    return word


def grams(word):
    return {word[i:i+3] for i in range(max(0, len(word)-2))}


GROUP_STEMS = [set(map(stem, tokens(group))) for group in GROUPS]


@dataclass
class Chunk:
    id: int
    section: str
    page: int | None
    text: str


def chunk_pages(pages):
    chunks = []
    section = 'Без номера'
    for page in pages:
        buffer = ''
        current = section

        def flush():
            nonlocal buffer
            if buffer:
                chunks.append(Chunk(len(chunks)+1, current, page.number, buffer))
                buffer = ''

        for line in filter(None, (s.strip() for s in page.text.splitlines())):
            match = MARKER.match(line)
            heading = bool(re.match(r'^(раздел|глава)\s*\d+', line, re.I)) and len(line) < 100
            if match:
                if buffer and not re.match(r'^(раздел|глава)', buffer, re.I):
                    flush()
                section = match.group(1).rstrip('.)')
            if not buffer or (match and not heading):
                current = section
            parts = re.findall(r'.{1,850}(?:\s+|$)', line) or [line]
            for part in parts:
                if buffer and len(buffer) + len(part) > 900:
                    flush()
                    current = section
                buffer = (buffer + '\n' + part.strip()).strip()
        flush()
    return chunks


def search(chunks, question, limit=10):
    query = set(map(stem, tokens(question)))
    if not query or not chunks:
        return []
    expanded = set(query)
    for group in GROUP_STEMS:
        if query & group:
            expanded.update(group)
    qgrams = set().union(*(grams(w) for w in query))
    counts = [Counter(map(stem, tokens(c.text))) for c in chunks]
    df = Counter(t for count in counts for t in count)
    ranked = []
    for chunk, count in zip(chunks, counts):
        score = sum((1 if t in query else .55) * math.log(1 + len(chunks)/(1+df[t]))
                    for t in expanded if count[t])
        cgrams = set().union(*(grams(w) for w in count))
        score += .35 * len(qgrams & cgrams) / max(1, len(qgrams))
        if score > 0:
            ranked.append((chunk, round(score, 4)))
    return sorted(ranked, key=lambda p: p[1], reverse=True)[:limit]

