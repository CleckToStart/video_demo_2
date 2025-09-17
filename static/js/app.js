class VideoStreamApp {
    constructor() {
        this.hls = null;
        this.currentStreamName = null;
        this.statusCheckInterval = null;
        this.isPlaying = false;
        
        this.initializeElements();
        this.bindEvents();
        this.updateUI();
        
        this.log('系统', '应用初始化完成');
    }
    
    initializeElements() {
        // 获取DOM元素
        this.elements = {
            rtspUrl: document.getElementById('rtspUrl'),
            streamName: document.getElementById('streamName'),
            startBtn: document.getElementById('startBtn'),
            stopBtn: document.getElementById('stopBtn'),
            refreshBtn: document.getElementById('refreshBtn'),
            videoPlayer: document.getElementById('videoPlayer'),
            videoOverlay: document.getElementById('videoOverlay'),
            overlayText: document.getElementById('overlayText'),
            loadingSpinner: document.querySelector('.loading-spinner'),
            connectionStatus: document.getElementById('connectionStatus'),
            streamStatus: document.getElementById('streamStatus'),
            currentStream: document.getElementById('currentStream'),
            logContainer: document.getElementById('logContainer'),
            clearLogBtn: document.getElementById('clearLogBtn')
        };
    }
    
    bindEvents() {
        // 绑定按钮事件
        this.elements.startBtn.addEventListener('click', () => this.startStream());
        this.elements.stopBtn.addEventListener('click', () => this.stopStream());
        this.elements.refreshBtn.addEventListener('click', () => this.refreshStatus());
        this.elements.clearLogBtn.addEventListener('click', () => this.clearLog());
        
        // 绑定视频播放器事件
        this.elements.videoPlayer.addEventListener('loadstart', () => {
            this.log('视频', '开始加载视频流');
        });
        
        this.elements.videoPlayer.addEventListener('canplay', () => {
            this.log('视频', '视频流可以播放');
            this.hideOverlay();
        });
        
        this.elements.videoPlayer.addEventListener('error', (e) => {
            this.log('错误', `视频播放错误: ${e.message || '未知错误'}`);
            this.showOverlay('视频播放出错，请检查网络连接');
        });
        
        this.elements.videoPlayer.addEventListener('waiting', () => {
            this.log('视频', '视频缓冲中...');
            this.showOverlay('视频缓冲中...', true);
        });
        
        this.elements.videoPlayer.addEventListener('playing', () => {
            this.log('视频', '视频开始播放');
            this.hideOverlay();
        });
    }
    
    async startStream() {
        const rtspUrl = this.elements.rtspUrl.value.trim();
        const streamName = this.elements.streamName.value.trim() || 'stream';
        
        if (!rtspUrl) {
            this.log('错误', '请输入RTSP视频流地址');
            alert('请输入RTSP视频流地址');
            return;
        }
        
        if (!rtspUrl.startsWith('rtsp://')) {
            this.log('错误', 'RTSP地址格式不正确');
            alert('RTSP地址格式不正确，应以rtsp://开头');
            return;
        }
        
        this.log('操作', `开始启动视频流: ${streamName}`);
        this.showOverlay('正在连接RTSP流并生成HLS文件，请稍候...', true);
        this.setButtonsState(false, true, false);
        
        try {
            const response = await fetch('/api/start_stream', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    rtsp_url: rtspUrl,
                    stream_name: streamName
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.log('成功', result.message + ' - HLS文件已生成');
                this.currentStreamName = streamName;
                this.isPlaying = true;
                
                // 立即加载HLS流，因为后端已经等待文件生成完成
                this.loadHLSStream(result.hls_url);
                
                // 开始状态检查
                this.startStatusCheck();
                
                this.setButtonsState(false, false, true);
                this.updateStatusDisplay();
                
            } else {
                this.log('错误', result.message);
                this.showOverlay('启动失败: ' + result.message);
                this.setButtonsState(true, true, true);
            }
            
        } catch (error) {
            this.log('错误', `网络请求失败: ${error.message}`);
            this.showOverlay('网络连接失败，请检查服务器状态');
            this.setButtonsState(true, true, true);
        }
    }
    
    async stopStream() {
        if (!this.currentStreamName) {
            this.log('警告', '没有正在运行的视频流');
            return;
        }
        
        this.log('操作', `停止视频流: ${this.currentStreamName}`);
        this.showOverlay('正在停止视频流...', true);
        
        try {
            const response = await fetch('/api/stop_stream', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    stream_name: this.currentStreamName
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.log('成功', result.message);
                this.stopHLSStream();
                this.currentStreamName = null;
                this.isPlaying = false;
                
                this.stopStatusCheck();
                this.setButtonsState(true, true, true);
                this.updateStatusDisplay();
                this.showOverlay('视频流已停止');
                
            } else {
                this.log('错误', result.message);
            }
            
        } catch (error) {
            this.log('错误', `停止视频流失败: ${error.message}`);
        }
    }
    
    loadHLSStream(hlsUrl) {
        this.log('视频', `加载HLS流: ${hlsUrl}`);
        
        if (Hls.isSupported()) {
            // 如果已有HLS实例，先销毁
            if (this.hls) {
                this.hls.destroy();
            }
            
            this.hls = new Hls({
                debug: false,
                enableWorker: true,
                lowLatencyMode: true,
                backBufferLength: 90
            });
            
            this.hls.loadSource(hlsUrl);
            this.hls.attachMedia(this.elements.videoPlayer);
            
            this.hls.on(Hls.Events.MANIFEST_PARSED, () => {
                this.log('视频', 'HLS清单解析完成');
                this.elements.videoPlayer.play().catch(e => {
                    this.log('警告', '自动播放被阻止，请手动点击播放');
                });
            });
            
            this.hls.on(Hls.Events.ERROR, (event, data) => {
                this.log('错误', `HLS错误: ${data.type} - ${data.details}`);
                if (data.fatal) {
                    switch (data.type) {
                        case Hls.ErrorTypes.NETWORK_ERROR:
                            this.log('错误', '网络错误，尝试重新加载');
                            this.hls.startLoad();
                            break;
                        case Hls.ErrorTypes.MEDIA_ERROR:
                            this.log('错误', '媒体错误，尝试恢复');
                            this.hls.recoverMediaError();
                            break;
                        default:
                            this.log('错误', '无法恢复的HLS错误');
                            this.showOverlay('视频流加载失败');
                            break;
                    }
                }
            });
            
        } else if (this.elements.videoPlayer.canPlayType('application/vnd.apple.mpegurl')) {
            // Safari原生支持
            this.elements.videoPlayer.src = hlsUrl;
            this.log('视频', '使用原生HLS支持');
        } else {
            this.log('错误', '浏览器不支持HLS播放');
            this.showOverlay('浏览器不支持HLS视频播放');
        }
    }
    
    stopHLSStream() {
        if (this.hls) {
            this.hls.destroy();
            this.hls = null;
            this.log('视频', 'HLS流已停止');
        }
        
        this.elements.videoPlayer.src = '';
        this.elements.videoPlayer.load();
    }
    
    async refreshStatus() {
        if (!this.currentStreamName) {
            this.log('信息', '没有活跃的视频流');
            return;
        }
        
        try {
            const response = await fetch(`/api/stream_status/${this.currentStreamName}`);
            const result = await response.json();
            
            if (result.success) {
                const status = result.status;
                let statusMsg = `流状态: 运行=${status.running}, 文件存在=${status.output_exists}`;
                if (status.file_valid !== undefined) {
                    statusMsg += `, 文件有效=${status.file_valid}`;
                }
                this.log('信息', statusMsg);
                this.updateStatusDisplay(status);
            } else {
                this.log('错误', '获取状态失败: ' + result.message);
            }
            
        } catch (error) {
            this.log('错误', `状态检查失败: ${error.message}`);
        }
    }
    
    startStatusCheck() {
        this.stopStatusCheck();
        this.statusCheckInterval = setInterval(() => {
            this.refreshStatus();
        }, 5000); // 每5秒检查一次
    }
    
    stopStatusCheck() {
        if (this.statusCheckInterval) {
            clearInterval(this.statusCheckInterval);
            this.statusCheckInterval = null;
        }
    }
    
    updateStatusDisplay(status = null) {
        if (this.isPlaying) {
            this.elements.connectionStatus.textContent = '已连接';
            this.elements.connectionStatus.style.color = '#28a745';
            
            if (status) {
                let statusText = '';
                let statusColor = '';
                
                if (status.running && status.output_exists && status.file_valid) {
                    statusText = '运行中 (文件正常)';
                    statusColor = '#28a745';
                } else if (status.running && status.output_exists && !status.file_valid) {
                    statusText = '运行中 (文件生成中)';
                    statusColor = '#ffc107';
                } else if (status.running && !status.output_exists) {
                    statusText = '运行中 (等待文件)';
                    statusColor = '#ffc107';
                } else {
                    statusText = '已停止';
                    statusColor = '#dc3545';
                }
                
                this.elements.streamStatus.textContent = statusText;
                this.elements.streamStatus.style.color = statusColor;
            } else {
                this.elements.streamStatus.textContent = '运行中';
                this.elements.streamStatus.style.color = '#28a745';
            }
            
            this.elements.currentStream.textContent = this.currentStreamName;
        } else {
            this.elements.connectionStatus.textContent = '未连接';
            this.elements.connectionStatus.style.color = '#6c757d';
            this.elements.streamStatus.textContent = '未启动';
            this.elements.streamStatus.style.color = '#6c757d';
            this.elements.currentStream.textContent = '无';
        }
    }
    
    setButtonsState(start, stop, refresh) {
        this.elements.startBtn.disabled = !start;
        this.elements.stopBtn.disabled = !stop;
        this.elements.refreshBtn.disabled = !refresh;
    }
    
    updateUI() {
        this.setButtonsState(true, true, true);
        this.updateStatusDisplay();
    }
    
    showOverlay(text, showSpinner = false) {
        this.elements.overlayText.textContent = text;
        this.elements.loadingSpinner.classList.toggle('active', showSpinner);
        this.elements.videoOverlay.classList.remove('hidden');
    }
    
    hideOverlay() {
        this.elements.videoOverlay.classList.add('hidden');
        this.elements.loadingSpinner.classList.remove('active');
    }
    
    log(type, message) {
        const now = new Date();
        const timeStr = now.toLocaleTimeString();
        
        const logEntry = document.createElement('div');
        logEntry.className = `log-entry ${type.toLowerCase()}`;
        
        const timeSpan = document.createElement('span');
        timeSpan.className = 'log-time';
        timeSpan.textContent = `[${timeStr}]`;
        
        const messageSpan = document.createElement('span');
        messageSpan.className = 'log-message';
        messageSpan.textContent = message;
        
        logEntry.appendChild(timeSpan);
        logEntry.appendChild(messageSpan);
        
        this.elements.logContainer.appendChild(logEntry);
        
        // 自动滚动到底部
        this.elements.logContainer.scrollTop = this.elements.logContainer.scrollHeight;
        
        // 限制日志条数
        const logEntries = this.elements.logContainer.querySelectorAll('.log-entry');
        if (logEntries.length > 100) {
            logEntries[0].remove();
        }
    }
    
    clearLog() {
        this.elements.logContainer.innerHTML = '';
        this.log('系统', '日志已清空');
    }
}

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', () => {
    window.videoApp = new VideoStreamApp();
});

// 页面卸载时清理资源
window.addEventListener('beforeunload', () => {
    if (window.videoApp && window.videoApp.hls) {
        window.videoApp.hls.destroy();
    }
});