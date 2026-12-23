from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile
import re
import xml.etree.ElementTree as ET


@dataclass
class Lecture:
    name: str
    ppt: Path | None
    script: Path | None
    count: int = 0
    error: str = ''


def slide_count(path: Path) -> int:
    with ZipFile(path) as z:
        root = ET.fromstring(z.read('ppt/presentation.xml'))
        count = len(root.findall('.//{http://schemas.openxmlformats.org/presentationml/2006/main}sldId'))
    if not count:
        raise ValueError('슬라이드가 없는 PPTX입니다.')
    return count


def discover(folder: Path) -> list[Lecture]:
    from .script_parser import parse_script
    groups = {}
    for path in folder.iterdir():
        if path.is_file() and path.suffix.lower() in ('.pptx', '.txt') and not path.name.startswith('~$'):
            groups.setdefault(path.stem.casefold(), {}).setdefault(path.suffix.lower(), []).append(path)
    result = []
    for name, files in sorted(groups.items(), key=lambda item: [int(s) if s.isdigit() else s for s in re.split(r'(\d+)', item[0])]):
        ppt = files.get('.pptx', [None])[0]
        script = files.get('.txt', [None])[0]
        item = Lecture((ppt or script).stem, ppt, script)
        try:
            if any(len(v) > 1 for v in files.values()):
                raise ValueError('대소문자만 다른 중복 파일명')
            if not ppt or not script:
                raise ValueError('PPTX 또는 TXT 짝이 없습니다.')
            item.count = slide_count(ppt)
            parse_script(script.read_text(encoding='utf-8-sig'), item.count)
        except Exception as exc:
            item.error = str(exc)
        result.append(item)
    return result
