#!/bin/bash

echo "============================================"
echo "   小红书评论分析系统 - Linux 启动脚本"
echo "============================================"
echo ""

# 切换到脚本所在目录
cd "$(dirname "$0")"

# 检查Python3是否安装
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未检测到Python3，请先安装Python 3.8+"
    echo "Ubuntu/Debian: sudo apt install python3 python3-pip python3-venv"
    echo "CentOS/RHEL: sudo yum install python3 python3-pip"
    exit 1
fi

# 检查虚拟环境是否存在
if [ ! -d "venv" ]; then
    echo "[信息] 未检测到虚拟环境，正在创建..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "[错误] 创建虚拟环境失败"
        exit 1
    fi
    echo "[完成] 虚拟环境创建成功"
fi

# 激活虚拟环境
source venv/bin/activate

# 检查依赖是否已安装
if ! pip show flask &> /dev/null; then
    echo "[信息] 正在安装依赖..."
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "[错误] 依赖安装失败"
        exit 1
    fi
    echo "[完成] 依赖安装成功"

    # 安装Playwright浏览器
    echo "[信息] 正在安装Playwright浏览器（首次运行需要）..."
    playwright install chromium
    if [ $? -ne 0 ]; then
        echo "[警告] Playwright浏览器安装失败，请手动执行: playwright install chromium"
        echo "[提示] 可能需要安装系统依赖: playwright install-deps chromium"
    fi
fi

# 确保必要目录存在
mkdir -p data output logs fonts

echo ""
echo "[启动] 正在启动服务器..."
echo "[地址] http://localhost:5001"
echo "[提示] 按 Ctrl+C 停止服务器"
echo "============================================"
echo ""

python app.py
