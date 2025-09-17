#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MediaMTX自动下载脚本
"""

import os
import sys
import requests
import zipfile
import json
from pathlib import Path
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def get_latest_release_info():
    """获取最新版本信息"""
    try:
        url = "https://api.github.com/repos/bluenviron/mediamtx/releases/latest"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logger.error(f"获取版本信息失败: {e}")
        return None

def download_file(url, filepath):
    """下载文件"""
    try:
        logger.info(f"开始下载: {url}")
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded_size = 0
        
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded_size += len(chunk)
                    
                    if total_size > 0:
                        progress = (downloaded_size / total_size) * 100
                        print(f"\r下载进度: {progress:.1f}%", end='', flush=True)
        
        print()  # 换行
        logger.info(f"下载完成: {filepath}")
        return True
        
    except Exception as e:
        logger.error(f"下载失败: {e}")
        return False

def extract_mediamtx(zip_path, extract_to):
    """解压MediaMTX"""
    try:
        logger.info(f"解压文件: {zip_path}")
        
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            # 查找mediamtx.exe文件
            for file_info in zip_ref.filelist:
                if file_info.filename.endswith('mediamtx.exe'):
                    # 提取到指定目录
                    zip_ref.extract(file_info, extract_to)
                    
                    # 移动到正确位置
                    extracted_path = extract_to / file_info.filename
                    target_path = extract_to / 'mediamtx.exe'
                    
                    if extracted_path != target_path:
                        extracted_path.rename(target_path)
                    
                    logger.info(f"MediaMTX可执行文件已提取到: {target_path}")
                    return True
        
        logger.error("在压缩包中未找到mediamtx.exe文件")
        return False
        
    except Exception as e:
        logger.error(f"解压失败: {e}")
        return False

def main():
    """主函数"""
    logger.info("MediaMTX自动下载工具")
    logger.info("=" * 40)
    
    # 项目路径
    project_root = Path(__file__).parent
    mediamtx_dir = project_root / 'mediamtx-main'
    mediamtx_exe = mediamtx_dir / 'mediamtx.exe'
    
    # 检查是否已存在
    if mediamtx_exe.exists():
        logger.info(f"MediaMTX可执行文件已存在: {mediamtx_exe}")
        response = input("是否要重新下载最新版本? (y/N): ")
        if response.lower() not in ['y', 'yes']:
            logger.info("跳过下载")
            return
    
    # 确保目录存在
    mediamtx_dir.mkdir(exist_ok=True)
    
    # 获取最新版本信息
    logger.info("获取最新版本信息...")
    release_info = get_latest_release_info()
    
    if not release_info:
        logger.error("无法获取版本信息，请手动下载")
        logger.error("下载地址: https://github.com/bluenviron/mediamtx/releases")
        return
    
    version = release_info['tag_name']
    logger.info(f"最新版本: {version}")
    
    # 查找Windows AMD64版本的下载链接
    download_url = None
    for asset in release_info['assets']:
        if 'windows_amd64.zip' in asset['name']:
            download_url = asset['browser_download_url']
            break
    
    if not download_url:
        logger.error("未找到Windows AMD64版本的下载链接")
        return
    
    # 下载文件
    zip_filename = f"mediamtx_{version}_windows_amd64.zip"
    zip_path = project_root / zip_filename
    
    if download_file(download_url, zip_path):
        # 解压文件
        if extract_mediamtx(zip_path, mediamtx_dir):
            logger.info("MediaMTX下载和安装完成!")
            
            # 清理下载的压缩包
            try:
                zip_path.unlink()
                logger.info("清理临时文件完成")
            except Exception as e:
                logger.warning(f"清理临时文件失败: {e}")
            
            logger.info("现在可以运行 start_system.py 启动系统")
        else:
            logger.error("解压失败")
    else:
        logger.error("下载失败")
    
    logger.info("=" * 40)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("\n用户中断下载")
    except Exception as e:
        logger.error(f"程序执行出错: {e}")
    
    input("\n按回车键退出...")