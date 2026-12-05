@echo off
rem URL test co dinh, tu cap nhat React va Python khi sua source.
pushd "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python tools\dev.py
) else (
  py -3 tools\dev.py
)
popd
pause
