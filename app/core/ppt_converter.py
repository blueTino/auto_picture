from pathlib import Path
import shutil
import tempfile
from .media import check, run


def valid_images(folder, count):
    from PIL import Image
    paths = [folder / f'{i:04d}.png' for i in range(1, count+1)]
    try:
        for path in paths:
            with Image.open(path) as image:
                image.verify()
        return paths
    except (OSError, ValueError, SyntaxError):
        return None


def convert(ppt, folder, count, backend, cancel):
    cached = valid_images(folder, count)
    if cached:
        return cached
    folder.mkdir(parents=True, exist_ok=True)
    if backend == 'PowerPoint':
        import pythoncom
        import win32com.client
        pythoncom.CoInitialize()
        app = presentation = None
        try:
            app = win32com.client.DispatchEx('PowerPoint.Application')
            presentation = app.Presentations.Open(str(ppt.resolve()), ReadOnly=True, Untitled=False, WithWindow=False)
            ratio = presentation.PageSetup.SlideWidth / presentation.PageSetup.SlideHeight
            width, height = (1920, round(1920/ratio)) if ratio >= 16/9 else (round(1080*ratio), 1080)
            for i in range(1, count+1):
                check(cancel)
                presentation.Slides(i).Export(str((folder / f'{i:04d}.png').resolve()), 'PNG', width, height)
        finally:
            try:
                if presentation is not None:
                    presentation.Close()
            finally:
                try:
                    if app is not None:
                        app.Quit()
                finally:
                    pythoncom.CoUninitialize()
    else:
        import fitz
        program = shutil.which('soffice')
        if not program:
            for base in ('C:/Program Files', 'C:/Program Files (x86)'):
                candidate = Path(base) / 'LibreOffice/program/soffice.exe'
                if candidate.exists():
                    program = str(candidate)
        if not program:
            raise RuntimeError('LibreOffice를 찾을 수 없습니다.')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profile = (root / 'profile').as_uri()
            run([program, f'-env:UserInstallation={profile}', '--headless', '--convert-to', 'pdf', '--outdir', root, ppt.resolve()], cancel, 300)
            with fitz.open(root / (ppt.stem + '.pdf')) as doc:
                if len(doc) != count:
                    raise ValueError('LibreOffice 변환 슬라이드 수 불일치')
                for i, page in enumerate(doc):
                    check(cancel)
                    scale = min(1920/page.rect.width, 1080/page.rect.height)
                    page.get_pixmap(matrix=fitz.Matrix(scale, scale)).save(folder / f'{i+1:04d}.png')
    images = valid_images(folder, count)
    if not images:
        raise ValueError('슬라이드 이미지 변환에 실패했습니다.')
    return images
