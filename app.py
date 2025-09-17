#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask后端服务 - 集成mediamtx和算法模块
支持多摄像头视频流处理
"""

from flask import Flask, render_template, request, jsonify
import subprocess
import threading
import time
import logging
import signal
import atexit
import os
import psutil
import json
from algorithm_service import algorithm_processor

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MediaMTXManager:
    """MediaMTX服务管理器"""
    
    def __init__(self):
        self.process = None
        self.running = False
        self.mediamtx_path = os.path.join(os.getcwd(), 'mediamtx-main')
        self.config_path = os.path.join(self.mediamtx_path, 'mediamtx.yml')
    
    def start_mediamtx(self):
        """启动MediaMTX服务"""
        try:
            if self.is_running():
                logger.info("MediaMTX服务已在运行")
                return True
            
            # 检查可执行文件
            executable = os.path.join(self.mediamtx_path, 'mediamtx.exe' if os.name == 'nt' else 'mediamtx')
            if not os.path.exists(executable):
                logger.error(f"MediaMTX可执行文件不存在: {executable}")
                return False
            
            # 启动MediaMTX
            cmd = [executable, self.config_path]
            logger.info(f"启动MediaMTX: {' '.join(cmd)}")
            
            self.process = subprocess.Popen(
                cmd,
                cwd=self.mediamtx_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding='utf-8',
                errors='ignore',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            # 等待服务启动
            time.sleep(3)
            
            if self.process.poll() is None:
                self.running = True
                logger.info("MediaMTX服务启动成功")
                return True
            else:
                logger.error("MediaMTX服务启动失败")
                return False
                
        except Exception as e:
            logger.error(f"启动MediaMTX服务时出错: {e}")
            return False
    
    def stop_mediamtx(self):
        """停止MediaMTX服务"""
        try:
            if self.process and self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=2)
                
                self.running = False
                logger.info("MediaMTX服务已停止")
            
        except Exception as e:
            logger.error(f"停止MediaMTX服务时出错: {e}")
    
    def is_running(self):
        """检查MediaMTX是否在运行"""
        return self.process and self.process.poll() is None

class CameraManager:
    """摄像头管理器"""
    
    def __init__(self):
        self.cameras = {}  # camera_id: {rtsp_url, status, algorithm_enabled}
        self.camera_lock = threading.Lock()
    
    def add_camera(self, camera_id: str, rtsp_url: str, enable_algorithm: bool = True):
        """添加摄像头"""
        with self.camera_lock:
            self.cameras[camera_id] = {
                'rtsp_url': rtsp_url,
                'status': 'inactive',
                'algorithm_enabled': enable_algorithm,
                'original_stream': f'rtsp://localhost:8554/camera_original_{camera_id}',
                'processed_stream': f'rtsp://localhost:8554/camera_processed_{camera_id}',
                'original_hls': f'http://localhost:8888/camera_original_{camera_id}/index.m3u8',
                'processed_hls': f'http://localhost:8888/camera_processed_{camera_id}/index.m3u8'
            }
            logger.info(f"摄像头已添加: {camera_id}")
    
    def remove_camera(self, camera_id: str):
        """移除摄像头"""
        with self.camera_lock:
            if camera_id in self.cameras:
                # 停止相关流
                self.stop_camera_streams(camera_id)
                del self.cameras[camera_id]
                logger.info(f"摄像头已移除: {camera_id}")
                return True
            return False
    
    def start_camera_streams(self, camera_id: str):
        """启动摄像头流"""
        if camera_id not in self.cameras:
            return False
        
        camera = self.cameras[camera_id]
        
        try:
            # 启动原始流转发到MediaMTX
            original_cmd = [
                'ffmpeg',
                '-i', camera['rtsp_url'],
                '-c', 'copy',
                '-f', 'rtsp',
                '-rtsp_transport', 'tcp',
                camera['original_stream'],
                '-y'
            ]
            
            logger.info(f"启动原始流转发: {camera_id}")
            original_process = subprocess.Popen(
                original_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            # 等待原始流稳定
            time.sleep(2)
            
            # 如果启用算法处理
            if camera['algorithm_enabled']:
                success = algorithm_processor.start_processing(
                    camera_id,
                    camera['original_stream'],
                    camera['processed_stream']
                )
                if not success:
                    logger.error(f"启动算法处理失败: {camera_id}")
            
            camera['status'] = 'active'
            logger.info(f"摄像头流启动成功: {camera_id}")
            return True
            
        except Exception as e:
            logger.error(f"启动摄像头流失败 {camera_id}: {e}")
            return False
    
    def stop_camera_streams(self, camera_id: str):
        """停止摄像头流"""
        if camera_id not in self.cameras:
            return False
        
        try:
            # 停止算法处理
            algorithm_processor.stop_processing(camera_id)
            
            # 更新状态
            self.cameras[camera_id]['status'] = 'inactive'
            logger.info(f"摄像头流已停止: {camera_id}")
            return True
            
        except Exception as e:
            logger.error(f"停止摄像头流失败 {camera_id}: {e}")
            return False
    
    def get_camera_list(self):
        """获取摄像头列表"""
        with self.camera_lock:
            return dict(self.cameras)
    
    def get_camera_status(self, camera_id: str):
        """获取摄像头状态"""
        if camera_id in self.cameras:
            camera = self.cameras[camera_id].copy()
            # 添加算法处理状态
            algorithm_status = algorithm_processor.get_processing_status()
            camera['algorithm_status'] = algorithm_status.get(camera_id, False)
            return camera
        return None

# 全局管理器实例
def load_camera_config():
    """从配置文件加载摄像头配置"""
    config_file = 'camera_config.json'
    try:
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config.get('cameras', [])
        else:
            logger.warning(f"配置文件 {config_file} 不存在，使用默认配置")
            return []
    except Exception as e:
        logger.error(f"加载摄像头配置失败: {e}")
        return []

mediamtx_manager = MediaMTXManager()
camera_manager = CameraManager()

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/api/cameras', methods=['GET'])
def get_cameras():
    """获取所有摄像头"""
    try:
        cameras = camera_manager.get_camera_list()
        return jsonify({
            'success': True,
            'cameras': cameras,
            'count': len(cameras)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cameras', methods=['POST'])
def add_camera():
    """添加摄像头"""
    try:
        data = request.get_json()
        camera_id = data.get('camera_id')
        rtsp_url = data.get('rtsp_url')
        enable_algorithm = data.get('enable_algorithm', True)
        
        if not camera_id or not rtsp_url:
            return jsonify({'success': False, 'error': '缺少必要参数'}), 400
        
        camera_manager.add_camera(camera_id, rtsp_url, enable_algorithm)
        
        return jsonify({
            'success': True,
            'message': f'摄像头 {camera_id} 添加成功'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cameras/<camera_id>', methods=['DELETE'])
def remove_camera(camera_id):
    """移除摄像头"""
    try:
        success = camera_manager.remove_camera(camera_id)
        if success:
            return jsonify({
                'success': True,
                'message': f'摄像头 {camera_id} 移除成功'
            })
        else:
            return jsonify({'success': False, 'error': '摄像头不存在'}), 404
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cameras/<camera_id>/start', methods=['POST'])
def start_camera(camera_id):
    """启动摄像头流"""
    try:
        success = camera_manager.start_camera_streams(camera_id)
        if success:
            return jsonify({
                'success': True,
                'message': f'摄像头 {camera_id} 启动成功'
            })
        else:
            return jsonify({'success': False, 'error': '启动失败'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cameras/<camera_id>/stop', methods=['POST'])
def stop_camera(camera_id):
    """停止摄像头流"""
    try:
        success = camera_manager.stop_camera_streams(camera_id)
        if success:
            return jsonify({
                'success': True,
                'message': f'摄像头 {camera_id} 停止成功'
            })
        else:
            return jsonify({'success': False, 'error': '停止失败'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/cameras/<camera_id>/status', methods=['GET'])
def get_camera_status(camera_id):
    """获取摄像头状态"""
    try:
        status = camera_manager.get_camera_status(camera_id)
        if status:
            return jsonify({
                'success': True,
                'status': status
            })
        else:
            return jsonify({'success': False, 'error': '摄像头不存在'}), 404
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/algorithm/<camera_id>/result', methods=['GET'])
def get_algorithm_result(camera_id):
    """获取算法处理结果"""
    try:
        result = algorithm_processor.simulate_algorithm_result(camera_id)
        return jsonify({
            'success': True,
            'result': result
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/system/status', methods=['GET'])
def get_system_status():
    """获取系统状态"""
    try:
        # 获取系统资源使用情况
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # 获取摄像头数量
        cameras = camera_manager.get_camera_list()
        active_cameras = sum(1 for cam in cameras.values() if cam['status'] == 'active')
        
        return jsonify({
            'success': True,
            'system': {
                'cpu_usage': f'{cpu_percent:.1f}%',
                'memory_usage': f'{memory.percent:.1f}%',
                'disk_usage': f'{disk.percent:.1f}%',
                'camera_count': str(len(cameras)),
                'active_cameras': str(active_cameras),
                'mediamtx_status': 'running' if mediamtx_manager.is_running() else 'stopped'
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def cleanup_on_exit():
    """程序退出时清理所有资源"""
    try:
        logger.info("正在清理资源...")
        
        # 停止所有摄像头流
        cameras = camera_manager.get_camera_list()
        for camera_id in cameras.keys():
            camera_manager.stop_camera_streams(camera_id)
        
        # 清理算法处理器
        algorithm_processor.cleanup_all()
        
        # 停止MediaMTX
        mediamtx_manager.stop_mediamtx()
        
        logger.info("资源清理完成")
    except Exception as e:
        logger.error(f"清理资源时出错: {e}")

def signal_handler(signum, frame):
    """信号处理器"""
    logger.info(f"接收到关闭信号 {signum}，正在清理资源...")
    cleanup_on_exit()
    os._exit(0)

# 注册清理函数
atexit.register(cleanup_on_exit)
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

if __name__ == '__main__':
    try:
        # 检查是否通过start_system.py启动
        import sys
        started_by_system = any('start_system.py' in arg for arg in sys.argv) or os.environ.get('STARTED_BY_SYSTEM') == 'true'
        
        if not started_by_system:
            # 只有直接运行app.py时才启动MediaMTX服务
            logger.info("正在启动MediaMTX服务...")
            if not mediamtx_manager.start_mediamtx():
                logger.error("MediaMTX服务启动失败，程序退出")
                exit(1)
        else:
            logger.info("检测到通过系统启动脚本运行，跳过MediaMTX启动")
        
        # 从配置文件加载摄像头
        logger.info("加载摄像头配置...")
        cameras_config = load_camera_config()
        
        if cameras_config:
            for cam_config in cameras_config:
                try:
                    camera_manager.add_camera(
                        cam_config['id'],
                        cam_config['rtsp_url'],
                        cam_config.get('enable_algorithm', True)
                    )
                    logger.info(f"已加载摄像头: {cam_config['id']} - {cam_config.get('name', '未命名')}")
                except Exception as e:
                    logger.warning(f"摄像头 {cam_config['id']} 加载失败: {e}，跳过该摄像头")
        else:
            logger.warning("未找到摄像头配置，请编辑 camera_config.json 文件添加摄像头")
            logger.info("系统将以无摄像头模式启动，您可以通过Web界面添加摄像头")
        
        logger.info("Flask应用启动中...")
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=False,
            use_reloader=False,
            threaded=True
        )
        
    except KeyboardInterrupt:
        logger.info("接收到中断信号")
    except Exception as e:
        logger.error(f"应用启动失败: {e}")
    finally:
        cleanup_on_exit()