import serial
import time


def test_at_gmr():
    try:
        # 连接串口
        ser = serial.Serial(
            port='COM74',
            baudrate=115200,
            timeout=2.0
        )
        print(f"连接到 {ser.port}")

        # 清除缓冲区
        ser.reset_input_buffer()
        time.sleep(0.5)

        # 发送AT命令（先测试AT）
        #print("发送: AT\\n")
        #ser.write(b'AT\n')
        #ser.flush()

        # 读取响应
        time.sleep(0.5)
        while ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if line:
                print(f"收到: {line}")

        print("\n发送: AT+GMR\r\n")
        test_at_gmr = "AT+GMR\r\n"
        ser.write(test_at_gmr.encode('utf-8'))
        ser.flush()

        # 读取响应
        response = []
        start = time.time()
        while time.time() - start < 3.0:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    response.append(line)
                    print(f"收到: {line}")
                    if 'OK' in line:
                        break
            else:
                time.sleep(0.01)

        print(f"\n响应行数: {len(response)}")
        for i, line in enumerate(response, 1):
            print(f"{i:2d}. {line}")

        ser.close()

    except Exception as e:
        print(f"错误: {e}")


if __name__ == '__main__':
    test_at_gmr()