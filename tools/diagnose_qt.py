import os
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
internal=root/'dist'/'AILectureVideoMaker'/'_internal'
handle=os.add_dll_directory(str(internal))
qt_handle=os.add_dll_directory(str(internal/'PySide6'))
sys.path.insert(0,str(internal))
from PySide6 import QtCore
print('Core',QtCore.__version__,QtCore.__file__,flush=True)
from PySide6 import QtGui
print('Gui',QtGui.__file__,flush=True)
from PySide6 import QtWidgets
print('Widgets',QtWidgets.__file__,flush=True)
