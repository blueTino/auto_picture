from pathlib import Path
import pefile
root=Path(__file__).resolve().parents[1]/'dist'/'AILectureVideoMaker'/'_internal'
files={}
for path in root.rglob('*'):
    if path.suffix.lower() in ('.dll','.pyd'):
        files.setdefault(path.name.lower(),[]).append(path)
cache={}
def exports(path):
    if path not in cache:
        pe=pefile.PE(str(path),fast_load=True)
        pe.parse_data_directories(directories=[0])
        symbols=getattr(pe,'DIRECTORY_ENTRY_EXPORT',None)
        cache[path]={x.name for x in symbols.symbols} if symbols else set()
    return cache[path]
for name,paths in files.items():
    if 'qt' not in name and 'pyside' not in name and 'shiboken' not in name:
        continue
    for path in paths:
        pe=pefile.PE(str(path),fast_load=True)
        pe.parse_data_directories(directories=[1])
        for entry in getattr(pe,'DIRECTORY_ENTRY_IMPORT',[]):
            candidates=files.get(entry.dll.decode().lower(),[])
            if not candidates:
                continue
            for target in candidates:
                missing=[x.name.decode() for x in entry.imports if x.name and x.name not in exports(target)]
                if missing:
                    print(path.name,'->',str(target.relative_to(root)),missing[:12],flush=True)
