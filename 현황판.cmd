@echo off
chcp 65001 >nul
rem 개발 현황판: _작업관리\ 의 계획·진행 파일을 읽어 _작업관리\현황판.html 을 새로 만들어 열고, 보고서(PDF) 메뉴를 띄운다. (키트판 2026-12-15.2)
rem 키트 파일은 모두 _작업관리\ 에 있다. 이 파일과 그 폴더를 지우면 키트 흔적이 없어진다.
rem UTF-8 로 저장하고 위에서 코드 페이지를 65001 로 바꾼다(콘솔 코드 페이지가 949 든 65001 이든 한글 이름을 읽게).
python -X utf8 "%~dp0_작업관리\tools\현황판.py"
if errorlevel 1 (
  pause
  exit /b 1
)
start "" "%~dp0_작업관리\현황판.html"
python -X utf8 "%~dp0_작업관리\tools\보고서.py" 메뉴
if errorlevel 1 pause
