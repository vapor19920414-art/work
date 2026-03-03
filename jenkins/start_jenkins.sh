#!/bin/bash

# 文件名: start_jenkins.sh
# 描述： 一键在后台启动 Jenkins（使用 nohup），并规范管理日志和配置
# 用法： ./start_jenkins.sh [start|stop|status|restart]

# ========== 用户可修改的配置区域 ==========
# Jenkins WAR 包路径
JENKINS_WAR="/media/orbbec/mydisk/jenkins/tool/jenkins.war"
# Jenkins 数据存储目录 (相当于 JENKINS_HOME)
JENKINS_DATA_DIR="/media/orbbec/mydisk/jenkins/jenkins"
# 希望 Jenkins 运行的端口
JENKINS_PORT="8081"
# 日志文件输出路径
LOG_FILE="/media/orbbec/mydisk/jenkins/tool/log/jenkins_console.log"
# Java 虚拟机额外参数 (如内存设置、编码等)
JAVA_OPTS="-Djava.awt.headless=true -Dfile.encoding=UTF-8 -Xmx1024m -Xms512m"
# ========== 配置结束 ==========

# 根据 WAR 包路径自动提取进程名标识
JENKINS_PROCESS_KEY="java.*$(basename $JENKINS_WAR)"

# 函数：检查必要文件
check_prerequisites() {
    if [[ ! -f "$JENKINS_WAR" ]]; then
        echo "错误：找不到 Jenkins WAR 文件：$JENKINS_WAR"
        exit 1
    fi
    if ! command -v java &> /dev/null; then
        echo "错误：未检测到 Java 运行时，请先安装 Java。"
        exit 1
    fi
    echo "检查通过：Java 和 WAR 文件均存在。"
}

# 函数：启动 Jenkins
start_jenkins() {
    check_prerequisites
    if is_jenkins_running; then
        echo "Jenkins 已经在运行中 (PID: $(get_jenkins_pid))，无需重复启动。"
        return 0
    fi

    echo "正在启动 Jenkins ..."
    echo "端口: $JENKINS_PORT, 数据目录: $JENKINS_DATA_DIR"
    echo "控制台日志将输出到: $LOG_FILE"

    LOG_DIR=$(dirname "$LOG_FILE")
    mkdir -p "$LOG_DIR"
    if [[ ! -w "$LOG_DIR" ]]; then
        echo "警告：当前用户可能对日志目录 $LOG_DIR 没有写入权限。"
    fi

    # 创建数据目录（如果不存在）
    mkdir -p "$JENKINS_DATA_DIR"

    # 核心启动命令：使用 nohup 在后台运行，并重定向日志
    nohup java $JAVA_OPTS -jar "$JENKINS_WAR" \
        --httpPort=$JENKINS_PORT \
        --webroot="$JENKINS_DATA_DIR/war" \
        --pluginroot="$JENKINS_DATA_DIR/plugins" \
        > "$LOG_FILE" 2>&1 &

    # 获取并显示后台进程的 PID
    local pid=$!
    echo "Jenkins 启动进程已提交，PID: $pid"
    echo "请稍候几秒，并使用 './start_jenkins.sh status' 检查状态，或查看日志: tail -f $LOG_FILE"
}

# 函数：停止 Jenkins
stop_jenkins() {
    local pid=$(get_jenkins_pid)
    if [[ -z "$pid" ]]; then
        echo "Jenkins 进程未在运行。"
        return 0
    fi

    echo "正在停止 Jenkins (PID: $pid) ..."
    kill -15 "$pid" 2>/dev/null # 先尝试优雅终止

    # 等待最多15秒，直到进程结束
    local timeout=15
    while (( timeout > 0 )) && is_jenkins_running; do
        sleep 1
        ((timeout--))
    done

    if is_jenkins_running; then
        echo "优雅停止失败，正在强制终止..."
        kill -9 "$pid" 2>/dev/null
        sleep 2
    fi

    if is_jenkins_running; then
        echo "错误：无法停止 Jenkins 进程。"
        return 1
    else
        echo "Jenkins 已成功停止。"
        # 可选：清理遗留的 nohup.out 文件
        rm -f nohup.out 2>/dev/null
    fi
}

# 函数：检查 Jenkins 运行状态
status_jenkins() {
    local pid=$(get_jenkins_pid)
    if [[ -n "$pid" ]]; then
        echo "✅ Jenkins 正在运行，PID: $pid， 端口监听状态:"
        # 检查端口占用
        ss -tlnp | grep ":$JENKINS_PORT" || echo "    警告：未检测到端口 $JENKINS_PORT 监听。"
        echo "    进程命令行:"
        ps -p "$pid" -o cmd= 2>/dev/null || echo "    无法获取进程详情。"
        echo "    日志文件: $LOG_FILE (最近5行)"
        tail -5 "$LOG_FILE" 2>/dev/null || echo "    无法读取日志文件。"
    else
        echo "❌ Jenkins 未在运行。"
        # 检查端口是否被其他进程占用
        local port_owner_pid=$(ss -tlnp | grep ":$JENKINS_PORT" | awk '{print $NF}' | cut -d',' -f2 | cut -d'=' -f2 | head -1)
        if [[ -n "$port_owner_pid" ]]; then
            echo "    警告：端口 $JENKINS_PORT 被其他进程占用 (PID: $port_owner_pid)，可能导致启动失败。"
        fi
    fi
}

# 辅助函数：获取 Jenkins 进程 PID
get_jenkins_pid() {
    pgrep -f "$JENKINS_PROCESS_KEY" 2>/dev/null | head -1
}

# 辅助函数：判断 Jenkins 是否在运行
is_jenkins_running() {
    [[ -n $(get_jenkins_pid) ]]
}

# 函数：重启 Jenkins
restart_jenkins() {
    stop_jenkins
    sleep 3  # 等待资源释放
    start_jenkins
}

# 主脚本逻辑
case "$1" in
    start)
        start_jenkins
        ;;
    stop)
        stop_jenkins
        ;;
    status)
        status_jenkins
        ;;
    restart)
        restart_jenkins
        ;;
    *)
        echo "用法: $0 {start|stop|status|restart}"
        echo ""
        echo "当前配置:"
        echo "  WAR 文件: $JENKINS_WAR"
        echo "  数据目录: $JENKINS_DATA_DIR"
        echo "  运行端口: $JENKINS_PORT"
        echo "  日志文件: $LOG_FILE"
        echo "  JVM 参数: $JAVA_OPTS"
        exit 1
        ;;
esac