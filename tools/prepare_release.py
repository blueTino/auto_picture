"""Normalize compiler runtime versions in the frozen distribution."""
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
dist = root/'dist'/'AILectureVideoMaker'
internal = dist/'_internal'
qt = internal/'PySide6'
# Python's older runtime can otherwise shadow Qt's newer runtime in the loader.
for pattern in ('VCRUNTIME140*.dll', 'MSVCP140*.dll', 'CONCRT140.dll'):
    for source in qt.glob(pattern):
        shutil.copy2(source, internal/source.name)
        print('Normalized runtime:', source.name)
for name in ('대본_작성_가이드.md', '대본_작성_양식.txt', '다른_PC_설치_실행_가이드.md'):
    shutil.copy2(root/name, dist/name)
guide=(root/'다른_PC_설치_실행_가이드.md').read_text(encoding='utf-8')
(dist/'실행가이드.txt').write_text(guide,encoding='utf-8-sig')
examples=dist/'예제파일'
examples.mkdir(exist_ok=True)
for name in ('lecture_01.pptx','lecture_01.txt'):
    shutil.copy2(root/'examples'/name,examples/name)
