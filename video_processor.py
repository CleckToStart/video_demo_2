import os
import subprocess
import threading
import time
import psutil
from pathlib import Path

class VideoProcessor:
    def __init__(self, output_dir="static/hls"):
        self.output_dir = output_dir
        self.processes = {}
        self.is_running = {}
        
        # 确保输出目录存在
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
    
    def start_rtsp_to_hls(self, rtsp_url, stream_name="stream"):
        """
        启动RTSP到HLS的转码进程
        
        Args:
            rtsp_url (str): RTSP视频流地址
            stream_name (str): 流名称，用于生成输出文件
        
        Returns:
            bool: 启动是否成功
        """
        if stream_name in self.is_running and self.is_running[stream_name]:
            print(f"Stream {stream_name} is already running")
            return False
        
        # 输出文件路径
        output_path = os.path.join(self.output_dir, f"{stream_name}.m3u8")
        segment_path = os.path.join(self.output_dir, f"{stream_name}_%03d.ts")
        
        # 清理可能存在的旧文件
        if os.path.exists(output_path):
            try:
                os.remove(output_path)
            except:
                pass
        
        # FFmpeg命令参数
        ffmpeg_cmd = [
            'ffmpeg',
            '-i', rtsp_url,
            '-c:v', 'libx264',          # 视频编码器
            '-c:a', 'aac',              # 音频编码器
            '-preset', 'fast',          # 编码预设
            '-g', '50',                 # GOP大小
            '-sc_threshold', '0',       # 场景切换阈值
            '-f', 'hls',                # 输出格式
            '-hls_time', '2',           # 每个片段时长(秒)
            '-hls_list_size', '10',     # 播放列表中保留的片段数
            '-hls_flags', 'delete_segments',  # 删除旧片段
            '-hls_segment_filename', segment_path,
            '-y',                       # 覆盖输出文件
            output_path
        ]
        
        try:
            # 启动FFmpeg进程
            process = subprocess.Popen(
                ffmpeg_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            self.processes[stream_name] = process
            self.is_running[stream_name] = True
            
            # 启动监控线程
            monitor_thread = threading.Thread(
                target=self._monitor_process,
                args=(stream_name, process)
            )
            monitor_thread.daemon = True
            monitor_thread.start()
            
            print(f"Started RTSP to HLS conversion for {stream_name}")
            
            # 等待m3u8文件生成
            if self._wait_for_m3u8_file(output_path, timeout=30):
                print(f"M3U8 file generated successfully for {stream_name}")
                return True
            else:
                print(f"Timeout waiting for M3U8 file generation for {stream_name}")
                self.stop_stream(stream_name)
                return False
            
        except Exception as e:
            print(f"Failed to start FFmpeg process: {e}")
            self.is_running[stream_name] = False
            if stream_name in self.processes:
                del self.processes[stream_name]
            return False
    
    def stop_stream(self, stream_name):
        """
        停止指定的视频流转码
        
        Args:
            stream_name (str): 流名称
        
        Returns:
            bool: 停止是否成功
        """
        if stream_name not in self.processes:
            print(f"Stream {stream_name} not found in processes")
            return False
        
        try:
            process = self.processes[stream_name]
            
            # 检查进程是否仍在运行
            if process.poll() is None:
                try:
                    # 尝试优雅地终止进程
                    process.terminate()
                    
                    # 等待进程结束，最多等待3秒
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        # 如果进程没有在3秒内结束，强制杀死
                        print(f"Force killing process for stream {stream_name}")
                        process.kill()
                        try:
                            process.wait(timeout=2)
                        except subprocess.TimeoutExpired:
                            print(f"Warning: Process for stream {stream_name} may still be running")
                            
                except (OSError, subprocess.SubprocessError) as e:
                    print(f"Error terminating process for stream {stream_name}: {e}")
                    # 尝试强制杀死进程
                    try:
                        process.kill()
                    except:
                        pass
            
            # 清理状态
            self.is_running[stream_name] = False
            if stream_name in self.processes:
                del self.processes[stream_name]
            
            print(f"Stopped stream {stream_name}")
            return True
            
        except Exception as e:
            print(f"Error stopping stream {stream_name}: {e}")
            # 确保清理状态，即使出现错误
            try:
                self.is_running[stream_name] = False
                if stream_name in self.processes:
                    del self.processes[stream_name]
            except:
                pass
            return False
    
    def _monitor_process(self, stream_name, process):
        """
        监控FFmpeg进程状态
        
        Args:
            stream_name (str): 流名称
            process: subprocess.Popen对象
        """
        try:
            stdout, stderr = process.communicate()
            
            if process.returncode != 0:
                print(f"FFmpeg process for {stream_name} exited with error:")
                print(f"STDERR: {stderr}")
            else:
                print(f"FFmpeg process for {stream_name} completed successfully")
                
        except Exception as e:
            print(f"Error monitoring process {stream_name}: {e}")
        
        finally:
            self.is_running[stream_name] = False
            if stream_name in self.processes:
                del self.processes[stream_name]
    
    def _wait_for_m3u8_file(self, file_path, timeout=30):
        """
        等待m3u8文件生成
        
        Args:
            file_path (str): m3u8文件路径
            timeout (int): 超时时间(秒)
        
        Returns:
            bool: 文件是否成功生成
        """
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if os.path.exists(file_path):
                # 文件存在，检查文件内容是否有效
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read().strip()
                        # 检查是否包含HLS标识和至少一个片段
                        if '#EXTM3U' in content and ('#EXTINF' in content or len(content) > 50):
                            return True
                except:
                    pass
            
            time.sleep(0.5)  # 每0.5秒检查一次
        
        return False
    
    def get_stream_status(self, stream_name):
        """
        获取流的状态
        
        Args:
            stream_name (str): 流名称
        
        Returns:
            dict: 包含状态信息的字典
        """
        status = {
            'running': self.is_running.get(stream_name, False),
            'process_exists': stream_name in self.processes,
            'output_file': os.path.join(self.output_dir, f"{stream_name}.m3u8")
        }
        
        # 检查输出文件是否存在
        status['output_exists'] = os.path.exists(status['output_file'])
        
        # 如果文件存在，检查文件内容是否有效
        if status['output_exists']:
            try:
                with open(status['output_file'], 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    status['file_valid'] = '#EXTM3U' in content and len(content) > 20
            except:
                status['file_valid'] = False
        else:
            status['file_valid'] = False
        
        return status
    
    def list_active_streams(self):
        """
        列出所有活跃的流
        
        Returns:
            list: 活跃流名称列表
        """
        return [name for name, running in self.is_running.items() if running]
    
    def cleanup_all(self):
        """
        清理所有进程和资源
        """
        if not self.processes:
            print("No active streams to clean up")
            return
            
        print(f"Cleaning up {len(self.processes)} active streams...")
        
        # 创建进程列表的副本，避免在迭代时修改字典
        stream_names = list(self.processes.keys())
        
        for stream_name in stream_names:
            try:
                print(f"Stopping stream: {stream_name}")
                self.stop_stream(stream_name)
            except Exception as e:
                print(f"Error cleaning up stream {stream_name}: {e}")
                # 强制清理状态
                try:
                    self.is_running[stream_name] = False
                    if stream_name in self.processes:
                        del self.processes[stream_name]
                except:
                    pass
        
        # 最终清理检查
        try:
            self.processes.clear()
            self.is_running.clear()
        except:
            pass
            
        print("All streams cleaned up")
    
    def __del__(self):
        """析构函数，确保资源清理"""
        try:
            self.cleanup_all()
        except Exception as e:
            print(f"Error in destructor cleanup: {e}")