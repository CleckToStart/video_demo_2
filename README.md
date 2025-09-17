# 多摄像头视频流监控系统

基于MediaMTX的实时视频流处理和算法分析系统，支持多摄像头RTSP输入、HLS输出和实时算法处理。

## 系统架构

```
海康威视摄像头 → MediaMTX → HLS流 → 前端显示
       ↓
   算法模块处理 → MediaMTX → HLS流 → 前端显示
```

## 主要功能

- **多摄像头支持**: 支持动态添加/删除RTSP摄像头源
- **实时流媒体**: 基于MediaMTX的RTSP到HLS转码
- **算法处理**: 独立的Python算法服务，模拟目标检测
- **双流显示**: 同时显示原始视频流和算法处理后的视频流
- **系统监控**: 实时显示系统资源使用情况和摄像头状态
- **算法结果**: 滚动显示算法处理结果和检测信息

## 技术栈

- **流媒体服务**: MediaMTX (RTSP/HLS)
- **后端**: Flask + Python
- **前端**: HTML5 + JavaScript + HLS.js
- **算法处理**: FFmpeg + Python
- **系统监控**: psutil

## 快速开始

### 1. 环境准备

确保已安装Python 3.7+：
```bash
python --version
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 下载MediaMTX

**方式一：自动下载（推荐）**
```bash
python download_mediamtx.py
```

**方式二：手动下载**
1. 访问 [MediaMTX Releases](https://github.com/bluenviron/mediamtx/releases)
2. 下载 `mediamtx_v*_windows_amd64.zip` 文件
3. 解压后将 `mediamtx.exe` 文件放入 `mediamtx-main` 目录

### 4. 启动系统

**方式一：使用批处理文件（推荐）**
```bash
# 双击运行（会自动检查并下载MediaMTX）
start_system.bat
```

**方式二：手动启动**
```bash
# 启动系统
python start_system.py
```

### 4. 访问系统

打开浏览器访问：http://localhost:5000

## 系统配置

### MediaMTX配置

配置文件：`mediamtx-main/mediamtx.yml`

- RTSP端口：8554
- HLS端口：8888
- 支持的路径：
  - `/camera/{id}` - 原始摄像头流
  - `/algorithm/{id}` - 算法处理后流
  - `/test` - 测试流

### 摄像头配置

通过Web界面添加摄像头：

1. 点击"添加摄像头"按钮
2. 输入摄像头ID和RTSP地址
3. 点击"添加"完成配置

支持的RTSP地址格式：
```
rtsp://username:password@ip:port/path
rtsp://192.168.1.100:554/Streaming/Channels/101
```

## API接口

### 摄像头管理

- `GET /api/cameras` - 获取所有摄像头
- `POST /api/cameras` - 添加摄像头
- `DELETE /api/cameras/<camera_id>` - 删除摄像头
- `POST /api/cameras/<camera_id>/start` - 启动摄像头流
- `POST /api/cameras/<camera_id>/stop` - 停止摄像头流

### 算法控制

- `POST /api/algorithm/<camera_id>/start` - 启动算法处理
- `POST /api/algorithm/<camera_id>/stop` - 停止算法处理
- `GET /api/algorithm/<camera_id>/result` - 获取算法结果

### 系统状态

- `GET /api/system/status` - 获取系统状态
- `GET /api/system/cameras` - 获取活跃摄像头列表

## 文件结构

```
video_demo_2/
├── app.py                 # Flask主应用
├── algorithm_service.py   # 算法处理服务
├── start_system.py       # 系统启动管理器
├── start_system.bat      # Windows启动脚本
├── templates/
│   └── index.html        # 前端页面
├── mediamtx-main/
│   ├── mediamtx.exe      # MediaMTX可执行文件
│   └── mediamtx.yml      # MediaMTX配置文件
└── README.md             # 项目说明
```

## 使用说明

### 添加摄像头

1. 在Web界面点击"添加摄像头"
2. 输入摄像头ID（如：camera1）
3. 输入RTSP地址
4. 点击"添加"按钮

### 启动视频流

1. 在摄像头列表中找到目标摄像头
2. 点击"启动"按钮开始视频流
3. 原始视频将在左侧显示

### 启动算法处理

1. 确保摄像头流已启动
2. 点击"启动算法"按钮
3. 算法处理后的视频将在右侧显示
4. 算法结果将在右侧滚动菜单中显示

### 监控系统状态

右侧面板实时显示：
- 摄像头数量
- CPU使用率
- 内存使用率
- 磁盘使用率
- MediaMTX服务状态
- 算法处理结果

## 故障排除

### 常见问题

1. **MediaMTX启动失败**
   - 检查端口8554和8888是否被占用
   - 确认mediamtx.exe文件存在且有执行权限

2. **摄像头连接失败**
   - 验证RTSP地址是否正确
   - 检查网络连接和摄像头状态
   - 确认用户名密码正确

3. **算法处理失败**
   - 检查FFmpeg是否正确安装
   - 确认原始视频流正常

4. **前端无法加载视频**
   - 检查浏览器是否支持HLS
   - 确认MediaMTX HLS服务正常
   - 查看浏览器控制台错误信息

### 日志文件

- `system_startup.log` - 系统启动日志
- MediaMTX日志在控制台输出

## 开发说明

### 扩展算法模块

修改 `algorithm_service.py` 中的 `AlgorithmProcessor` 类：

```python
def start_processing(self, camera_id, input_rtsp, output_rtsp):
    # 在这里添加你的算法处理逻辑
    # 当前使用FFmpeg进行模拟处理
    pass
```

### 自定义前端界面

修改 `templates/index.html` 文件来自定义界面布局和样式。

### 添加新的API接口

在 `app.py` 中添加新的Flask路由来扩展API功能。

## 许可证

本项目仅供学习和研究使用。