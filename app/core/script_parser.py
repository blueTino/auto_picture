import re

MARKER = re.compile(r'^\s*(?:\[슬라이드\s*(\d+)\]|슬라이드\s*(\d+)|(\d+)\s*(?:페이지|장))\s*$', re.M)


def parse_script(text: str, count: int) -> list[str]:
    matches = list(MARKER.finditer(text))
    if not matches:
        raise ValueError('슬라이드 표식이 없습니다. [슬라이드 1] 형식으로 구분해 주세요.')
    if text[:matches[0].start()].strip():
        raise ValueError('첫 슬라이드 표식 앞에 대본이 있습니다.')
    sections = {}
    for i, match in enumerate(matches):
        number = int(next(g for g in match.groups() if g is not None))
        if number in sections:
            raise ValueError(f'슬라이드 {number}: 중복 표식')
        body = text[match.end():matches[i+1].start() if i+1 < len(matches) else len(text)].strip()
        if not body:
            raise ValueError(f'슬라이드 {number}: 대본이 비어 있습니다.')
        sections[number] = body
    if set(sections) != set(range(1, count+1)):
        raise ValueError(f'슬라이드 번호 불일치: PPT {count}장, 대본 번호 {sorted(sections)}')
    return [sections[i] for i in range(1, count+1)]


def split_text(text: str, limit: int = 1500) -> list[str]:
    if limit < 1:
        raise ValueError('limit must be positive')
    parts = []
    while len(text) > limit:
        candidates = list(re.finditer(r'[.!?。！？]\s+|\n+|\s+', text[:limit+1]))
        cut = candidates[-1].end() if candidates else limit
        cut = min(cut, limit)
        parts.append(text[:cut])
        text = text[cut:]
    if text:
        parts.append(text)
    return parts
