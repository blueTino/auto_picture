import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
from app.core.script_parser import parse_script, split_text
from app.core.project_loader import discover
from app.core.storage import key, save_json, load_json, DEFAULTS
from app.core.media import Cancelled, run
from app.core.batch_processor import process
import sys


def make_ppt(path, count=2):
    with ZipFile(path, 'w') as archive:
        archive.writestr('ppt/presentation.xml', '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldIdLst>'+''.join(f'<p:sldId id="{i+256}"/>' for i in range(count))+'</p:sldIdLst></p:presentation>')


class CoreTests(unittest.TestCase):
    def test_markers(self):
        self.assertEqual(parse_script('[슬라이드 2]\n둘\n[슬라이드 1]\n하나',2), ['하나','둘'])
        self.assertEqual(parse_script('슬라이드 1\n하나\n2페이지\n둘',2),['하나','둘'])

    def test_reject_invalid(self):
        for text in ['자유 대본','[슬라이드 1]\n','[슬라이드 1]\na\n[슬라이드 1]\nb','[슬라이드 3]\na','앞 내용\n[슬라이드 1]\na']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_script(text,1)

    def test_split_lossless(self):
        for text in ['한글 문장입니다.\n다음 문장! '*600,'가'*5001,' '*3001]:
            parts = split_text(text)
            self.assertEqual(''.join(parts),text)
            self.assertTrue(all(0 < len(p) <= 1500 for p in parts))

    def test_discover_unicode_and_orphans(self):
        with tempfile.TemporaryDirectory(prefix='한글 공백 ') as directory:
            root = Path(directory)
            make_ppt(root/'강의 02.pptx')
            (root/'강의 02.txt').write_text('[슬라이드 1]\na\n[슬라이드 2]\nb',encoding='utf-8-sig')
            (root/'강의 03.txt').write_text('고아',encoding='utf-8')
            lectures = discover(root)
            self.assertEqual(len(lectures),2)
            self.assertFalse(lectures[0].error)
            self.assertTrue(lectures[1].error)

    def test_storage(self):
        self.assertNotEqual(key('text',-8),key('text',-9))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'state.json'
            save_json(path,{'한글':True})
            self.assertEqual(load_json(path,{}),{'한글':True})
            path.write_text('{',encoding='utf-8')
            self.assertEqual(load_json(path,{}),{})

    def test_subprocess_unicode_and_cancel(self):
        cancel=threading.Event()
        self.assertEqual(run([sys.executable,'-c','print("hello")'],cancel).strip(),'hello')
        cancel.set()
        with self.assertRaises(Cancelled):
            run([sys.executable,'-c','import time; time.sleep(20)'],cancel)

    def test_failed_tts_never_completed(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            make_ppt(root/'01.pptx')
            (root/'01.txt').write_text('[슬라이드 1]\na\n[슬라이드 2]\nb',encoding='utf-8')
            lectures=discover(root)
            events=[]
            with patch('app.core.batch_processor.executable',return_value='ffmpeg'), patch('app.core.batch_processor.convert',return_value=[root/'1.png',root/'2.png']), patch('app.core.batch_processor.synthesize',side_effect=RuntimeError('TTS failed')):
                process(lectures,root,root/'out',DEFAULTS,threading.Event(),lambda *args:events.append(args))
            self.assertEqual(load_json(root/'cache'/'state.json',{})['01']['status'],'오류')
            self.assertFalse((root/'out'/'01.mp4').exists())
            self.assertTrue(any('TTS failed' in event[1] for event in events))

    def test_21_lectures_resume_and_changed_script(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for i in range(21):
                make_ppt(root/f'{i:02d}.pptx',1)
                (root/f'{i:02d}.txt').write_text('[슬라이드 1]\n강의 내용',encoding='utf-8')
            image=root/'image.png'; image.write_bytes(b'image')
            audio=root/'audio.mp3'; audio.write_bytes(b'audio')
            def fake_render(image,audio,output,*args):
                output.write_bytes(b'video')
            def fake_concat(paths,output,cancel):
                output.write_bytes(b'final')
            with patch('app.core.batch_processor.executable',return_value='ffmpeg'), patch('app.core.batch_processor.convert',return_value=[image]), patch('app.core.batch_processor.synthesize',return_value=(audio,1.0)) as tts, patch('app.core.batch_processor.render',side_effect=fake_render), patch('app.core.batch_processor.concat',side_effect=fake_concat), patch('app.core.batch_processor.probe',return_value=1.5):
                process(discover(root),root,root/'out',DEFAULTS,threading.Event(),lambda *args:None)
                self.assertEqual(len(list((root/'out').glob('*.mp4'))),21)
                self.assertEqual(tts.call_count,21)
                process(discover(root),root,root/'out',DEFAULTS,threading.Event(),lambda *args:None)
                self.assertEqual(tts.call_count,21)
                (root/'00.txt').write_text('[슬라이드 1]\n변경된 내용',encoding='utf-8')
                process(discover(root),root,root/'out',DEFAULTS,threading.Event(),lambda *args:None)
                self.assertEqual(tts.call_count,22)


if __name__=='__main__':
    unittest.main()
