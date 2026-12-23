"""Create the optional two-slide example using an installed PowerPoint."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import threading
import pythoncom
import win32com.client
from app.core.ppt_converter import convert


def main():
    root = Path(__file__).resolve().parents[1]
    target = root/'examples'/'lecture_01.pptx'
    pythoncom.CoInitialize()
    app = presentation = None
    try:
        app = win32com.client.DispatchEx('PowerPoint.Application')
        presentation = app.Presentations.Add(False)
        presentation.PageSetup.SlideWidth = 960
        presentation.PageSetup.SlideHeight = 540
        for index, (title, body) in enumerate([
            ('생성형 인공지능의 이해', 'AI Lecture Video Maker\n첫 번째 강의 슬라이드'),
            ('새로운 콘텐츠를 만드는 AI', '텍스트 · 이미지 · 음성\n학습한 패턴으로 새로운 결과를 생성합니다.')], 1):
            slide = presentation.Slides.Add(index, 2)
            slide.Shapes.Title.TextFrame.TextRange.Text = title
            slide.Shapes(2).TextFrame.TextRange.Text = body
            for shape in slide.Shapes:
                if shape.HasTextFrame:
                    shape.TextFrame.TextRange.Font.Name = '맑은 고딕'
        presentation.SaveAs(str(target), 24)
    finally:
        try:
            if presentation is not None:
                presentation.Close()
        finally:
            if app is not None:
                app.Quit()
            pythoncom.CoUninitialize()
    images = convert(target,root/'qa'/'한글 공백 슬라이드',2,'PowerPoint',threading.Event())
    print(f'Created {target}; verified {len(images)} slide images.')


if __name__ == '__main__':
    main()
