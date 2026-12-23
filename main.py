import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys


def main():
    from PySide6.QtWidgets import QApplication
    from app.gui.main_window import MainWindow
    if '--self-test' in sys.argv:
        from PySide6.QtCore import QTimer, qVersion
        import json
        app = QApplication(['AILectureVideoMaker'])
        report = Path(sys.argv[sys.argv.index('--self-test') + 1])
        window = MainWindow(report.with_suffix('.settings.json'))
        window.show()
        QTimer.singleShot(200, app.quit)
        result = app.exec()
        report.write_text(json.dumps(dict(qt=qVersion(), window_created=True, exit_code=result)), encoding='utf-8')
        return result
    root = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'AILectureVideoMaker'
    (root/'logs').mkdir(parents=True,exist_ok=True)
    handler = RotatingFileHandler(root/'logs'/'app.log',maxBytes=2_000_000,backupCount=3,encoding='utf-8')
    logging.basicConfig(level=logging.INFO,handlers=[handler],format='%(asctime)s %(levelname)s %(message)s')
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    window = MainWindow(root/'settings.json')
    window.show()
    return app.exec()


if __name__ == '__main__':
    try:
        code = main()
    except Exception:
        import traceback
        detail = traceback.format_exc()
        if '--self-test' in sys.argv:
            report = Path(sys.argv[sys.argv.index('--self-test') + 1])
            report.with_suffix('.error.txt').write_text(detail, encoding='utf-8')
        else:
            error_file = Path(os.environ.get('TEMP', str(Path.home()))) / 'AILectureVideoMaker-startup-error.txt'
            error_file.write_text(detail, encoding='utf-8')
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f'프로그램 시작 오류입니다. 진단 파일: {error_file}\n\n{detail[-1500:]}', 'AI Lecture Video Maker', 16)
        code = 1
    sys.exit(code)
