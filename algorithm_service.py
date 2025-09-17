#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
算法模块服务
模拟目标检测算法处理RTSP视频流
"""

import subprocess
import threading
import time
import logging
from typing import Dict, Optional
import signal
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AlgorithmProcessor:
    """算法处理器类"""
    
    def __init__(self):
        self.active_processes: Dict[str, subprocess.Popen] = {}
        self.process_lock = threading.Lock()
        self.running = True
        
        # 注册信号处理器
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"接收到信号 {signum}，正在关闭算法服务...")
        self.running = False
        self.cleanup_all()
    
    def start_processing(self, camera_id: str, input_rtsp: str, output_rtsp: str) -> bool:
        """
        开始处理指定摄像头的视频流
        
        Args:
            camera_id: 摄像头ID
            input_rtsp: 输入RTSP流地址
            output_rtsp: 输出RTSP流地址
            
        Returns:
            bool: 是否成功启动
        """
        try:
            with self.process_lock:
                # 如果已经在处理，先停止
                if camera_id in self.active_processes:
                    self.stop_processing(camera_id)
                
                # 模拟算法处理的FFmpeg命令
                # 这里使用FFmpeg的视频滤镜来模拟算法处理效果
                # 实际项目中，这里应该是调用真实的算法模块
                cmd = [
                    'ffmpeg',
                    '-i', input_rtsp,  # 输入RTSP流
                    '-vf', 'drawtext=text="Algorithm Processed":fontsize=30:fontcolor=red:x=10:y=10',  # 模拟算法处理效果
                    '-c:v', 'libx264',  # 视频编码器
                    '-preset', 'ultrafast',  # 编码预设
                    '-tune', 'zerolatency',  # 零延迟调优
                    '-c:a', 'aac',  # 音频编码器
                    '-f', 'rtsp',  # 输出格式
                    '-rtsp_transport', 'tcp',  # RTSP传输协议
                    output_rtsp,  # 输出RTSP流
                    '-y'  # 覆盖输出文件
                ]
                
                logger.info(f"启动算法处理: {camera_id}")
                logger.info(f"输入流: {input_rtsp}")
                logger.info(f"输出流: {output_rtsp}")
                
                # 启动FFmpeg进程
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                )
                
                self.active_processes[camera_id] = process
                
                # 启动监控线程
                monitor_thread = threading.Thread(
                    target=self._monitor_process,
                    args=(camera_id, process),
                    daemon=True
                )
                monitor_thread.start()
                
                logger.info(f"算法处理已启动: {camera_id}")
                return True
                
        except Exception as e:
            logger.error(f"启动算法处理失败 {camera_id}: {e}")
            return False
    
    def stop_processing(self, camera_id: str) -> bool:
        """
        停止处理指定摄像头的视频流
        
        Args:
            camera_id: 摄像头ID
            
        Returns:
            bool: 是否成功停止
        """
        try:
            with self.process_lock:
                if camera_id not in self.active_processes:
                    logger.warning(f"摄像头 {camera_id} 未在处理中")
                    return True
                
                process = self.active_processes[camera_id]
                
                # 尝试优雅终止
                try:
                    process.terminate()
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    # 强制杀死进程
                    process.kill()
                    process.wait(timeout=2)
                except Exception as e:
                    logger.error(f"终止进程时出错: {e}")
                
                # 清理进程记录
                del self.active_processes[camera_id]
                logger.info(f"算法处理已停止: {camera_id}")
                return True
                
        except Exception as e:
            logger.error(f"停止算法处理失败 {camera_id}: {e}")
            return False
    
    def _monitor_process(self, camera_id: str, process: subprocess.Popen):
        """监控进程状态"""
        try:
            while self.running and process.poll() is None:
                time.sleep(1)
            
            # 进程结束，清理记录
            with self.process_lock:
                if camera_id in self.active_processes:
                    del self.active_processes[camera_id]
                    
            if process.returncode != 0 and self.running:
                logger.error(f"算法处理进程异常退出 {camera_id}: 返回码 {process.returncode}")
                # 获取错误信息
                try:
                    _, stderr = process.communicate(timeout=1)
                    if stderr:
                        logger.error(f"错误信息: {stderr.decode('utf-8', errors='ignore')}")
                except:
                    pass
            
        except Exception as e:
            logger.error(f"监控进程时出错 {camera_id}: {e}")
    
    def get_processing_status(self) -> Dict[str, bool]:
        """获取所有摄像头的处理状态"""
        with self.process_lock:
            status = {}
            for camera_id, process in self.active_processes.items():
                status[camera_id] = process.poll() is None
            return status
    
    def list_active_cameras(self) -> list:
        """获取正在处理的摄像头列表"""
        with self.process_lock:
            return list(self.active_processes.keys())
    
    def cleanup_all(self):
        """清理所有进程"""
        logger.info("正在清理所有算法处理进程...")
        with self.process_lock:
            camera_ids = list(self.active_processes.keys())
            
        for camera_id in camera_ids:
            self.stop_processing(camera_id)
        
        logger.info("所有算法处理进程已清理完成")
    
    def simulate_algorithm_result(self, camera_id: str) -> Dict[str, str]:
        """
        模拟算法处理结果
        
        Args:
            camera_id: 摄像头ID
            
        Returns:
            Dict: 模拟的算法结果
        """
        import random
        
        # 模拟目标检测结果
        results = {
            "camera_id": camera_id,
            "detection_count": str(random.randint(0, 10)),
            "confidence": f"{random.uniform(0.7, 0.99):.2f}",
            "processing_time": f"{random.uniform(10, 50):.1f}ms",
            "status": "processing" if camera_id in self.active_processes else "stopped",
            "timestamp": str(int(time.time()))
        }
        
        return results

# 全局算法处理器实例
algorithm_processor = AlgorithmProcessor()

def main():
    """主函数 - 用于测试"""
    logger.info("算法服务启动")
    
    try:
        # 保持服务运行
        while algorithm_processor.running:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("接收到中断信号")
    finally:
        algorithm_processor.cleanup_all()
        logger.info("算法服务已关闭")

if __name__ == "__main__":
    main()