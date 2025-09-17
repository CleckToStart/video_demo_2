#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频流处理测试脚本
用于测试RTSP到HLS转码功能的改进
"""

import time
import requests
import json
from video_processor import VideoProcessor

def test_video_processor():
    """
    测试VideoProcessor类的改进功能
    """
    print("=== 测试VideoProcessor类 ===")
    
    # 创建处理器实例
    processor = VideoProcessor()
    
    # 测试用的RTSP URL（这里使用示例URL，实际测试时需要替换为真实的RTSP流）
    test_rtsp_url = "rtsp://admin:password@192.168.1.100:554/h264/ch1/main/av_stream"
    test_stream_name = "test_stream"
    
    print(f"测试RTSP URL: {test_rtsp_url}")
    print(f"流名称: {test_stream_name}")
    
    # 测试启动流
    print("\n1. 启动视频流转码...")
    success = processor.start_rtsp_to_hls(test_rtsp_url, test_stream_name)
    
    if success:
        print("✓ 流启动成功，m3u8文件已生成")
        
        # 检查状态
        print("\n2. 检查流状态...")
        status = processor.get_stream_status(test_stream_name)
        print(f"状态信息: {json.dumps(status, indent=2, ensure_ascii=False)}")
        
        # 等待一段时间
        print("\n3. 等待10秒后再次检查状态...")
        time.sleep(10)
        
        status = processor.get_stream_status(test_stream_name)
        print(f"更新后状态: {json.dumps(status, indent=2, ensure_ascii=False)}")
        
        # 停止流
        print("\n4. 停止视频流...")
        stop_success = processor.stop_stream(test_stream_name)
        print(f"停止结果: {'成功' if stop_success else '失败'}")
        
    else:
        print("✗ 流启动失败（可能是RTSP URL无效或网络问题）")
    
    # 清理资源
    processor.cleanup_all()
    print("\n测试完成")

def test_api_endpoints():
    """
    测试Flask API端点
    """
    print("\n=== 测试Flask API端点 ===")
    
    base_url = "http://localhost:5000"
    test_data = {
        "rtsp_url": "rtsp://admin:password@192.168.1.100:554/h264/ch1/main/av_stream",
        "stream_name": "api_test_stream"
    }
    
    try:
        # 测试启动流API
        print("\n1. 测试启动流API...")
        response = requests.post(
            f"{base_url}/api/start_stream",
            json=test_data,
            timeout=60  # 增加超时时间，因为现在会等待m3u8文件生成
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✓ API响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
            
            if result.get('success'):
                stream_name = result.get('stream_name', 'api_test_stream')
                
                # 测试状态API
                print("\n2. 测试状态查询API...")
                status_response = requests.get(f"{base_url}/api/stream_status/{stream_name}")
                
                if status_response.status_code == 200:
                    status_result = status_response.json()
                    print(f"✓ 状态API响应: {json.dumps(status_result, indent=2, ensure_ascii=False)}")
                
                # 测试停止API
                print("\n3. 测试停止流API...")
                stop_response = requests.post(
                    f"{base_url}/api/stop_stream",
                    json={"stream_name": stream_name}
                )
                
                if stop_response.status_code == 200:
                    stop_result = stop_response.json()
                    print(f"✓ 停止API响应: {json.dumps(stop_result, indent=2, ensure_ascii=False)}")
        else:
            print(f"✗ API请求失败: {response.status_code} - {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ 无法连接到Flask服务器，请确保服务器正在运行")
    except requests.exceptions.Timeout:
        print("✗ API请求超时，可能是m3u8文件生成时间较长")
    except Exception as e:
        print(f"✗ API测试失败: {e}")

def main():
    """
    主测试函数
    """
    print("视频流处理功能测试")
    print("=" * 50)
    
    # 选择测试模式
    print("\n请选择测试模式:")
    print("1. 测试VideoProcessor类（直接测试）")
    print("2. 测试Flask API端点（需要先启动Flask服务器）")
    print("3. 全部测试")
    
    choice = input("\n请输入选择 (1/2/3): ").strip()
    
    if choice == "1":
        test_video_processor()
    elif choice == "2":
        test_api_endpoints()
    elif choice == "3":
        test_video_processor()
        test_api_endpoints()
    else:
        print("无效选择")
        return
    
    print("\n" + "=" * 50)
    print("测试完成！")
    print("\n改进说明:")
    print("- 现在启动流时会等待m3u8文件完全生成")
    print("- 增加了文件有效性检查")
    print("- 改进了前端状态显示")
    print("- 增加了更详细的错误处理")

if __name__ == "__main__":
    main()