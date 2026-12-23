import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from pathlib import Path
import tempfile
import unittest
from PySide6.QtWidgets import QApplication
from app.gui.main_window import MainWindow


class GuiTests(unittest.TestCase):
    def test_window_defaults(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            window=MainWindow(Path(directory)/'settings.json')
            window.show()
            app.processEvents()
            self.assertEqual(window.settings()['rate'],-8)
            self.assertEqual(window.settings()['pitch'],-12)
            self.assertEqual(window.voice.currentText(),'ko-KR-InJoonNeural')
            self.assertFalse(window.stop.isEnabled())
            window.close()
