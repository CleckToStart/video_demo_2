#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统启动脚本 - 自动启动MediaMTX服务和Flask应用
"""

import os
import sys
import time
import subprocess
import logging
import signal
import threading
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('system_startup.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# 设置控制台输出编码
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
logger = logging.getLogger(__name__)

class SystemManager:
    """系统管理器 - 负责启动和管理所有服务"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.mediamtx_process = None
        self.flask_process = None
        self.running = True
        
        # 检查必要文件
        self.mediamtx_path = self.project_root / 'mediamtx-main'
        self.mediamtx_executable = self.mediamtx_path / ('mediamtx.exe' if os.name == 'nt' else 'mediamtx')
        self.mediamtx_config = self.mediamtx_path / 'mediamtx.yml'
        self.flask_app = self.project_root / 'app.py'
        
    def check_prerequisites(self):
        """检查启动前提条件"""
        logger.info("检查系统前提条件...")
        
        # 检查MediaMTX
        if not self.mediamtx_path.exists():
            logger.error(f"MediaMTX目录不存在: {self.mediamtx_path}")
            return False
            
        if not self.mediamtx_executable.exists():
            logger.error(f"MediaMTX可执行文件不存在: {self.mediamtx_executable}")
            logger.error("请从以下地址下载MediaMTX Windows版本:")
            logger.error("https://github.com/bluenviron/mediamtx/releases")
            logger.error("下载 mediamtx_v*_windows_amd64.zip 文件")
            logger.error("解压后将 mediamtx.exe 文件放入 mediamtx-main 目录")
            return False
            
        if not self.mediamtx_config.exists():
            logger.error(f"MediaMTX配置文件不存在: {self.mediamtx_config}")
            return False
            
        # 检查Flask应用
        if not self.flask_app.exists():
            logger.error(f"Flask应用文件不存在: {self.flask_app}")
            return False
            
        # 检查Python依赖
        try:
            import flask
            import psutil
            logger.info("Python依赖检查通过")
        except ImportError as e:
            logger.error(f"缺少Python依赖: {e}")
            return False
            
        # 检查FFmpeg
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                  capture_output=True, 
                                  text=True, 
                                  timeout=5)
            if result.returncode == 0:
                logger.info("FFmpeg检查通过")
            else:
                logger.warning("FFmpeg可能未正确安装")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            logger.warning("FFmpeg未找到或无法执行")
            
        logger.info("前提条件检查完成")
        return True
        
    def start_mediamtx(self):
        """启动MediaMTX服务"""
        try:
            logger.info("启动MediaMTX服务...")
            
            cmd = [str(self.mediamtx_executable), str(self.mediamtx_config)]
            
            self.mediamtx_process = subprocess.Popen(
                cmd,
                cwd=str(self.mediamtx_path),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            # 等待服务启动
            time.sleep(3)
            
            if self.mediamtx_process.poll() is None:
                logger.info("MediaMTX服务启动成功")
                return True
            else:
                stdout, stderr = self.mediamtx_process.communicate()
                logger.error(f"MediaMTX启动失败: {stderr.decode()}")
                return False
                
        except Exception as e:
            logger.error(f"启动MediaMTX时出错: {e}")
            return False
            
    def start_flask_app(self):
        """启动Flask应用"""
        try:
            logger.info("启动Flask应用...")
            
            # 使用当前Python解释器启动Flask应用
            cmd = [sys.executable, str(self.flask_app)]
            
            # 设置环境变量，告知app.py是通过系统脚本启动的
            env = os.environ.copy()
            env['STARTED_BY_SYSTEM'] = 'true'
            
            self.flask_process = subprocess.Popen(
                cmd,
                cwd=str(self.project_root),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding='utf-8',
                errors='ignore',
                env=env
            )
            
            # 等待Flask应用启动
            time.sleep(5)
            
            if self.flask_process.poll() is None:
                logger.info("Flask应用启动成功")
                logger.info("访问地址: http://localhost:5000")
                return True
            else:
                stdout, stderr = self.flask_process.communicate()
                logger.error(f"Flask应用启动失败: {stderr}")
                return False
                
        except Exception as e:
            logger.error(f"启动Flask应用时出错: {e}")
            return False
            
    def monitor_services(self):
        """监控服务状态"""
        logger.info("开始监控服务状态...")
        
        while self.running:
            try:
                # 检查MediaMTX状态
                if self.mediamtx_process and self.mediamtx_process.poll() is not None:
                    logger.warning("MediaMTX服务意外停止，尝试重启...")
                    if self.start_mediamtx():
                        logger.info("MediaMTX服务重启成功")
                    else:
                        logger.error("MediaMTX服务重启失败")
                        
                # 检查Flask应用状态
                if self.flask_process and self.flask_process.poll() is not None:
                    logger.warning("Flask应用意外停止，尝试重启...")
                    if self.start_flask_app():
                        logger.info("Flask应用重启成功")
                    else:
                        logger.error("Flask应用重启失败")
                        
                time.sleep(10)  # 每10秒检查一次
                
            except Exception as e:
                logger.error(f"监控服务时出错: {e}")
                time.sleep(5)
                
    def stop_services(self):
        """停止所有服务"""
        logger.info("正在停止所有服务...")
        self.running = False
        
        # 停止Flask应用
        if self.flask_process:
            try:
                self.flask_process.terminate()
                self.flask_process.wait(timeout=5)
                logger.info("Flask应用已停止")
            except subprocess.TimeoutExpired:
                self.flask_process.kill()
                logger.info("Flask应用已强制停止")
            except Exception as e:
                logger.error(f"停止Flask应用时出错: {e}")
                
        # 停止MediaMTX
        if self.mediamtx_process:
            try:
                self.mediamtx_process.terminate()
                self.mediamtx_process.wait(timeout=5)
                logger.info("MediaMTX服务已停止")
            except subprocess.TimeoutExpired:
                self.mediamtx_process.kill()
                logger.info("MediaMTX服务已强制停止")
            except Exception as e:
                logger.error(f"停止MediaMTX服务时出错: {e}")
                
    def start_system(self):
        """启动整个系统"""
        logger.info("=" * 50)
        logger.info("多摄像头视频流监控系统启动中...")
        logger.info("=" * 50)
        
        # 检查前提条件
        if not self.check_prerequisites():
            logger.error("前提条件检查失败，系统启动中止")
            return False
            
        # 启动MediaMTX
        if not self.start_mediamtx():
            logger.error("MediaMTX启动失败，系统启动中止")
            return False
            
        # 启动Flask应用
        if not self.start_flask_app():
            logger.error("Flask应用启动失败，正在清理...")
            self.stop_services()
            return False
            
        logger.info("=" * 50)
        logger.info("系统启动完成！")
        logger.info("访问地址: http://localhost:5000")
        logger.info("MediaMTX RTSP端口: 8554")
        logger.info("MediaMTX HLS端口: 8888")
        logger.info("按 Ctrl+C 停止系统")
        logger.info("=" * 50)
        
        # 启动监控线程
        monitor_thread = threading.Thread(target=self.monitor_services, daemon=True)
        monitor_thread.start()
        
        return True
        
    def signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"接收到信号 {signum}，正在关闭系统...")
        self.stop_services()
        sys.exit(0)

def main():
    """主函数"""
    system_manager = SystemManager()
    
    # 注册信号处理器
    signal.signal(signal.SIGINT, system_manager.signal_handler)
    signal.signal(signal.SIGTERM, system_manager.signal_handler)
    
    try:
        # 启动系统
        if system_manager.start_system():
            # 保持主线程运行
            while system_manager.running:
                time.sleep(1)
        else:
            logger.error("系统启动失败")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("用户中断，正在关闭系统...")
    except Exception as e:
        logger.error(f"系统运行时出错: {e}")
    finally:
        system_manager.stop_services()
        logger.info("系统已关闭")

if __name__ == '__main__':
    main()