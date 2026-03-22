#!/bin/bash

echo "============================================"
echo "    小红书评论分析系统 - 停止服务"
echo "============================================"
echo

# 查找并停止Flask进程（端口5001）
PID=$(lsof -ti:5001 2>/dev/null)

if [ -n "$PID" ]; then
    echo "发现运行中的服务 (PID: $PID)"
    kill $PID 2>/dev/null
    sleep 1

    # 检查是否成功停止
    if lsof -ti:5001 >/dev/null 2>&1; then
        echo "强制停止服务..."
        kill -9 $PID 2>/dev/null
    fi
    echo "服务已停止"
else
    # 备选方案：通过进程名查找
    PID=$(pgrep -f "python.*app.py" 2>/dev/null | head -1)
    if [ -n "$PID" ]; then
        echo "发现运行中的服务 (PID: $PID)"
        kill $PID 2>/dev/null
        echo "服务已停止"
    else
        echo "未发现运行中的服务"
    fi
fi

echo
