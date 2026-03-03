"""
串口设备网关服务器 - 实时状态更新版
"""
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import threading
import time
from datetime import datetime
import platform
import socket

app = Flask(__name__)
CORS(app)

# HTML模板 - 添加实时更新功能
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>串口设备网关 - 实时版</title>
    <style>
        :root {
            --primary-color: #3498db;
            --success-color: #2ecc71;
            --warning-color: #f39c12;
            --danger-color: #e74c3c;
            --dark-color: #2c3e50;
            --light-color: #ecf0f1;
        }
        
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            margin: 0; padding: 20px; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        
        .container { 
            max-width: 1400px; margin: auto; background: white; 
            padding: 30px; border-radius: 15px; 
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        
        .header { 
            text-align: center; margin-bottom: 30px; 
            padding-bottom: 20px; border-bottom: 3px solid var(--primary-color);
        }
        
        .header h1 { 
            color: var(--dark-color); margin: 0; 
            font-size: 2.5em; display: flex; align-items: center; justify-content: center;
            gap: 15px;
        }
        
        .status-bar { 
            background: var(--light-color); padding: 20px; 
            border-radius: 10px; margin: 20px 0; 
            display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }
        
        .status-item { 
            background: white; padding: 15px; border-radius: 8px; 
            text-align: center; border-left: 5px solid var(--primary-color);
            box-shadow: 0 3px 10px rgba(0,0,0,0.08);
        }
        
        .status-label { 
            font-size: 14px; color: #7f8c8d; text-transform: uppercase; 
            letter-spacing: 1px; margin-bottom: 5px;
        }
        
        .status-value { 
            font-size: 24px; font-weight: bold; color: var(--dark-color);
            font-family: 'Courier New', monospace;
        }
        
        .action-buttons { 
            display: flex; flex-wrap: wrap; gap: 10px; 
            margin: 20px 0; justify-content: center;
        }
        
        .btn { 
            padding: 12px 24px; border: none; border-radius: 8px; 
            cursor: pointer; font-weight: 600; font-size: 14px;
            transition: all 0.3s ease; display: flex; align-items: center;
            gap: 8px;
        }
        
        .btn-primary { background: var(--primary-color); color: white; }
        .btn-primary:hover { background: #2980b9; transform: translateY(-3px); }
        
        .btn-success { background: var(--success-color); color: white; }
        .btn-success:hover { background: #27ae60; transform: translateY(-3px); }
        
        .btn-warning { background: var(--warning-color); color: white; }
        .btn-warning:hover { background: #d35400; transform: translateY(-3px); }
        
        .btn-danger { background: var(--danger-color); color: white; }
        .btn-danger:hover { background: #c0392b; transform: translateY(-3px); }
        
        .btn-purple { background: #9b59b6; color: white; }
        .btn-purple:hover { background: #8e44ad; }
        
        .device-grid { 
            display: grid; grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 20px; margin: 30px 0;
        }
        
        .device-card { 
            background: white; border: 2px solid #e0e0e0; 
            border-radius: 12px; padding: 20px; transition: all 0.3s;
            position: relative; overflow: hidden;
        }
        
        .device-card:hover { 
            transform: translateY(-5px); box-shadow: 0 10px 30px rgba(0,0,0,0.15);
        }
        
        .device-card.connected { 
            border-color: var(--success-color); 
            background: linear-gradient(135deg, #e8f6f3 0%, #d1f2eb 100%);
        }
        
        .device-card.selected { 
            border-color: var(--primary-color); 
            border-width: 3px; background: #ebf5fb;
        }
        
        .device-status { 
            position: absolute; top: 15px; right: 15px; 
            padding: 5px 12px; border-radius: 20px; font-size: 12px;
            font-weight: bold; text-transform: uppercase;
        }
        
        .status-idle { background: #f8c471; color: #7d6608; }
        .status-connected { background: var(--success-color); color: white; }
        
        .device-info h3 { 
            color: var(--dark-color); margin: 0 0 10px 0; 
            font-size: 1.3em; display: flex; align-items: center; gap: 10px;
        }
        
        .device-meta { 
            color: #7f8c8d; font-size: 13px; 
            display: flex; gap: 15px; margin: 10px 0;
        }
        
        .device-actions { 
            margin-top: 20px; display: flex; gap: 10px;
        }
        
        .log-container { 
            background: var(--dark-color); color: white; 
            padding: 20px; border-radius: 10px; 
            height: 400px; overflow-y: auto; margin: 30px 0;
            font-family: 'Consolas', monospace; font-size: 13px;
        }
        
        .log-entry { 
            padding: 10px 0; border-bottom: 1px solid #34495e; 
            display: flex; align-items: flex-start; line-height: 1.4;
        }
        
        .log-time { 
            color: var(--primary-color); min-width: 90px; 
            font-size: 12px; opacity: 0.9;
        }
        
        .cmd-panel { 
            background: #f8f9fa; padding: 25px; border-radius: 10px; 
            margin: 20px 0; border: 2px solid #dee2e6;
        }
        
        .cmd-input { 
            width: 100%; padding: 15px; border: 2px solid #ddd; 
            border-radius: 8px; font-size: 16px; margin: 15px 0; 
            font-family: monospace; transition: border 0.3s;
        }
        
        .cmd-input:focus { 
            outline: none; border-color: var(--primary-color);
            box-shadow: 0 0 0 3px rgba(52, 152, 219, 0.2);
        }
        
        .quick-cmds { 
            display: flex; flex-wrap: wrap; gap: 8px; margin: 15px 0;
        }
        
        .quick-cmd { 
            padding: 8px 15px; background: #95a5a6; color: white; 
            border-radius: 6px; cursor: pointer; font-size: 13px;
            transition: background 0.3s;
        }
        
        .quick-cmd:hover { background: #7f8c8d; }
        
        .auto-refresh { 
            display: flex; align-items: center; gap: 10px; 
            margin: 20px 0; padding: 15px; background: #f8f9fa;
            border-radius: 8px;
        }
        
        .switch { position: relative; display: inline-block; width: 60px; height: 30px; }
        .switch input { opacity: 0; width: 0; height: 0; }
        .slider { 
            position: absolute; cursor: pointer; 
            top: 0; left: 0; right: 0; bottom: 0; 
            background-color: #ccc; transition: .4s;
        }
        .slider:before { 
            position: absolute; content: ""; height: 22px; width: 22px;
            left: 4px; bottom: 4px; background-color: white; transition: .4s;
        }
        input:checked + .slider { background-color: var(--success-color); }
        input:checked + .slider:before { transform: translateX(30px); }
        .slider.round { border-radius: 34px; }
        .slider.round:before { border-radius: 50%; }
        
        .connection-dot {
            display: inline-block; width: 10px; height: 10px;
            border-radius: 50%; margin-right: 8px;
        }
        
        .dot-connected { background: var(--success-color); animation: pulse 2s infinite; }
        .dot-disconnected { background: #95a5a6; }
        
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.5; }
            100% { opacity: 1; }
        }
        
        .update-badge {
            position: fixed; bottom: 20px; right: 20px;
            background: var(--primary-color); color: white;
            padding: 10px 20px; border-radius: 20px;
            font-size: 12px; box-shadow: 0 5px 15px rgba(0,0,0,0.2);
            display: none; z-index: 100;
        }
        
        .device-count { 
            font-size: 14px; color: #7f8c8d; 
            margin-top: 10px; text-align: center;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 串口设备网关控制台</h1>
            <p style="color: #7f8c8d; margin: 10px 0;">实时状态监控与设备管理</p>
        </div>

        <div class="status-bar">
            <div class="status-item">
                <div class="status-label">运行模式</div>
                <div class="status-value">{{ mode }}</div>
            </div>
            <div class="status-item">
                <div class="status-label">串口数量</div>
                <div class="status-value" id="port-count">0</div>
            </div>
            <div class="status-item">
                <div class="status-label">已连接</div>
                <div class="status-value" id="connected-count">0</div>
            </div>
            <div class="status-item">
                <div class="status-label">服务器时间</div>
                <div class="status-value" id="current-time">--:--:--</div>
            </div>
            <div class="status-item">
                <div class="status-label">运行时长</div>
                <div class="status-value" id="uptime">00:00:00</div>
            </div>
            <div class="status-item">
                <div class="status-label">服务器IP</div>
                <div class="status-value" id="server-ip">{{ server_ip }}</div>
            </div>
        </div>

        <div class="action-buttons">
            <button class="btn btn-primary" onclick="scanPorts()">
                <span>🔍</span>扫描串口
            </button>
            <button class="btn btn-success" onclick="refreshDevices()">
                <span>🔄</span>刷新状态
            </button>
            <button class="btn btn-warning" onclick="testSelectedPort()">
                <span>🧪</span>测试连接
            </button>
            <button class="btn btn-danger" onclick="clearLog()">
                <span>🗑️</span>清空日志
            </button>
            <button class="btn btn-purple" onclick="toggleAutoRefresh()">
                <span>⚡</span>自动刷新: <span id="auto-refresh-status">关闭</span>
            </button>
        </div>

        <div class="auto-refresh">
            <label>自动刷新状态:</label>
            <label class="switch">
                <input type="checkbox" id="auto-refresh-toggle">
                <span class="slider round"></span>
            </label>
            <span style="margin-left: 10px;">每 <span id="refresh-interval">5</span> 秒</span>
            <button onclick="changeInterval(-1)" style="margin-left: auto;">-</button>
            <button onclick="changeInterval(1)">+</button>
        </div>

        <h2>📋 串口设备列表 <span class="device-count" id="device-count">(0个设备)</span></h2>
        <div class="device-grid" id="device-grid">
            <!-- 设备卡片将通过JavaScript动态生成 -->
        </div>

        <h2>⚡ 命令控制面板</h2>
        <div class="cmd-panel">
            <div class="quick-cmds">
                <div class="quick-cmd" onclick="sendCommand('')">AT</div>
                <div class="quick-cmd" onclick="sendCommand('GMR')">GMR</div>
                <div class="quick-cmd" onclick="sendCommand('RST')">RST</div>
                <div class="quick-cmd" onclick="sendCommand('CWMODE?')">CWMODE?</div>
                <div class="quick-cmd" onclick="sendCommand('CWJAP?')">CWJAP?</div>
                <div class="quick-cmd" onclick="sendCommand('CWLAP')">CWLAP</div>
                <div class="quick-cmd" onclick="sendCommand('CIPSTA?')">CIPSTA?</div>
            </div>
            
            <input type="text" class="cmd-input" id="cmd-input" 
                   placeholder="输入AT命令 (如 GMR, RST, CWMODE=1)" 
                   value="GMR" 
                   onkeydown="if(event.key === 'Enter') sendCustomCommand()">
            
            <div class="action-buttons">
                <button class="btn btn-primary" onclick="sendCustomCommand()">
                    <span>🚀</span>发送命令
                </button>
                <button class="btn btn-success" onclick="clearBuffer()">
                    <span>🧹</span>清除缓冲区
                </button>
                <button class="btn btn-warning" onclick="disconnectAll()">
                    <span>🔓</span>断开所有
                </button>
            </div>
        </div>

        <h2>📝 实时通信日志</h2>
        <div class="log-container" id="log">
            <div class="log-entry">
                <span class="log-time">[系统]</span>
                <span class="log-content">串口网关已启动 - {{ mode }}</span>
            </div>
        </div>

        <div style="text-align: center; margin-top: 30px; color: #7f8c8d; font-size: 12px;">
            © 2024 串口设备网关 | 版本 2.0 | 最后更新: <span id="last-update">--:--:--</span>
        </div>
    </div>

    <div class="update-badge" id="update-badge">状态已更新</div>

    <script>
        // 全局变量
        let selectedPort = null;
        let systemStartTime = new Date("{{ start_time }}");
        let autoRefreshEnabled = false;
        let refreshInterval = 5; // 秒
        let refreshTimer = null;
        let lastUpdateTime = new Date();

        // 初始化页面
        function initPage() {
            console.log('页面初始化...');
            updateTime();
            updateUptime();
            updateLastUpdate();
            loadDevices();
            
            // 设置定时器
            setInterval(updateTime, 1000);
            setInterval(updateUptime, 1000);
            setInterval(updateLastUpdate, 1000);

            // 更新复选框状态 - 添加这几行
            document.getElementById('auto-refresh-toggle').checked = autoRefreshEnabled;
            document.getElementById('auto-refresh-status').textContent = autoRefreshEnabled ? '开启' : '关闭';            
            // 如果启用则启动自动刷新
            if (autoRefreshEnabled) {
                startAutoRefresh();
            }

            
            // 添加键盘快捷键
            setupKeyboardShortcuts();
            
            console.log('页面初始化完成');
        }

        // 设置键盘快捷键
        function setupKeyboardShortcuts() {
            document.addEventListener('keydown', function(e) {
                // Ctrl+Enter: 发送命令
                if (e.key === 'Enter' && e.ctrlKey) {
                    e.preventDefault();
                    sendCustomCommand();
                }
                // F5: 刷新设备列表
                if (e.key === 'F5') {
                    e.preventDefault();
                    refreshDevices();
                }
                // Ctrl+R: 扫描串口
                if (e.key === 'r' && e.ctrlKey) {
                    e.preventDefault();
                    scanPorts();
                }
                // Ctrl+D: 断开所有连接
                if (e.key === 'd' && e.ctrlKey) {
                    e.preventDefault();
                    disconnectAll();
                }
                // Ctrl+L: 清空日志
                if (e.key === 'l' && e.ctrlKey) {
                    e.preventDefault();
                    clearLog();
                }
            });
        }

        // 更新时间显示
        function updateTime() {
            const now = new Date();
            const timeStr = now.toLocaleTimeString('zh-CN', { hour12: false });
            document.getElementById('current-time').textContent = timeStr;
        }

        // 更新运行时间
        function updateUptime() {
            const now = new Date();
            const diff = now - systemStartTime;
            const hours = Math.floor(diff / (1000 * 60 * 60));
            const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
            const seconds = Math.floor((diff % (1000 * 60)) / 1000);
            document.getElementById('uptime').textContent = 
                `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        }

        // 更新最后更新时间
        function updateLastUpdate() {
            const now = new Date();
            const diff = Math.floor((now - lastUpdateTime) / 1000);
            if (diff > 0) {
                document.getElementById('last-update').textContent = 
                    `${now.toLocaleTimeString('zh-CN', { hour12: false })} (${diff}秒前)`;
            }
        }

        // 添加日志
        function addLog(content, type = 'info') {
            const now = new Date();
            const timeStr = now.toLocaleTimeString('zh-CN', { hour12: false });
            const log = document.getElementById('log');
            const entry = document.createElement('div');
            entry.className = 'log-entry';
            
            let icon = 'ℹ️';
            let color = '#ecf0f1';
            
            switch(type) {
                case 'command':
                    icon = '📤';
                    color = '#2ecc71';
                    break;
                case 'response':
                    icon = '📥';
                    color = '#3498db';
                    break;
                case 'success':
                    icon = '✅';
                    color = '#2ecc71';
                    break;
                case 'error':
                    icon = '❌';
                    color = '#e74c3c';
                    break;
                case 'warning':
                    icon = '⚠️';
                    color = '#f39c12';
                    break;
                case 'update':
                    icon = '🔄';
                    color = '#9b59b6';
                    break;
            }
            
            entry.innerHTML = `
                <span class="log-time">[${timeStr}]</span>
                <span class="log-content" style="color: ${color}">
                    ${icon} ${content}
                </span>
            `;
            
            log.appendChild(entry);
            log.scrollTop = log.scrollHeight;
            
            // 限制日志数量
            if (log.children.length > 200) {
                log.removeChild(log.firstChild);
            }
        }

        // 清空日志
        function clearLog() {
            const log = document.getElementById('log');
            log.innerHTML = `
                <div class="log-entry">
                    <span class="log-time">[系统]</span>
                    <span class="log-content">日志已清空</span>
                </div>
            `;
            addLog('日志已清空', 'update');
        }

        // 加载设备列表
        async function loadDevices() {
            try {
                const response = await fetch('/api/ports');
                const data = await response.json();
                
                if (data.success) {
                    updateDeviceGrid(data.ports);
                    updateStatusCounters(data);
                    lastUpdateTime = new Date();
                    
                    // 显示更新提示
                    showUpdateBadge();
                }
            } catch (error) {
                console.error('加载设备失败:', error);
            }
        }

        // 更新设备网格
        function updateDeviceGrid(ports) {
            const grid = document.getElementById('device-grid');
            const devices = Object.entries(ports);
            
            // 更新设备计数
            document.getElementById('device-count').textContent = `(${devices.length}个设备)`;
            
            // 如果设备列表为空，显示提示
            if (devices.length === 0) {
                grid.innerHTML = `
                    <div style="grid-column: 1 / -1; text-align: center; padding: 40px; color: #7f8c8d;">
                        <div style="font-size: 48px; margin-bottom: 20px;">🔌</div>
                        <h3>未检测到串口设备</h3>
                        <p>点击"扫描串口"按钮检测可用设备</p>
                    </div>
                `;
                return;
            }
            
            grid.innerHTML = '';
            
            devices.forEach(([port, info]) => {
                const card = createDeviceCard(port, info);
                grid.appendChild(card);
            });
        }

        // 创建设备卡片
        function createDeviceCard(port, info) {
            const card = document.createElement('div');
            card.className = 'device-card';
            card.id = `device-card-${port}`;
            
            const isConnected = info.status === '已连接';
            const isSelected = selectedPort === port;
            
            if (isConnected) card.classList.add('connected');
            if (isSelected) card.classList.add('selected');
            
            card.innerHTML = `
                <div class="device-status ${isConnected ? 'status-connected' : 'status-idle'}">
                    ${isConnected ? '已连接' : '空闲'}
                </div>
                <div class="device-info">
                    <h3>
                        <span class="connection-dot ${isConnected ? 'dot-connected' : 'dot-disconnected'}"></span>
                        🔌 ${port}
                    </h3>
                    <div class="device-desc">${info.description || '无描述'}</div>
                    <div class="device-meta">
                        <div>VID: ${info.vid || '未知'}</div>
                        <div>PID: ${info.pid || '未知'}</div>
                        <div>${info.device || ''}</div>
                    </div>
                    <div class="device-actions">
                        ${isConnected ? 
                            `<button class="btn btn-danger" onclick="disconnectPort('${port}', event)">
                                <span>🔓</span>断开
                            </button>
                            <button class="btn btn-warning" onclick="sendToPort('${port}', event)">
                                <span>📤</span>发送
                            </button>` :
                            `<button class="btn btn-success" onclick="connectPort('${port}', event)">
                                <span>🔗</span>连接
                            </button>`
                        }
                        <button class="btn ${isSelected ? 'btn-primary' : ''}" onclick="selectPort('${port}', event)">
                            <span>🎯</span>${isSelected ? '已选择' : '选择'}
                        </button>
                    </div>
                </div>
            `;
            
            return card;
        }

        // 更新状态计数器
        function updateStatusCounters(data) {
            document.getElementById('port-count').textContent = data.count;
            document.getElementById('connected-count').textContent = data.connected;
        }

        // 显示更新提示
        function showUpdateBadge() {
            const badge = document.getElementById('update-badge');
            badge.style.display = 'block';
            setTimeout(() => {
                badge.style.display = 'none';
            }, 2000);
        }

        // 选择串口
        function selectPort(port, event) {
            if (event) event.stopPropagation();
            
            // 移除之前的选择
            document.querySelectorAll('.device-card').forEach(card => {
                card.classList.remove('selected');
            });
            
            // 选中当前串口
            selectedPort = port;
            const card = document.getElementById(`device-card-${port}`);
            if (card) {
                card.classList.add('selected');
            }
            
            addLog(`已选择串口: ${port}`, 'update');
        }

        // 连接串口
        async function connectPort(port, event) {
            if (event) event.stopPropagation();
            
            try {
                addLog(`正在连接串口 ${port}...`, 'command');
                const response = await fetch(`/api/ports/${port}/connect`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ baudrate: 115200 })
                });
                
                const data = await response.json();
                if (data.success) {
                    addLog(`串口 ${port} 连接成功`, 'success');
                    selectPort(port);
                    // 实时更新设备状态
                    setTimeout(loadDevices, 500);
                } else {
                    addLog(`连接失败: ${data.error}`, 'error');
                }
            } catch (error) {
                addLog(`连接错误: ${error.message}`, 'error');
            }
        }

        // 断开串口
        async function disconnectPort(port, event) {
            if (event) event.stopPropagation();
            
            try {
                addLog(`正在断开串口 ${port}...`, 'command');
                const response = await fetch(`/api/ports/${port}/disconnect`, { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                
                const data = await response.json();
                if (data.success) {
                    addLog(`串口 ${port} 已断开`, 'success');
                    if (selectedPort === port) {
                        selectedPort = null;
                        document.querySelectorAll('.device-card').forEach(card => {
                            card.classList.remove('selected');
                        });
                    }
                    // 实时更新设备状态
                    setTimeout(loadDevices, 500);
                } else {
                    addLog(`断开失败: ${data.error}`, 'error');
                }
            } catch (error) {
                addLog(`断开错误: ${error.message}`, 'error');
            }
        }

        // 断开所有连接
        async function disconnectAll() {
            try {
                addLog('正在断开所有串口连接...', 'warning');
                const response = await fetch('/api/ports/disconnect_all', { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                
                const data = await response.json();
                if (data.success) {
                    addLog(`已断开所有串口连接 (${data.disconnected}个)`, 'success');
                    selectedPort = null;
                    document.querySelectorAll('.device-card').forEach(card => {
                        card.classList.remove('selected');
                    });
                    // 实时更新设备状态
                    setTimeout(loadDevices, 500);
                } else {
                    addLog(`断开失败: ${data.error}`, 'error');
                }
            } catch (error) {
                addLog(`断开错误: ${error.message}`, 'error');
            }
        }

        // 发送命令到指定串口
        async function sendToPort(port, event) {
            if (event) event.stopPropagation();
            
            selectPort(port);
            const cmd = prompt(`输入发送到 ${port} 的AT命令:`, 'GMR');
            if (cmd !== null) {
                await sendCommand(cmd);
            }
        }

        // 发送命令
        async function sendCommand(cmd) {
            if (!selectedPort) {
                addLog('请先选择一个串口', 'warning');
                return;
            }
            
            try {
                addLog(`发送命令到 ${selectedPort}: ${cmd || 'AT'}`, 'command');
                const response = await fetch(`/api/ports/${selectedPort}/send`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ 
                        command: cmd,
                        clear_buffer: true
                    })
                });
                
                const data = await response.json();
                if (data.success) {
                    if (data.response_lines && data.response_lines.length > 0) {
                        data.response_lines.forEach(line => {
                            if (line.includes('OK')) {
                                addLog(line, 'success');
                            } else if (line.includes('ERROR')) {
                                addLog(line, 'error');
                            } else {
                                addLog(line, 'response');
                            }
                        });
                    } else {
                        addLog('命令执行成功，但无响应内容', 'info');
                    }
                } else {
                    addLog(`命令失败: ${data.error || '无响应'}`, 'error');
                }
            } catch (error) {
                addLog(`发送错误: ${error.message}`, 'error');
            }
        }

        // 发送自定义命令
        function sendCustomCommand() {
            const cmd = document.getElementById('cmd-input').value.trim();
            if (cmd) {
                sendCommand(cmd);
            } else {
                addLog('请输入命令', 'warning');
            }
        }

        // 清除缓冲区
        async function clearBuffer() {
            if (!selectedPort) {
                addLog('请先选择一个串口', 'warning');
                return;
            }
            
            try {
                addLog(`清除串口 ${selectedPort} 缓冲区...`, 'command');
                const response = await fetch(`/api/ports/${selectedPort}/clear`, {
                    method: 'POST'
                });
                const data = await response.json();
                if (data.success) {
                    addLog(`缓冲区已清除`, 'success');
                } else {
                    addLog(`清除失败: ${data.error}`, 'error');
                }
            } catch (error) {
                addLog(`清除错误: ${error.message}`, 'error');
            }
        }

        // 测试选中的串口
        async function testSelectedPort() {
            if (!selectedPort) {
                addLog('请先选择一个串口', 'warning');
                return;
            }
            
            try {
                addLog(`测试 ${selectedPort} 连接...`, 'command');
                const response = await fetch(`/api/ports/${selectedPort}/test`);
                const data = await response.json();
                if (data.success) {
                    addLog(`连接测试成功`, 'success');
                    if (data.response) {
                        addLog(`响应: ${data.response}`, 'response');
                    }
                } else {
                    addLog(`连接测试失败: ${data.error}`, 'error');
                }
            } catch (error) {
                addLog(`测试错误: ${error.message}`, 'error');
            }
        }

        // 扫描串口
        async function scanPorts() {
            try {
                addLog('开始扫描串口...', 'command');
                const response = await fetch('/api/ports/scan', { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                const data = await response.json();
                if (data.success) {
                    addLog(`扫描完成，找到 ${data.count} 个串口`, 'success');
                    // 实时更新设备状态
                    setTimeout(loadDevices, 1000);
                } else {
                    addLog(`扫描失败: ${data.error}`, 'error');
                }
            } catch (error) {
                addLog(`扫描错误: ${error.message}`, 'error');
            }
        }

        // 刷新设备列表
        async function refreshDevices() {
            addLog('刷新设备状态...', 'update');
            await loadDevices();
        }

        // 切换自动刷新
        function toggleAutoRefresh() {
            autoRefreshEnabled = !autoRefreshEnabled;
            const toggle = document.getElementById('auto-refresh-toggle');
            const status = document.getElementById('auto-refresh-status');
            
            toggle.checked = autoRefreshEnabled;
            status.textContent = autoRefreshEnabled ? '开启' : '关闭';
            
            if (autoRefreshEnabled) {
                startAutoRefresh();
                addLog('自动刷新已开启', 'update');
            } else {
                stopAutoRefresh();
                addLog('自动刷新已关闭', 'update');
            }
        }

        // 启动自动刷新
        function startAutoRefresh() {
            stopAutoRefresh(); // 先停止现有的定时器
            if (autoRefreshEnabled) {
                refreshTimer = setInterval(() => {
                    refreshDevices();
                }, refreshInterval * 1000);
            }
        }

        // 停止自动刷新
        function stopAutoRefresh() {
            if (refreshTimer) {
                clearInterval(refreshTimer);
                refreshTimer = null;
            }
        }

        // 更改刷新间隔
        function changeInterval(delta) {
            refreshInterval = Math.max(1, refreshInterval + delta);
            document.getElementById('refresh-interval').textContent = refreshInterval;
            
            if (autoRefreshEnabled) {
                startAutoRefresh();
            }
            
            addLog(`自动刷新间隔已设置为 ${refreshInterval} 秒`, 'update');
        }

        // 页面加载完成后初始化
        document.addEventListener('DOMContentLoaded', initPage);
    </script>
</body>
</html>
"""

# SerialPort导入
try:
    from common.utils.SerialPort import SerialPort, get_list_ports, find_coms_in_desc
    HAS_SERIAL_PORT = True
    print("[OK] 成功导入SerialPort模块")
except ImportError as e:
    print(f"[WARNING] 无法导入SerialPort: {e}")
    HAS_SERIAL_PORT = False
    class SerialPort:
        def __init__(self, port=None, baudrate=115200, bytesize=8, parity='N', stopbits=1, timeout=1):
            self.port = port
            self.baudrate = baudrate
            self.bytesize = bytesize
            self.parity = parity
            self.stopbits = stopbits
            self.timeout = timeout
            self.ser = None

        def open(self):
            print(f"[SIM] 模拟打开串口 {self.port}")
            return True

        def close(self):
            print(f"[SIM] 模拟关闭串口 {self.port}")
            return True

        def write(self, data):
            print(f"[SIM] 发送数据: {repr(data)}")
            return True

        def read_all(self):
            return b"AT+GMR\r\nAT version:3.3.1.0-dev(...)\r\nOK\r\n"

# 全局变量
serial_ports = {}
connected_ports = {}
system_start_time = datetime.now()

def initialize_system():
    """初始化系统"""
    global serial_ports
    print("[INIT] 初始化串口检测系统...")
    scan_serial_ports()
    print(f"[OK] 串口检测完成，找到 {len(serial_ports)} 个串口")

def scan_serial_ports():
    """扫描串口设备"""
    global serial_ports
    serial_ports = {}

    try:
        # 使用find_coms_in_desc函数查找特定描述的设备
        ports = find_coms_in_desc(port_desc='Port 6')

        for port in ports:
            port_info = {
                "description": port.description,
                "device": port.device,
                "hwid": port.hwid,
                "vid": "未知",
                "pid": "未知",
                "status": "空闲"
            }

            # 提取VID/PID
            if hasattr(port, 'vid') and port.vid:
                port_info["vid"] = f"{port.vid:04X}"
            if hasattr(port, 'pid') and port.pid:
                port_info["pid"] = f"{port.pid:04X}"

            # 检查是否已连接
            if port.device in connected_ports:
                port_info["status"] = "已连接"

            serial_ports[port.device] = port_info
            print(f"[PORT] {port.device}: {port.description}")

    except Exception as e:
        print(f"[ERROR] 扫描串口失败: {e}")

def get_mode():
    return "真实串口模式" if HAS_SERIAL_PORT else "模拟模式"

def get_server_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

@app.route('/')
def index():
    """主页面"""
    info = {
        "mode": get_mode(),
        "port_count": len(serial_ports),
        "ports": serial_ports,
        "start_time": system_start_time.strftime("%Y-%m-%d %H:%M:%S"),
        "server_ip": get_server_ip(),
        "platform": f"{platform.system()} {platform.release()}"
    }
    return render_template_string(HTML_TEMPLATE, **info)

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        "status": "healthy",
        "mode": get_mode(),
        "serial_ports": len(serial_ports),
        "connected_ports": len(connected_ports),
        "server_ip": get_server_ip(),
        "timestamp": datetime.now().isoformat(),
        "uptime": str(datetime.now() - system_start_time)
    })

@app.route('/api/ports', methods=['GET'])
def get_ports():
    """获取串口列表"""
    # 每次请求都重新扫描状态
    scan_serial_ports()
    return jsonify({
        "success": True,
        "count": len(serial_ports),
        "ports": serial_ports,
        "connected": len(connected_ports),
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/ports/scan', methods=['POST'])
def scan_ports():
    """扫描串口"""
    scan_serial_ports()
    return jsonify({
        "success": True,
        "count": len(serial_ports),
        "connected": len(connected_ports),
        "message": f"找到 {len(serial_ports)} 个串口"
    })

@app.route('/api/ports/<port_name>/connect', methods=['POST'])
def connect_port(port_name):
    """连接串口"""
    try:
        data = request.get_json() or {}
        baudrate = data.get('baudrate', 115200)

        if port_name not in serial_ports:
            return jsonify({"success": False, "error": "串口不存在"}), 404

        if port_name in connected_ports:
            return jsonify({"success": False, "error": "串口已连接"}), 400

        serial_port = SerialPort(
            port=port_name,
            baudrate=baudrate,
            bytesize=8,
            parity='N',
            stopbits=1,
            timeout=2
        )

        if serial_port.open():
            connected_ports[port_name] = serial_port
            serial_ports[port_name]["status"] = "已连接"
            time.sleep(0.5)  # 等待串口稳定

            print(f"[CONNECT] 串口 {port_name} 连接成功")
            return jsonify({
                "success": True,
                "message": "串口连接成功",
                "port": port_name,
                "baudrate": baudrate,
                "connected_at": datetime.now().isoformat()
            })
        else:
            return jsonify({"success": False, "error": "打开串口失败"}), 500

    except Exception as e:
        print(f"[ERROR] 连接失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ports/<port_name>/disconnect', methods=['POST'])
def disconnect_port(port_name):
    """断开串口"""
    try:
        if port_name in connected_ports:
            serial_port = connected_ports[port_name]
            serial_port.close()
            del connected_ports[port_name]
            print(f"[DISCONNECT] 串口 {port_name} 已断开")

        if port_name in serial_ports:
            serial_ports[port_name]["status"] = "空闲"

        return jsonify({
            "success": True,
            "message": "串口已断开",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ports/disconnect_all', methods=['POST'])
def disconnect_all():
    """断开所有串口"""
    try:
        disconnected = 0
        for port_name in list(connected_ports.keys()):
            try:
                serial_port = connected_ports[port_name]
                serial_port.close()
                del connected_ports[port_name]
                if port_name in serial_ports:
                    serial_ports[port_name]["status"] = "空闲"
                disconnected += 1
                print(f"[DISCONNECT] 串口 {port_name} 已断开")
            except Exception as e:
                print(f"[ERROR] 断开 {port_name} 失败: {e}")

        return jsonify({
            "success": True,
            "message": f"已断开所有串口连接",
            "disconnected": disconnected,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ports/<port_name>/clear', methods=['POST'])
def clear_buffer(port_name):
    """清除串口缓冲区"""
    try:
        if port_name not in connected_ports:
            return jsonify({"success": False, "error": "串口未连接"}), 400

        serial_port = connected_ports[port_name]

        # 尝试清除缓冲区
        if hasattr(serial_port, 'ser') and hasattr(serial_port.ser, 'reset_input_buffer'):
            serial_port.ser.reset_input_buffer()
            serial_port.ser.reset_output_buffer()
            print(f"[CLEAR] 已清除 {port_name} 缓冲区")

        return jsonify({
            "success": True,
            "message": "缓冲区已清除",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ports/<port_name>/send', methods=['POST'])
def send_command(port_name):
    """发送AT命令"""
    try:
        data = request.get_json() or {}
        command = data.get('command', '').strip()
        clear_buffer_flag = data.get('clear_buffer', False)

        if port_name not in serial_ports:
            return jsonify({"success": False, "error": "串口不存在"}), 404

        if port_name not in connected_ports:
            return jsonify({"success": False, "error": "串口未连接"}), 400

        serial_port = connected_ports[port_name]

        # 构建AT命令
        if command.upper() == 'AT' or command == '':
            at_command = 'AT'
        elif command.startswith('AT'):
            at_command = command
        else:
            at_command = 'AT+' + command

        # 添加行结束符 \r\n
        at_command += '\r\n'

        print(f"[SEND] 发送到 {port_name}: {repr(at_command)}")

        # 如果要求清除缓冲区，先清除
        if clear_buffer_flag:
            time.sleep(0.1)
            if hasattr(serial_port, 'ser') and hasattr(serial_port.ser, 'reset_input_buffer'):
                serial_port.ser.reset_input_buffer()

        # 发送命令
        success = serial_port.write(at_command.encode('utf-8'))
        if not success:
            return jsonify({"success": False, "error": "发送失败"}), 500

        # 等待响应
        time.sleep(0.5)

        # 读取响应
        response_lines = []
        start_time = time.time()
        timeout = 5.0

        while time.time() - start_time < timeout:
            data = serial_port.read_all()
            if data:
                text = data.decode('utf-8', errors='ignore')
                if text:
                    lines = text.splitlines()
                    for line in lines:
                        line = line.strip()
                        if line:
                            response_lines.append(line)

                    # 检查是否收到OK或ERROR
                    if any('OK' in line for line in response_lines) or any('ERROR' in line for line in response_lines):
                        break
            time.sleep(0.1)

        # 额外读取确保所有数据都被读取
        time.sleep(0.2)
        final_data = serial_port.read_all()
        if final_data:
            final_text = final_data.decode('utf-8', errors='ignore')
            if final_text:
                lines = final_text.splitlines()
                for line in lines:
                    line = line.strip()
                    if line:
                        response_lines.append(line)

        response_text = '\n'.join(response_lines)
        has_ok = any('OK' in line for line in response_lines)
        has_error = any('ERROR' in line for line in response_lines)

        success_result = has_ok and not has_error

        return jsonify({
            "success": success_result,
            "command": command,
            "command_sent": repr(at_command),
            "response": response_text,
            "response_lines": response_lines,
            "has_ok": has_ok,
            "has_error": has_error,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        print(f"[ERROR] 发送命令失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ports/<port_name>/test', methods=['GET'])
def test_port(port_name):
    """测试串口连接"""
    try:
        if port_name not in connected_ports:
            return jsonify({"success": False, "error": "串口未连接"}), 400

        # 发送测试命令
        test_data = {"command": "", "clear_buffer": True}

        # 模拟发送请求
        import json
        with app.test_client() as client:
            response = client.post(f'/api/ports/{port_name}/send',
                                 data=json.dumps(test_data),
                                 content_type='application/json')
            data = json.loads(response.data)

        return jsonify({
            "success": data.get("success", False),
            "message": "连接测试完成",
            "response": data.get("response", ""),
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

def start_monitor():
    """启动监控线程"""
    def monitor():
        while True:
            try:
                current_time = datetime.now().strftime('%H:%M:%S')
                print(f"[HEARTBEAT] {current_time} - 串口数: {len(serial_ports)}, 已连接: {len(connected_ports)}")
                time.sleep(30)
            except:
                time.sleep(30)

    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()

# 初始化系统
initialize_system()
start_monitor()

if __name__ == '__main__':
    print("=" * 70)
    print("🚀 串口设备网关服务器 - 实时状态更新版")
    print("=" * 70)

    print(f"\n📊 系统信息:")
    print(f"  运行模式: {get_mode()}")
    print(f"  检测到串口: {len(serial_ports)} 个")
    print(f"  服务器IP: {get_server_ip()}")

    if serial_ports:
        print(f"  📍 串口列表:")
        for port, info in serial_ports.items():
            status = info.get('status', '未知')
            desc = info.get('description', '无描述')
            print(f"    {port}: {desc} [{status}]")

    print(f"\n🌐 访问地址:")
    print(f"  主控制台: http://127.0.0.1:5000")
    print(f"  局域网:   http://{get_server_ip()}:5000")

    print(f"\n✨ 新功能:")
    print(f"  ✅ 实时状态更新 (无需刷新页面)")
    print(f"  ✅ 自动刷新功能 (可配置间隔)")
    print(f"  ✅ 断开所有连接功能")
    print(f"  ✅ 美观的现代化UI")
    print(f"  ✅ 键盘快捷键支持")

    print(f"\n🎯 使用提示:")
    print(f"  1. 页面会自动刷新设备状态")
    print(f"  2. 连接/断开设备后状态实时更新")
    print(f"  3. 使用Ctrl+Enter快速发送命令")
    print(f"  4. 点击设备卡片直接选择")

    print("=" * 70)

    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)