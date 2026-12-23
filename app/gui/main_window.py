from pathlib import Path
import logging
import threading
from PySide6.QtCore import Qt, QThread, Signal, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QPushButton,
    QLineEdit, QFileDialog, QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QTableWidget, QTableWidgetItem,
    QProgressBar, QPlainTextEdit, QMessageBox, QDialog, QListWidget, QLabel, QSplitter)
from app.core.project_loader import discover
from app.core.script_parser import parse_script
from app.core.storage import DEFAULTS, load_json, save_json, key, file_hash
from app.core.batch_processor import process
from app.core.tts_engine import synthesize
from app.core.ppt_converter import convert
from app.core.media import Cancelled


class Worker(QThread):
    progress = Signal(str, str, int)
    error = Signal(str)
    result = Signal(object)

    def __init__(self, action):
        super().__init__()
        self.cancel = threading.Event()
        self.action = action

    def run(self):
        try:
            self.result.emit(self.action(self))
        except Cancelled:
            self.error.emit('작업을 취소했습니다. 완료된 캐시는 유지됩니다.')
        except Exception as exc:
            logging.exception('작업 실패')
            self.error.emit(str(exc))


class ScriptEditor(QDialog):
    def __init__(self, lecture, images, parent):
        super().__init__(parent)
        self.setWindowTitle(lecture.name+' · 대본 검토')
        self.resize(1050, 750)
        self.lecture, self.images = lecture, images
        layout = QVBoxLayout(self)
        split = QSplitter()
        self.list = QListWidget()
        self.list.addItems([f'슬라이드 {i+1}' for i in range(lecture.count)])
        self.image = QLabel('이미지 미리보기')
        self.image.setAlignment(Qt.AlignCenter)
        split.addWidget(self.list)
        split.addWidget(self.image)
        layout.addWidget(split, 1)
        self.edit = QPlainTextEdit(lecture.script.read_text(encoding='utf-8-sig'))
        layout.addWidget(self.edit, 1)
        save = QPushButton('검증 후 TXT 저장')
        save.clicked.connect(self.save)
        layout.addWidget(save)
        self.list.currentRowChanged.connect(self.show_slide)
        self.list.setCurrentRow(0)

    def show_slide(self, row):
        if self.images and row >= 0:
            self.image.setPixmap(QPixmap(str(self.images[row])).scaled(720, 330, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def save(self):
        try:
            text = self.edit.toPlainText()
            parse_script(text, self.lecture.count)
            backup = self.lecture.script.with_suffix('.txt.bak')
            if not backup.exists():
                backup.write_bytes(self.lecture.script.read_bytes())
            temp = self.lecture.script.with_suffix('.txt.tmp')
            temp.write_text(text, encoding='utf-8')
            temp.replace(self.lecture.script)
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, '대본 확인', str(exc))


class MainWindow(QMainWindow):
    def __init__(self, config):
        super().__init__()
        self.config = config
        saved = load_json(config, {})
        self.saved = {**DEFAULTS, **saved}
        self.worker = None
        self.lectures = []
        self.setWindowTitle('AI Lecture Video Maker')
        self.resize(1100, 850)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        title = QLabel('AI Lecture Video Maker')
        title.setStyleSheet('font-size:26px; font-weight:700; padding:12px')
        layout.addWidget(title)
        self.controls = QWidget()
        form = QFormLayout(self.controls)
        self.input = QLineEdit(saved.get('input', ''))
        self.output = QLineEdit(saved.get('output', ''))
        for label, field in [('강의 폴더', self.input), ('출력 폴더', self.output)]:
            row = QHBoxLayout()
            row.addWidget(field)
            button = QPushButton('찾아보기')
            button.clicked.connect(lambda checked=False, f=field: self.browse(f))
            row.addWidget(button)
            form.addRow(label, row)
        self.voice = QComboBox()
        self.voice.setEditable(True)
        self.voice.addItems(['ko-KR-InJoonNeural', 'ko-KR-HyunsuNeural', 'ko-KR-SunHiNeural'])
        self.voice.setCurrentText(self.saved['voice'])
        form.addRow('음성 (이름 직접 입력 가능)', self.voice)
        self.rate = QSpinBox(); self.rate.setRange(-30,30); self.rate.setSuffix('%'); self.rate.setValue(self.saved['rate'])
        self.pitch = QSpinBox(); self.pitch.setRange(-30,30); self.pitch.setSuffix('Hz'); self.pitch.setValue(self.saved['pitch'])
        self.gap = QDoubleSpinBox(); self.gap.setRange(0,3); self.gap.setSingleStep(.1); self.gap.setSuffix('초'); self.gap.setValue(self.saved['gap'])
        self.crf = QSpinBox(); self.crf.setRange(20,23); self.crf.setValue(self.saved['crf'])
        self.pause_limit = QDoubleSpinBox(); self.pause_limit.setRange(0,1); self.pause_limit.setSingleStep(.05); self.pause_limit.setDecimals(2); self.pause_limit.setSuffix('초'); self.pause_limit.setValue(self.saved['pause_limit'])
        self.pause_limit.setSpecialValueText('원본 쉼 유지')
        self.pause_limit.setToolTip('0.8초 이상인 무음만 줄입니다. 읽는 속도는 바꾸지 않습니다. 0이면 끕니다.')
        form.addRow('문장 사이 긴 쉼 조정', self.pause_limit)
        for label, widget in [('속도',self.rate), ('피치',self.pitch), ('음성 뒤 여백',self.gap), ('영상 품질 CRF · 1920×1080 / 30fps',self.crf)]:
            form.addRow(label, widget)
        self.backend = QComboBox(); self.backend.addItems(['PowerPoint','LibreOffice']); self.backend.setCurrentText(self.saved['backend'])
        form.addRow('PPT 변환', self.backend)
        self.fade = QCheckBox('각 슬라이드 페이드 인/아웃'); self.fade.setChecked(self.saved['fade'])
        self.continue_errors = QCheckBox('오류 발생 시 다음 강의 계속'); self.continue_errors.setChecked(self.saved['continue_errors'])
        form.addRow(self.fade, self.continue_errors)
        layout.addWidget(self.controls)
        buttons = QHBoxLayout()
        self.actions = []
        for label, callback in [('폴더 검색',self.scan),('전체 선택',lambda:self.select_all(True)),('선택 해제',lambda:self.select_all(False)),('대본 검토',self.review),('음성 미리듣기',self.preview),('선택 강의 제작',self.start),('전체 제작',lambda:self.start(True))]:
            button = QPushButton(label); button.clicked.connect(callback); buttons.addWidget(button); self.actions.append(button)
        layout.addLayout(buttons)
        self.table = QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(['선택','강의','슬라이드','상태'])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(1,220)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table, 1)
        self.bar = QProgressBar(); layout.addWidget(self.bar)
        self.logs = QPlainTextEdit(); self.logs.setReadOnly(True); self.logs.setMaximumHeight(120); layout.addWidget(self.logs)
        footer = QHBoxLayout()
        self.stop = QPushButton('취소'); self.stop.setEnabled(False); self.stop.clicked.connect(self.cancel)
        footer.addWidget(self.stop)
        for label, callback in [('출력 폴더 열기',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(self.output.text()))),('로그 폴더 열기',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(config.parent/'logs'))))]:
            button = QPushButton(label); button.clicked.connect(callback); footer.addWidget(button)
        layout.addLayout(footer)
        if self.input.text():
            self.scan()

    def settings(self):
        return dict(voice=self.voice.currentText().strip(),rate=self.rate.value(),pitch=self.pitch.value(),gap=self.gap.value(),crf=self.crf.value(),backend=self.backend.currentText(),fade=self.fade.isChecked(),continue_errors=self.continue_errors.isChecked(),pause_limit=self.pause_limit.value())

    def browse(self, field):
        folder = QFileDialog.getExistingDirectory(self, '폴더 선택', field.text())
        if folder:
            field.setText(folder)
            if field is self.input:
                if not self.output.text():
                    self.output.setText(str(Path(folder).parent/'outputs'))
                self.scan()

    def scan(self):
        try:
            self.lectures = discover(Path(self.input.text()))
            self.table.setRowCount(len(self.lectures))
            for row, lecture in enumerate(self.lectures):
                item = QTableWidgetItem()
                item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Unchecked if lecture.error else Qt.Checked)
                if lecture.error:
                    item.setFlags(Qt.NoItemFlags)
                self.table.setItem(row,0,item)
                for column, value in enumerate([lecture.name,str(lecture.count),lecture.error or '준비 완료'],1):
                    self.table.setItem(row,column,QTableWidgetItem(value))
            self.logs.appendPlainText(f'{len(self.lectures)}개 강의 검색 · 오류 파일은 제작에서 제외됩니다.')
        except Exception as exc:
            self.show_error(str(exc))

    def select_all(self, selected):
        for row, lecture in enumerate(self.lectures):
            if not lecture.error:
                self.table.item(row,0).setCheckState(Qt.Checked if selected else Qt.Unchecked)

    def launch(self, action, result=None):
        if self.worker is not None:
            return
        self.controls.setEnabled(False)
        self.table.setEnabled(False)
        for button in self.actions:
            button.setEnabled(False)
        self.stop.setEnabled(True)
        self.worker = Worker(action)
        self.worker.progress.connect(self.progress)
        self.worker.error.connect(self.show_error)
        if result:
            self.worker.result.connect(result)
        self.worker.finished.connect(self.finished)
        self.worker.start()

    def finished(self):
        self.worker.deleteLater()
        self.worker = None
        self.controls.setEnabled(True)
        self.table.setEnabled(True)
        for button in self.actions:
            button.setEnabled(True)
        self.stop.setEnabled(False)
        self.logs.appendPlainText('작업 종료 · 강의별 상태를 확인하세요.')

    def show_error(self, text):
        self.logs.appendPlainText(text)
        QMessageBox.warning(self,'작업 안내',text)

    def progress(self, name, stage, percent):
        self.bar.setValue(percent)
        self.logs.appendPlainText(name+' · '+stage)
        for row, lecture in enumerate(self.lectures):
            if lecture.name == name:
                self.table.item(row,3).setText(stage)

    def start(self, all_lectures=False):
        lectures = [l for i,l in enumerate(self.lectures) if not l.error and (all_lectures or self.table.item(i,0).checkState()==Qt.Checked)]
        if not lectures or not self.output.text().strip():
            self.show_error('제작할 강의와 출력 폴더를 선택하세요.')
            return
        settings = self.settings()
        project, output = Path(self.input.text()).resolve(), Path(self.output.text()).resolve()
        save_json(self.config, {**settings,'input':str(project),'output':str(output)})
        self.bar.setValue(0)
        self.launch(lambda w:process(lectures,project,output,settings,w.cancel,w.progress.emit))

    def preview(self):
        settings = self.settings()
        self.launch(lambda w:synthesize('안녕하세요. 인공지능 강의 음성 미리듣기입니다.',settings,self.config.parent/'cache'/'preview',w.cancel)[0],
                    lambda path:QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))))

    def review(self):
        row = self.table.currentRow()
        if row < 0:
            self.show_error('검토할 강의 행을 선택하세요.')
            return
        lecture = self.lectures[row]
        if not lecture.ppt or not lecture.script or not lecture.count:
            self.show_error('정상적인 PPTX와 TXT가 필요합니다.')
            return
        backend = self.backend.currentText()
        project = Path(self.input.text()).resolve()
        def action(w):
            folder = project/'cache'/'slides'/key(file_hash(lecture.ppt),backend)
            return convert(lecture.ppt,folder,lecture.count,backend,w.cancel)
        def show(images):
            editor = ScriptEditor(lecture,images,self)
            if editor.exec():
                self.scan()
        self.launch(action,show)

    def cancel(self):
        if self.worker:
            self.worker.cancel.set()
            self.logs.appendPlainText('취소 요청 · 진행 중인 PowerPoint 호출은 반환 후 중단됩니다.')

    def closeEvent(self, event):
        if self.worker is not None:
            self.cancel()
            self.logs.appendPlainText('작업 종료 후 창을 닫아 주세요.')
            event.ignore()
        else:
            event.accept()
