# test_esp32_allure.py
"""
修复的pytest测试文件 - 添加Allure装饰器（中文）
"""
import sys

import pytest
import requests
import json
import time
import allure


@pytest.fixture(scope="session")
@allure.title("串口连接设置")
def serial_connection():
    """
    串口连接fixture
    1. 测试前连接串口
    2. 测试后断开串口
    """
    base_url = "http://192.168.2.145:5000"
    port = "COM74"

    with allure.step("1. 连接串口"):
        allure.attach(f"服务器地址: {base_url}", "连接信息", allure.attachment_type.TEXT)
        allure.attach(f"串口端口: {port}", "连接信息", allure.attachment_type.TEXT)

        print("🔗 正在连接串口...")

        response = requests.post(
            f"{base_url}/api/ports/{port}/connect",
            json={"baudrate": 115200},
            timeout=10
        )

        assert response.status_code == 200, f"连接失败: {response.status_code}"
        result = response.json()

        allure.attach(
            json.dumps(result, indent=2, ensure_ascii=False),
            "串口连接响应",
            allure.attachment_type.JSON
        )

        assert result.get("success") is True, f"连接失败: {result.get('error')}"
        print("✅ 串口连接成功")

    with allure.step("2. 等待ESP32模块初始化"):
        print("⏳ 等待ESP32模块初始化...")
        allure.attach("等待3秒让模块稳定", "初始化信息", allure.attachment_type.TEXT)
        time.sleep(3)

    # 返回连接信息给测试用例使用
    connection_info = {"base_url": base_url, "port": port}
    allure.attach(
        json.dumps(connection_info, indent=2, ensure_ascii=False),
        "连接信息",
        allure.attachment_type.JSON
    )

    yield connection_info

    with allure.step("3. 断开串口连接"):
        print("🔌 正在断开串口连接...")

        try:
            disconnect_response = requests.post(
                f"{base_url}/api/ports/{port}/disconnect",
                timeout=5
            )

            if disconnect_response.status_code == 200:
                disconnect_result = disconnect_response.json()
                allure.attach(
                    json.dumps(disconnect_result, indent=2, ensure_ascii=False),
                    "断开连接响应",
                    allure.attachment_type.JSON
                )

                if disconnect_result.get("success"):
                    print("✅ 串口已断开")
                else:
                    print(f"⚠️  断开失败: {disconnect_result.get('error')}")
            else:
                allure.attach(
                    f"断开失败，状态码: {disconnect_response.status_code}",
                    "断开错误",
                    allure.attachment_type.TEXT
                )
                print(f"⚠️  断开失败: {disconnect_response.status_code}")

        except Exception as e:
            allure.attach(f"断开异常: {str(e)}", "异常信息", allure.attachment_type.TEXT)
            print(f"⚠️  断开串口时发生异常: {e}")


class TestESP32:
    """ESP32-C3模块测试套件"""

    @allure.epic("串口网关API测试")
    @allure.feature("ESP32-C3模块功能测试")
    @allure.story("基础AT命令测试")
    @allure.title("测试AT+GMR版本信息命令")
    @allure.severity(allure.severity_level.BLOCKER)  # 阻塞级重要程度
    @allure.description("""
    测试ESP32-C3模块的AT+GMR命令
    验证模块是否能正确返回版本信息
    """)
    def test_at_gmr(self, serial_connection):
        """测试AT+GMR命令 - 获取模块版本信息"""
        base_url = serial_connection["base_url"]
        port = serial_connection["port"]

        with allure.step("1. 发送AT+GMR命令"):
            allure.attach(f"目标串口: {port}", "命令信息", allure.attachment_type.TEXT)
            allure.attach("命令内容: AT+GMR", "命令信息", allure.attachment_type.TEXT)

            print("📤 发送AT+GMR命令...")

            response = requests.post(
                f"{base_url}/api/ports/{port}/send",
                json={"command": "AT+GMR", "clear_buffer": True},
                timeout=10
            )

            allure.attach(
                f"HTTP状态码: {response.status_code}",
                "响应状态",
                allure.attachment_type.TEXT
            )

        with allure.step("2. 验证响应"):
            assert response.status_code == 200, f"HTTP错误: {response.status_code}"

            result = response.json()
            allure.attach(
                json.dumps(result, indent=2, ensure_ascii=False),
                "完整响应数据",
                allure.attachment_type.JSON
            )

            print(f"\nAT+GMR响应: {json.dumps(result, indent=2, ensure_ascii=False)}")

            # 断言验证
            assert result.get("success") is True, "AT+GMR命令失败"
            assert result.get("has_ok") is True, "响应中没有OK标志"

            response_text = result.get("response", "")
            allure.attach(response_text, "响应文本", allure.attachment_type.TEXT)

            assert "ESP32C3" in response_text, "不是ESP32-C3模块"

        with allure.step("3. 分析模块信息"):
            print("📊 模块信息分析:")

            lines = response_text.strip().split('\n')
            module_info = {}

            for line in lines:
                if "AT version" in line:
                    module_info["AT版本"] = line.split(":", 1)[1].strip()
                elif "SDK version" in line:
                    module_info["SDK版本"] = line.split(":", 1)[1].strip()
                elif "Bin version" in line:
                    module_info["固件版本"] = line.split(":", 1)[1].strip()
                elif "compile time" in line:
                    module_info["编译时间"] = line.split(":", 1)[1].strip()

            # 将模块信息附加到Allure报告
            allure.attach(
                json.dumps(module_info, indent=2, ensure_ascii=False),
                "提取的模块信息",
                allure.attachment_type.JSON
            )

            # 打印模块信息
            for key, value in module_info.items():
                print(f"   {key}: {value}")
                allure.attach(f"{key}: {value}", "模块详情", allure.attachment_type.TEXT)

            print("✅ AT+GMR测试通过")

        allure.dynamic.description(f"""
        测试结果:
        - 模块型号: ESP32-C3
        - AT版本: {module_info.get('AT版本', '未知')}
        - SDK版本: {module_info.get('SDK版本', '未知')}
        - 固件版本: {module_info.get('固件版本', '未知')}
        """)

    @allure.epic("串口网关API测试")
    @allure.feature("ESP32-C3模块功能测试")
    @allure.story("基础AT命令测试")
    @allure.title("测试带回车换行的AT命令")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_at_cmd(self, serial_connection):
        """测试不同的AT命令格式"""
        base_url = serial_connection["base_url"]
        port = serial_connection["port"]

        # 测试不同的命令格式
        test_cases = [
            ("AT\r\n", "AT带回车换行"),
            ("AT", "纯AT"),
        ]

        results = []

        for command, description in test_cases:
            with allure.step(f"测试命令格式: {description}"):
                allure.attach(f"命令内容: {repr(command)}", "测试命令", allure.attachment_type.TEXT)

                print(f"\n🔧 测试: {repr(command)} ({description})")

                response = requests.post(
                    f"{base_url}/api/ports/{port}/send",
                    json={"command": command, "clear_buffer": True},
                    timeout=6
                )

                if response.status_code == 200:
                    result = response.json()
                    response_text = result.get("response", "")

                    allure.attach(
                        json.dumps(result, indent=2, ensure_ascii=False),
                        f"{description}响应",
                        allure.attachment_type.JSON
                    )

                    test_result = {
                        "命令": command,
                        "描述": description,
                        "成功": result.get("success"),
                        "有OK": result.get("has_ok"),
                        "响应": response_text
                    }
                    results.append(test_result)

                    if response_text and "OK" in response_text.upper():
                        allure.attach("✅ 有OK响应", "结果", allure.attachment_type.TEXT)
                        print(f"   ✅ 有OK响应!")
                    elif response_text:
                        allure.attach("⚠️ 有响应但无OK", "结果", allure.attachment_type.TEXT)
                        print(f"   ⚠️  有响应但无OK")
                    else:
                        allure.attach("❌ 无响应", "结果", allure.attachment_type.TEXT)
                        print(f"   ❌ 无响应")
                else:
                    allure.attach(f"HTTP错误: {response.status_code}", "错误", allure.attachment_type.TEXT)
                    print(f"   ❌ HTTP错误: {response.status_code}")

                time.sleep(1)

        # 汇总结果
        with allure.step("测试结果汇总"):
            allure.attach(
                json.dumps(results, indent=2, ensure_ascii=False),
                "所有测试结果",
                allure.attachment_type.JSON
            )

            successful = sum(1 for r in results if r.get("成功") and r.get("有OK"))
            print(f"\n📊 格式测试总结: {successful}/{len(results)} 个命令有OK响应")

            allure.attach(
                f"成功命令数: {successful}/{len(results)}",
                "测试总结",
                allure.attachment_type.TEXT
            )

    @allure.epic("串口网关API测试")
    @allure.feature("ESP32-C3模块功能测试")
    @allure.story("WiFi功能测试")
    @allure.title("测试WiFi扫描功能")
    @allure.severity(allure.severity_level.NORMAL)
    def test_wifi_scan(self, serial_connection):
        """测试ESP32的WiFi扫描功能"""
        base_url = serial_connection["base_url"]
        port = serial_connection["port"]

        with allure.step("1. 设置为STA模式"):
            print("📡 设置WiFi为STA模式...")

            response = requests.post(
                f"{base_url}/api/ports/{port}/send",
                json={"command": "AT+CWMODE=1", "clear_buffer": True},
                timeout=10
            )

            allure.attach(
                json.dumps(response.json(), indent=2, ensure_ascii=False),
                "设置STA模式响应",
                allure.attachment_type.JSON
            )

            if response.status_code == 200:
                result = response.json()
                if result.get("success"):
                    print("✅ STA模式设置成功")
                    allure.attach("✅ 设置成功", "结果", allure.attachment_type.TEXT)
                else:
                    print(f"⚠️  设置失败: {result.get('response')}")
                    allure.attach("⚠️ 设置失败", "结果", allure.attachment_type.TEXT)
            else:
                allure.attach(f"HTTP错误: {response.status_code}", "错误", allure.attachment_type.TEXT)

        with allure.step("2. 扫描WiFi网络"):
            print("🔍 扫描WiFi网络...")
            allure.attach("正在扫描附近的WiFi网络...", "扫描信息", allure.attachment_type.TEXT)

            response = requests.post(
                f"{base_url}/api/ports/{port}/send",
                json={"command": "AT+CWLAP", "clear_buffer": True},
                timeout=15
            )

            allure.attach(
                f"HTTP状态码: {response.status_code}",
                "扫描状态",
                allure.attachment_type.TEXT
            )

            if response.status_code == 200:
                result = response.json()
                allure.attach(
                    json.dumps(result, indent=2, ensure_ascii=False),
                    "WiFi扫描响应",
                    allure.attachment_type.JSON
                )

                if result.get("success") and result.get("response"):
                    wifi_list = result.get("response", "")
                    print("✅ WiFi扫描成功")

                    # 解析WiFi列表
                    wifi_networks = []
                    lines = wifi_list.strip().split('\n')
                    for line in lines:
                        if line.strip() and "+CWLAP:" in line:
                            # 解析WiFi信息，例如: +CWLAP:(3,"WiFi名称",-45,"11:22:33:44:55:66",1)
                            wifi_networks.append(line.strip())

                    if wifi_networks:
                        allure.attach(
                            "\n".join(wifi_networks),
                            "发现的WiFi网络",
                            allure.attachment_type.TEXT
                        )
                        print(f"📶 发现 {len(wifi_networks)} 个WiFi网络")
                        for wifi in wifi_networks[:5]:  # 只显示前5个
                            print(f"   • {wifi}")
                    else:
                        allure.attach("未发现WiFi网络", "扫描结果", allure.attachment_type.TEXT)
                        print("📶 未发现WiFi网络")
                else:
                    allure.attach("WiFi扫描无结果", "扫描结果", allure.attachment_type.TEXT)
                    print("⚠️  WiFi扫描无结果")
            else:
                allure.attach(f"扫描失败: {response.status_code}", "错误", allure.attachment_type.TEXT)
                print(f"❌ WiFi扫描失败")

    @allure.epic("串口网关API测试")
    @allure.feature("ESP32-C3模块功能测试")
    @allure.story("网络功能测试")
    @allure.title("测试获取IP地址功能")
    @allure.severity(allure.severity_level.NORMAL)
    def test_get_ip(self, serial_connection):
        """测试获取ESP32的IP地址"""
        base_url = serial_connection["base_url"]
        port = serial_connection["port"]

        with allure.step("发送AT+CIFSR命令获取IP地址"):
            print("🌐 获取IP地址...")

            response = requests.post(
                f"{base_url}/api/ports/{port}/send",
                json={"command": "AT+CIFSR", "clear_buffer": True},
                timeout=10
            )

            allure.attach(
                f"HTTP状态码: {response.status_code}",
                "请求状态",
                allure.attachment_type.TEXT
            )

            if response.status_code == 200:
                result = response.json()
                allure.attach(
                    json.dumps(result, indent=2, ensure_ascii=False),
                    "IP地址响应",
                    allure.attachment_type.JSON
                )

                if result.get("success") and result.get("response"):
                    ip_info = result.get("response", "")
                    allure.attach(ip_info, "IP地址信息", allure.attachment_type.TEXT)

                    print("✅ 获取IP地址成功")
                    print(f"📡 IP信息:\n{ip_info}")

                    # 提取IP地址
                    lines = ip_info.strip().split('\n')
                    for line in lines:
                        if "STAIP" in line or "+CIFSR:STAIP" in line:
                            allure.attach(f"STA IP地址: {line}", "IP详情", allure.attachment_type.TEXT)
                            print(f"   📍 STA IP: {line}")
                        elif "STAMAC" in line or "+CIFSR:STAMAC" in line:
                            allure.attach(f"MAC地址: {line}", "IP详情", allure.attachment_type.TEXT)
                            print(f"   📍 MAC地址: {line}")
                else:
                    allure.attach("获取IP地址失败", "结果", allure.attachment_type.TEXT)
                    print("⚠️  获取IP地址失败")
            else:
                allure.attach(f"请求失败: {response.status_code}", "错误", allure.attachment_type.TEXT)
                print(f"❌ 获取IP地址失败")

    @allure.epic("串口网关API测试")
    @allure.feature("ESP32-C3模块功能测试")
    @allure.story("系统功能测试")
    @allure.title("测试系统重启功能")
    @allure.severity(allure.severity_level.MINOR)
    def test_rst(self, serial_connection):
        """测试ESP32系统重启命令（最后执行）"""
        base_url = serial_connection["base_url"]
        port = serial_connection["port"]

        with allure.step("发送AT+RST重启命令"):
            print("🔄 发送重启命令...")
            allure.attach("注意：此测试应在最后执行，因为会重启模块", "警告", allure.attachment_type.TEXT)

            response = requests.post(
                f"{base_url}/api/ports/{port}/send",
                json={"command": "AT+RST", "clear_buffer": True},
                timeout=5  # 重启需要更长时间
            )

            allure.attach(
                f"HTTP状态码: {response.status_code}",
                "重启状态",
                allure.attachment_type.TEXT
            )

            if response.status_code == 200:
                result = response.json()
                allure.attach(
                    json.dumps(result, indent=2, ensure_ascii=False),
                    "重启响应",
                    allure.attachment_type.JSON
                )

                print("✅ 重启命令已发送")
                print("⏳ 等待模块重启...")

                allure.attach("等待2秒让模块完成重启", "重启等待", allure.attachment_type.TEXT)
                time.sleep(2)  # 等待模块重启

                print("✅ 模块重启测试完成")
            else:
                allure.attach(f"重启命令失败: {response.status_code}", "错误", allure.attachment_type.TEXT)
                print(f"❌ 重启命令失败")

    @allure.epic("串口网关API测试")
    @allure.feature("主控功能测试")
    @allure.story("系统功能测试")
    @allure.title("测试系统版本")
    @allure.severity(allure.severity_level.MINOR)
    def test_get_sw_version(self, serial_connection):
        """测试获取主控系统版本"""
        base_url = serial_connection["base_url"]
        port = serial_connection["port"]

        with allure.step("发送AT2+GET_SW_VERSION重启命令"):
            print("🔄 发送AT2+GET_SW_VERSION重启命令...")
            allure.attach("注意：现在开始测试主控", "提醒", allure.attachment_type.TEXT)

            response = requests.post(
                f"{base_url}/api/ports/{port}/send",
                json={"command": "AT2+GET_SW_VERSION", "clear_buffer": True},
                timeout=1
            )

            allure.attach(
                f"HTTP状态码: {response.status_code}",
                "获取主控版本状态",
                allure.attachment_type.TEXT
            )

            if response.status_code == 200:
                result = response.json()
                allure.attach(
                    json.dumps(result, indent=2, ensure_ascii=False),
                    "获取版本响应",
                    allure.attachment_type.JSON
                )

                print("✅ 命令已发送")

                if result.get("success") and result.get("response"):
                    n7_info = result.get("response", "")
                    allure.attach(n7_info, "主控版本信息", allure.attachment_type.TEXT)

                    print("✅ 获取主控版本成功")
                    print(f"📡 版本信息:\n{n7_info}")
                    # 提取IP地址
                    lines = n7_info.strip().split('\n')
                    for line in lines:
                        if "N7_ANT" in line:
                            allure.attach(f"主固件版本: {line}", "固件详情", allure.attachment_type.TEXT)
                            print(f"   📍 主固件版本: {line}")
            else:
                allure.attach(f"主控版本命令失败: {response.status_code}", "错误", allure.attachment_type.TEXT)
                print(f"❌ 主控版本获取失败")

# 运行脚本
def run_allure_tests():
    """运行Allure测试"""
    import subprocess
    import sys

    print("=" * 60)
    print("🚀 ESP32-C3模块测试（带Allure报告）")
    print("=" * 60)

    # pytest命令
    cmd = [
        sys.executable, "-m", "pytest",
        __file__,
        "-v",  # 详细输出
        "-s",  # 显示print输出
        "--tb=short",  # 简短错误跟踪
        "--disable-warnings",  # 禁用警告
    ]

    print(f"运行命令: {' '.join(cmd)}")
    print()

    # 运行测试
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')

    print(result.stdout)

    if result.stderr:
        print("⚠️  警告/错误:")
        print(result.stderr)

    print(f"\n退出码: {result.returncode}")

    return result.returncode


if __name__ == "__main__":
    exit_code = run_allure_tests()
    input("\n按任意键退出...")
    sys.exit(exit_code)