@echo off
rem Tu mo Python va dung dia chi HTTP, khong mo file HTML truc tiep.
pushd "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python tools\launch.py
) else (
  py -3 tools\launch.py
)
popd
pause
