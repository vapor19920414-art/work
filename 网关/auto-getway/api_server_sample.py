"""
串口设备网关服务器 - JavaScript修复版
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

# HTML模板 - 修复JavaScript
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>串口设备网关</title>
    <style>
        body { font-family: Arial; margin: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h1 { color: #333; border-bottom: 2px solid #4CAF50; padding-bottom: 10px; }
        .status-bar { background: #f0f8ff; padding: 10px; border-radius: 5px; margin: 10px 0; }
        .btn { padding: 8px 15px; border: none; border-radius: 4px; cursor: pointer; margin: 5px; }
        .btn-primary { background: #4CAF50; color: white; }
        .btn-success { background: #2196F3; color: white; }
        .btn-warning { background: #ff9800; color: white; }
        .btn-danger { background: #f44336; color: white; }
        .device-list { margin: 15px 0; }
        .device-item { padding: 10px; border: 1px solid #ddd; border-radius: 4px; margin: 5px 0; display: flex; justify-content: space-between; align-items: center; }
        .device-item.connected { background: #e8f5e9; border-color: #4CAF50; }
        .log { background: #1a1a1a; color: #fff; padding: 10px; border-radius: 4px; height: 300px; overflow-y: auto; font-family: monospace; font-size: 12px; }
        .log-entry { padding: 3px 0; border-bottom: 1px solid #333; }
        .time-display { font-family: monospace; font-size: 14px; color: #333; background: #f5f5f5; padding: 5px 10px; border-radius: 3px; border: 1px solid #ddd; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔌 串口设备网关</h1>

        <div class="status-bar">
            <strong>模式:</strong> {{ mode }} | 
            <strong>串口:</strong> <span id="port-count">{{ port_count }}</span> | 
            <strong>已连接:</strong> <span id="connected-count">0</span> | 
            <strong>时间:</strong> <span id="current-time" class="time-display">--:--:--</span>
        </div>

        <div>
            <button class="btn btn-primary" onclick="scanPorts()">扫描串口</button>
            <button class="btn" onclick="refreshDevices()">刷新</button>
            <button class="btn" onclick="testAT()">发送AT</button>
            <button class="btn" onclick="testGMR()">发送GMR</button>
        </div>

        <h3>串口列表</h3>
        <div class="device-list" id="device-list">
            {% for port, info in ports.items() %}
            <div class="device-item {% if info.status == '已连接' %}connected{% endif %}" id="device-{{ port }}">
                <div>
                    <strong>{{ port }}</strong>: {{ info.description }}
                    <div style="font-size: 12px; color: #666;">VID: {{ info.vid }}, PID: {{ info.pid }}</div>
                </div>
                <div>
                    {% if info.status != '已连接' %}
                    <button class="btn btn-success" onclick="connectPort('{{ port }}')">连接</button>
                    {% else %}
                    <button class="btn btn-danger" onclick="disconnectPort('{{ port }}')">断开</button>
                    <button class="btn btn-warning" onclick="sendToPort('{{ port }}')">发送</button>
                    {% endif %}
                </div>
            </div>
            {% endfor %}
        </div>

        <h3>日志</h3>
        <div class="log" id="log">
            <div class="log-entry">[系统] 启动完成</div>
        </div>
    </div>

    <script>
        // 全局变量
        let selectedPort = null;

        // 更新时间
        function updateTime() {
            const now = new Date();
            const timeStr = now.toLocaleTimeString('zh-CN', { hour12: false });
            document.getElementById('current-time').textContent = timeStr;
        }

        // 添加日志
        function addLog(msg, type = 'info') {
            const now = new Date();
            const timeStr = now.toLocaleTimeString('zh-CN', { hour12: false });
            const log = document.getElementById('log');
            const entry = document.createElement('div');
            entry.className = 'log-entry';

            let color = '#ffffff';
            if (type === 'error') color = '#ff6666';
            if (type === 'command') color = '#66ff66';
            if (type === 'response') color = '#6666ff';

            entry.innerHTML = `<span style="color: ${color}">[${timeStr}] ${msg}</span>`;
            log.appendChild(entry);
            log.scrollTop = log.scrollHeight;
        }

        // 刷新设备列表
        async function refreshDevices() {
            try {
                const res = await fetch('/api/ports');
                const data = await res.json();
                if (data.success) {
                    document.getElementById('port-count').textContent = data.count;
                    document.getElementById('connected-count').textContent = data.connected;
                }
            } catch (e) {
                console.error(e);
            }
        }

        // 扫描串口
        async function scanPorts() {
            try {
                addLog('扫描串口...');
                const res = await fetch('/api/ports/scan', { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                const data = await res.json();
                if (data.success) {
                    addLog(`找到 ${data.count} 个串口`);
                    location.reload();
                } else {
                    addLog(`扫描失败: ${data.error}`, 'error');
                }
            } catch (e) {
                addLog(`扫描错误: ${e.message}`, 'error');
            }
        }

        // 连接串口
        async function connectPort(port) {
            try {
                addLog(`连接 ${port}...`, 'command');
                const res = await fetch(`/api/ports/${port}/connect`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ baudrate: 115200 })
                });
                const data = await res.json();
                if (data.success) {
                    addLog(`连接成功`, 'response');
                    selectedPort = port;
                    location.reload();
                } else {
                    addLog(`连接失败: ${data.error}`, 'error');
                }
            } catch (e) {
                addLog(`连接错误: ${e.message}`, 'error');
            }
        }

        // 断开串口
        async function disconnectPort(port) {
            try {
                addLog(`断开 ${port}...`, 'command');
                const res = await fetch(`/api/ports/${port}/disconnect`, { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                const data = await res.json();
                if (data.success) {
                    addLog(`已断开`, 'response');
                    if (selectedPort === port) selectedPort = null;
                    location.reload();
                } else {
                    addLog(`断开失败: ${data.error}`, 'error');
                }
            } catch (e) {
                addLog(`断开错误: ${e.message}`, 'error');
            }
        }

        // 发送命令到串口
        async function sendToPort(port) {
            const cmd = prompt('输入AT命令:', 'GMR');
            if (cmd) {
                await sendCommand(port, cmd);
            }
        }

        // 发送AT命令
        async function testAT() {
            if (!selectedPort) {
                const ports = document.querySelectorAll('.device-item.connected');
                if (ports.length > 0) {
                    const portId = ports[0].id.replace('device-', '');
                    selectedPort = portId;
                } else {
                    addLog('请先连接一个串口', 'error');
                    return;
                }
            }
            await sendCommand(selectedPort, '');
        }

        // 发送GMR命令
        async function testGMR() {
            if (!selectedPort) {
                const ports = document.querySelectorAll('.device-item.connected');
                if (ports.length > 0) {
                    const portId = ports[0].id.replace('device-', '');
                    selectedPort = portId;
                } else {
                    addLog('请先连接一个串口', 'error');
                    return;
                }
            }
            await sendCommand(selectedPort, 'GMR');
        }

        // 发送命令
        async function sendCommand(port, cmd) {
            try {
                addLog(`发送到 ${port}: ${cmd || 'AT'}`, 'command');
                const res = await fetch(`/api/ports/${port}/send`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ command: cmd })
                });
                const data = await res.json();
                if (data.success) {
                    if (data.response_lines && data.response_lines.length > 0) {
                        data.response_lines.forEach(line => {
                            addLog(line, 'response');
                        });
                    } else {
                        addLog('无响应', 'info');
                    }
                } else {
                    addLog(`失败: ${data.error || '无响应'}`, 'error');
                }
            } catch (e) {
                addLog(`发送错误: ${e.message}`, 'error');
            }
        }

        // 初始化
        function initPage() {
            console.log('页面初始化');
            updateTime();
            setInterval(updateTime, 1000);
            refreshDevices();
        }

        // 页面加载完成后初始化
        document.addEventListener('DOMContentLoaded', initPage);
    </script>
</body>
</html>
"""

# 以下保持之前的Python代码不变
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
            return b"OK\n"

# 全局变量
serial_ports = {}
connected_ports = {}
initialized = False
system_start_time = datetime.now()


def initialize_system():
    global serial_ports, initialized
    print("[INIT] 初始化串口检测系统...")

    if HAS_SERIAL_PORT:
        scan_serial_ports()
        print(f"[OK] 串口检测完成，找到 {len(serial_ports)} 个串口")
    else:
        print("[WARNING] 无SerialPort模块，运行在模拟模式")
        serial_ports = {
            "COM74": {"description": "ESP32 AT设备", "vid": "1A86", "pid": "7523", "status": "空闲"}
        }

    initialized = True


def scan_serial_ports():
    global serial_ports
    serial_ports = {}

    try:
        #ports = get_list_ports()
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

            if hasattr(port, 'vid') and port.vid:
                port_info["vid"] = f"{port.vid:04X}"
            if hasattr(port, 'pid') and port.pid:
                port_info["pid"] = f"{port.pid:04X}"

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
    info = {
        "mode": get_mode(),
        "port_count": len(serial_ports),
        "ports": serial_ports,
        "start_time": system_start_time.strftime("%Y-%m-%d %H:%M:%S"),
        "platform": f"{platform.system()} {platform.release()}"
    }
    return render_template_string(HTML_TEMPLATE, **info)


@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "healthy",
        "mode": get_mode(),
        "serial_ports": len(serial_ports),
        "connected_ports": len(connected_ports),
        "server_ip": get_server_ip(),
        "timestamp": datetime.now().isoformat()
    })


@app.route('/api/ports', methods=['GET'])
def get_ports():
    return jsonify({
        "success": True,
        "count": len(serial_ports),
        "ports": serial_ports,
        "connected": len(connected_ports),
        "timestamp": datetime.now().isoformat()
    })


@app.route('/api/ports/scan', methods=['POST'])
def scan_ports():
    scan_serial_ports()
    return jsonify({
        "success": True,
        "count": len(serial_ports),
        "connected": len(connected_ports)
    })


@app.route('/api/ports/<port_name>/connect', methods=['POST'])
def connect_port(port_name):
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
            time.sleep(0.5)

            print(f"[CONNECT] 串口 {port_name} 连接成功")

            return jsonify({
                "success": True,
                "message": "串口连接成功",
                "port": port_name,
                "baudrate": baudrate
            })
        else:
            return jsonify({"success": False, "error": "打开串口失败"}), 500

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/ports/<port_name>/disconnect', methods=['POST'])
def disconnect_port(port_name):
    try:
        if port_name in connected_ports:
            serial_port = connected_ports[port_name]
            serial_port.close()
            del connected_ports[port_name]
            print(f"[DISCONNECT] 串口 {port_name} 已断开")

        if port_name in serial_ports:
            serial_ports[port_name]["status"] = "空闲"

        return jsonify({"success": True, "message": "已断开"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/ports/<port_name>/send', methods=['POST'])
def send_command(port_name):
    try:
        data = request.get_json() or {}
        command = data.get('command', '').strip()
        line_ending = data.get('line_ending', 'crlf')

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

        # 添加行结束符
        ending_map = {'crlf': '\r\n', 'lf': '\n', 'cr': '\r'}
        line_ending_char = ending_map.get(line_ending, '\r\n')
        at_command += line_ending_char

        print(f"[AT] 发送到 {port_name}: {repr(at_command)}")

        # 发送命令
        success = serial_port.write(at_command.encode('utf-8'))
        if not success:
            return jsonify({"success": False, "error": "发送失败"}), 500

        # 等待响应
        time.sleep(0.5)

        # 读取响应
        response_lines = []
        start_time = time.time()
        timeout = 3.0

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
                    if any('OK' in line for line in response_lines) or any('ERROR' in line for line in response_lines):
                        break
            time.sleep(0.1)

        # 额外读取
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
            "response": response_text,
            "response_lines": response_lines,
            "has_ok": has_ok,
            "has_error": has_error
        })

    except Exception as e:
        print(f"[AT] 异常: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


def start_monitor():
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
    print("=" * 60)
    print("串口设备网关服务器 - JavaScript修复版")
    print("=" * 60)
    print(f"\n运行模式: {get_mode()}")
    print(f"检测到串口: {len(serial_ports)} 个")

    if serial_ports:
        print("串口列表:")
        for port, info in serial_ports.items():
            print(f"  {port}: {info['description']}")

    print(f"\n访问: http://127.0.0.1:5000")
    print("=" * 60)

    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)