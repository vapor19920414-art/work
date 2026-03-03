"""
AT+GMR验证服务器 - 修正版
使用正确的命令格式: AT+GMR\r\n
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
import serial
import time
from datetime import datetime

app = Flask(__name__)
CORS(app)

# 全局变量
serial_port = None

def init_serial():
    """初始化串口连接"""
    global serial_port

    try:
        if serial_port is not None:
            try:
                serial_port.close()
            except:
                pass

        print(f"[串口] 连接 COM74, 115200bps")
        serial_port = serial.Serial(
            port='COM74',
            baudrate=115200,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=2.0,
            write_timeout=2.0
        )

        time.sleep(0.5)
        serial_port.reset_input_buffer()
        serial_port.reset_output_buffer()

        print(f"[串口] 连接成功")
        return True

    except Exception as e:
        print(f"[串口] 连接失败: {e}")
        return False

def send_at_command(command, line_ending='\r\n'):
    """发送AT命令"""
    global serial_port

    if serial_port is None or not serial_port.is_open:
        return {"error": "串口未连接"}

    try:
        # 构建命令
        if command.upper() == 'AT' or command == '':
            at_command = 'AT'
        elif command.startswith('AT'):
            at_command = command
        else:
            at_command = 'AT+' + command

        # 添加行结束符
        at_command += line_ending
        command_bytes = at_command.encode('utf-8')

        print(f"[发送] 命令: {repr(at_command)}")
        print(f"[发送] 十六进制: {command_bytes.hex()}")

        # 清除缓冲区
        serial_port.reset_input_buffer()
        time.sleep(0.1)

        # 发送命令
        serial_port.write(command_bytes)
        serial_port.flush()

        # 读取响应
        response_lines = []
        start_time = time.time()
        timeout = 3.0

        while time.time() - start_time < timeout:
            if serial_port.in_waiting > 0:
                line_bytes = serial_port.readline()
                if line_bytes:
                    try:
                        line = line_bytes.decode('utf-8', errors='ignore').strip()
                        if line:
                            response_lines.append(line)
                            print(f"[接收] 行: {repr(line)}")

                            if 'OK' in line or 'ERROR' in line:
                                break
                    except:
                        continue
            else:
                time.sleep(0.01)

        # 额外读取
        time.sleep(0.1)
        while serial_port.in_waiting > 0:
            line_bytes = serial_port.readline()
            if line_bytes:
                line = line_bytes.decode('utf-8', errors='ignore').strip()
                if line:
                    response_lines.append(line)
                    print(f"[接收-额外] 行: {repr(line)}")

        response_text = '\n'.join(response_lines)
        has_ok = any('OK' in line for line in response_lines)

        return {
            "success": has_ok,
            "command": command,
            "command_sent": repr(at_command),
            "command_hex": command_bytes.hex(),
            "response": response_text,
            "response_lines": response_lines,
            "has_ok": has_ok
        }

    except Exception as e:
        print(f"[错误] {e}")
        return {"error": str(e)}

@app.route('/')
def index():
    return """
    <html>
    <head>
        <title>AT+GMR验证服务器</title>
        <style>
            body { font-family: Arial; margin: 30px; }
            .btn { padding: 10px 15px; margin: 5px; border: none; border-radius: 4px; cursor: pointer; }
            .btn-success { background: #4CAF50; color: white; }
            .btn-primary { background: #2196F3; color: white; }
            .log { background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 15px 0; font-family: monospace; }
        </style>
    </head>
    <body>
        <h1>✅ AT+GMR验证服务器</h1>
        <p>已确认命令格式: <code>AT+GMR\\r\\n</code></p>
        
        <div>
            <button class="btn btn-success" onclick="sendCommand('AT')">发送 AT</button>
            <button class="btn btn-success" onclick="sendCommand('GMR')">发送 AT+GMR</button>
            <button class="btn btn-primary" onclick="sendCommand('RST')">发送 AT+RST</button>
            <button class="btn" onclick="sendCommand('CWMODE?')">发送 AT+CWMODE?</button>
        </div>
        
        <div>
            <input type="text" id="cmd-input" placeholder="输入AT命令" value="GMR" style="padding: 8px; width: 200px;">
            <button class="btn btn-primary" onclick="sendCustom()">发送</button>
        </div>
        
        <div class="log" id="log">
            等待命令...
        </div>
        
        <script>
            async function sendCommand(cmd) {
                const log = document.getElementById('log');
                log.innerHTML += `<div>🚀 发送: ${cmd}</div>`;
                
                try {
                    const res = await fetch('/api/send', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({command: cmd})
                    });
                    
                    const data = await res.json();
                    
                    if (data.success) {
                        log.innerHTML += `<div style="color:green">✅ 成功</div>`;
                        if (data.response_lines) {
                            data.response_lines.forEach(line => {
                                log.innerHTML += `<div style="color:blue">   ${line}</div>`;
                            });
                        }
                    } else {
                        log.innerHTML += `<div style="color:red">❌ 失败: ${data.error || '未知错误'}</div>`;
                    }
                } catch(e) {
                    log.innerHTML += `<div style="color:red">❌ 请求失败: ${e.message}</div>`;
                }
                
                log.scrollTop = log.scrollHeight;
            }
            
            function sendCustom() {
                const cmd = document.getElementById('cmd-input').value.trim();
                if (cmd) {
                    sendCommand(cmd);
                }
            }
        </script>
    </body>
    </html>
    """

@app.route('/api/connect', methods=['GET', 'POST'])
def api_connect():
    """连接串口"""
    success = init_serial()

    return jsonify({
        "success": success,
        "message": "串口连接成功" if success else "串口连接失败",
        "port": "COM74",
        "baudrate": 115200,
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/send', methods=['POST'])
def api_send():
    """发送AT命令"""
    data = request.get_json() or {}
    command = data.get('command', '').strip()
    line_ending = data.get('line_ending', 'crlf')  # crlf, lf, cr

    # 映射行结束符
    ending_map = {
        'crlf': '\r\n',
        'lf': '\n',
        'cr': '\r'
    }

    line_ending_char = ending_map.get(line_ending, '\r\n')

    result = send_at_command(command, line_ending_char)
    result["timestamp"] = datetime.now().isoformat()

    return jsonify(result)

@app.route('/api/test', methods=['GET'])
def api_test():
    """测试连接和AT+GMR"""
    results = []

    # 连接串口
    if not init_serial():
        return jsonify({
            "success": False,
            "error": "串口连接失败",
            "timestamp": datetime.now().isoformat()
        })

    # 发送AT命令
    time.sleep(0.5)
    at_result = send_at_command('')
    results.append({
        "step": "AT",
        "success": at_result.get("success", False),
        "response": at_result.get("response", "")
    })

    # 发送AT+GMR命令
    if at_result.get("success", False):
        time.sleep(0.5)
        gmr_result = send_at_command('GMR')
        results.append({
            "step": "AT+GMR",
            "success": gmr_result.get("success", False),
            "response": gmr_result.get("response", "")
        })

    overall_success = all(r.get("success", False) for r in results)

    return jsonify({
        "success": overall_success,
        "steps": results,
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/raw', methods=['POST'])
def api_raw():
    """发送原始数据"""
    data = request.get_json() or {}
    raw_data = data.get('data', '')

    if not raw_data:
        return jsonify({"error": "需要提供data参数"}), 400

    global serial_port
    if serial_port is None or not serial_port.is_open:
        return jsonify({"error": "串口未连接"}), 400

    try:
        # 处理转义字符
        processed_data = raw_data
        processed_data = processed_data.replace('\\r', '\r')
        processed_data = processed_data.replace('\\n', '\n')
        processed_data = processed_data.replace('\\t', '\t')

        command_bytes = processed_data.encode('utf-8')

        print(f"[原始] 发送: {repr(processed_data)}")
        print(f"[原始] 十六进制: {command_bytes.hex()}")

        # 清除缓冲区
        serial_port.reset_input_buffer()
        time.sleep(0.1)

        # 发送命令
        serial_port.write(command_bytes)
        serial_port.flush()

        # 读取响应
        response_lines = []
        start_time = time.time()

        while time.time() - start_time < 3.0:
            if serial_port.in_waiting > 0:
                line_bytes = serial_port.readline()
                if line_bytes:
                    line = line_bytes.decode('utf-8', errors='ignore').strip()
                    if line:
                        response_lines.append(line)
            else:
                time.sleep(0.01)

        response_text = '\n'.join(response_lines)

        return jsonify({
            "success": True,
            "sent": repr(processed_data),
            "sent_hex": command_bytes.hex(),
            "response": response_text,
            "response_lines": response_lines,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/status', methods=['GET'])
def api_status():
    """获取状态"""
    return jsonify({
        "server": "running",
        "serial_connected": serial_port is not None and serial_port.is_open,
        "port": "COM74",
        "baudrate": 115200,
        "timestamp": datetime.now().isoformat(),
        "server_time": datetime.now().strftime("%H:%M:%S")
    })

if __name__ == '__main__':
    print("=" * 60)
    print("AT+GMR验证服务器 - 修正版")
    print("=" * 60)
    print("\n关键发现:")
    print("  ✅ 命令格式: AT+GMR\\r\\n (不是 AT+GMR\\n)")
    print("  ✅ 波特率: 115200")
    print("  ✅ 端口: COM74")
    print("\nAPI端点:")
    print("  POST /api/send - 发送AT命令")
    print("  GET  /api/test - 测试AT+GMR")
    print("  POST /api/raw  - 发送原始数据")
    print("\n访问: http://127.0.0.1:5000")
    print("=" * 60)

    # 自动连接
    init_serial()

    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)