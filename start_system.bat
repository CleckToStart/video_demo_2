@echo off
chcp 65001 >nul
echo ========================================
echo 多摄像头视频流监控系统启动器
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo 错误: 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

REM 切换到项目目录
cd /d "%~dp0"

REM 检查必要文件
if not exist "start_system.py" (
    echo 错误: 未找到start_system.py文件
    pause
    exit /b 1
)

if not exist "app.py" (
    echo 错误: 未找到app.py文件
    pause
    exit /b 1
)

if not exist "mediamtx-main\mediamtx.exe" (
    echo 警告: 找不到 MediaMTX 可执行文件
    echo 请先运行 download_mediamtx.py 下载 MediaMTX
    echo.
    set /p choice="是否现在下载 MediaMTX? (y/N): "
    if /i "!choice!"=="y" (
        echo 开始下载 MediaMTX...
        python download_mediamtx.py
        if errorlevel 1 (
            echo MediaMTX 下载失败
            pause
            exit /b 1
        )
    ) else (
        echo 请手动下载 MediaMTX 后再启动系统
        pause
        exit /b 1
    )
)

echo 正在启动系统...
echo.

REM 启动Python系统管理器
python start_system.py

REM 如果程序异常退出，显示错误信息
if %errorlevel% neq 0 (
    echo.
    echo 系统启动失败，错误代码: %errorlevel%
    echo 请检查日志文件 system_startup.log 获取详细信息
    pause
)

echo.
echo 系统已关闭
pause