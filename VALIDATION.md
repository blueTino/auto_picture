# 검증 결과

## Qt DLL 오류 수정 배포

사용자 PC의 `DLL load failed while importing QtWidgets: 지정된 프로시저를 찾을 수 없습니다` 오류는 기존 Qt 6.12 EXE에서도 재현되었습니다. Visual C++ 런타임 버전 통일만으로 해결되지 않았습니다. GUI 의존성을 PySide6 6.8.3으로 고정하고 깨끗한 `.venv-release` 환경에서 다시 빌드했습니다. 런타임 DLL도 배포 폴더 내에서 통일했습니다.

- 배포 환경 `pip check`: 충돌 없음.
- 회귀 테스트 11개 통과.
- **수정된 EXE 자체 실행**: 개발용 Python/Qt PATH 없이, 별도 한글 작업 폴더에서 offscreen QApplication과 MainWindow 생성 성공, Qt 6.8.3, 정상 종료 코드 0. 보고서 `qa/배포 실행 검사/frozen-smoke.json`.
- 사용자 대상 PC의 수정본 재시험은 별도 확인 필요.
- 이후 빌드 스크립트는 런타임 정리 및 EXE 창 생성 검사가 실패하면 배포 완료로 표시하지 않습니다.

검증일: 2026-10-25 (Asia/Seoul)

환경: Windows, Python 3.11.9, PySide6 6.12.0, edge-tts 7.3.1, pywin32 312, PyInstaller 6.22.3.

추가 검증: 실제 사용자 1강 앞 3페이지 원문 전체 음성에서 0.8초 이상, -45dB 미만의 긴 무음을 탐지하고 가운데 부분을 제거해 약 0.35초씩 남김. 말소리 재생 속도 -8%와 피치 -12Hz는 유지. 3페이지 영상 길이 481.132초에서 397.496초로 감소. 최종 전체 디코딩 통과. 단위·GUI 회귀 테스트 총 11개 통과. 사람이 실제 청취하여 자연스러움을 평가하는 검토는 사용자 확인 필요.

## 통과

- `.venv` 생성 및 `requirements.txt` 의존성 설치.
- `python -m compileall -q app main.py`.
- `python -m unittest discover -s tests -v`: 9개 테스트 통과.
- 대본 번호·누락·중복·빈 구간 검증, 긴 텍스트 무손실 분할, UTF-8 BOM 및 한글·공백 경로 검색.
- JSON 저장·읽기, 손상 JSON 기본값 처리, 취소 상태의 subprocess 실행 방지.
- TTS 실패를 오류로 기록하고 최종 MP4를 생성하지 않는 처리 (모의 TTS).
- 21강 순차 처리, 완료된 결과 건너뛰기, 대본 변경 시 해당 강의 재처리 (외부 미디어 구성요소를 대체한 모의 테스트).
- PySide6 offscreen GUI 생성 및 기본 음성·속도·피치·취소 버튼 상태.
- 실제 PowerPoint COM으로 `examples/lecture_01.pptx` 생성 후 슬라이드 2장을 `qa/한글 공백 슬라이드`에 PNG로 변환, Pillow 무결성 검사 통과.
- 실제 edge-tts 온라인 요청으로 InJoon / -8% / -12Hz 테스트 음성 저장 성공 (`qa/tts_sample.mp3`). FFprobe 길이 검사는 수행하지 않음.
- PyInstaller Windows onedir 빌드 성공. `dist/AILectureVideoMaker/AILectureVideoMaker.exe` 생성.
- 추가 설치: FFmpeg/FFprobe 9.0.2 Essentials를 `tools` 및 EXE의 `_internal/tools`에 설치. 배포처 SHA-256 대조 통과. LICENSE 및 배포처 README 포함.
- 실제 예제 PPTX → PowerPoint PNG → edge-tts → 슬라이드별 FFmpeg 렌더링 → 최종 MP4 연결 완료.
- 최종 예제 영상: `qa/실제 영상 출력/lecture_01.mp4`, 16.861333초. FFprobe로 H.264 / 1920×1080 / 30fps / AAC / 48kHz 확인. FFmpeg로 전체 영상·오디오 디코딩 오류 없음 확인.
- 바탕화면 `AI Lecture Video Maker` 바로가기 생성.

## 아직 검증하지 않은 항목

- 사람이 직접 재생하며 발음·전환 시점·청취 품질을 평가하는 검토는 미수행. 자동 스트림·길이·디코딩 검사는 통과.
- 21강의 실제 장시간 영상 제작과 중간 강제 종료 후 복구는 미검증.
- LibreOffice 변환, 실제 네트워크 장애 중 재시도, 디스크 부족, 응답 없는 PowerPoint는 미검증.
- 패키징된 EXE의 새 PC 실행 및 전체 제작은 미검증. 빌드 성공을 전체 동작 검증으로 간주하지 않음.

최종 실사용 전 `README.md`의 Windows 통합 검증 절차를 수행하세요. 로그의 `TTS failed` 예외는 의도적으로 실패를 주입하는 테스트의 출력이며 테스트 실패가 아닙니다.
