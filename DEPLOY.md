# 小红书评论分析系统 - 部署文档

## 目录

- [环境要求](#环境要求)
- [Windows 部署](#windows-部署)
- [Linux 部署](#linux-部署)
- [配置说明](#配置说明)
- [常见问题](#常见问题)

---

## 环境要求

| 项目 | 要求 |
|------|------|
| Python | 3.8+ |
| 操作系统 | Windows 10/11, Ubuntu 18.04+, CentOS 7+ |
| 内存 | 最低 4GB，推荐 8GB+ |
| 磁盘 | 最低 2GB |

---

## Windows 部署

### 启动服务

1. 双击运行 `start.bat`
2. 首次运行会自动：
   - 创建Python虚拟环境
   - 安装所有依赖
   - 安装Playwright��览器
3. 浏览器访问 `http://localhost:5001`

### 停止服务

- 双击运行 `stop.bat`
- 或直接关闭启动窗口（按 Ctrl+C）

### 快速命令

```powershell
# 启动
start.bat

# 停止
stop.bat
```

### 方式二：手动部署

```powershell
# 1. 打开PowerShell，进入项目目录
cd d:\vs_code\xhs2

# 2. 创建虚拟环境
python -m venv venv

# 3. 激活虚拟环境
.\venv\Scripts\activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 安装Playwright浏览器
playwright install chromium

# 6. 创建必要目录
mkdir data output logs fonts

# 7. 启动服务
python app.py
```

### 开机自启动（可选）

创建 `xhs_analyzer_service.bat`：

```batch
@echo off
cd /d d:\vs_code\xhs2
call venv\Scripts\activate.bat
python app.py
```

然后将此脚本的快捷方式放入 `shell:startup` 目录。

---

## Linux 部署

### 启动服务

```bash
# 添加执行权限（首次运行）
chmod +x start.sh stop.sh

# 启动
./start.sh
```

### 停止服务

```bash
./stop.sh
```

### 后台运行

```bash
# 后台启动
nohup ./start.sh > /dev/null 2>&1 &

# 或使用 screen
screen -S xhs
./start.sh
# 按 Ctrl+A+D 脱离

# 重新连接
screen -r xhs
```

### 方式二：手动部署

```bash
# 1. 进入项目目录
cd /opt/xhs2

# 2. 创建虚拟环境
python3 -m venv venv

# 3. 激活虚拟环境
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 安装Playwright浏览器及系统依赖
playwright install-deps chromium
playwright install chromium

# 6. 创建必要目录
mkdir -p data output logs fonts

# 7. 启动服务
python app.py
```

### Systemd 服务（开机自启动）

创建服务文件 `/etc/systemd/system/xhs-analyzer.service`：

```ini
[Unit]
Description=XHS Comment Analyzer
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/xhs2
Environment="PATH=/opt/xhs2/venv/bin"
ExecStart=/opt/xhs2/venv/bin/python app.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启用服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable xhs-analyzer
sudo systemctl start xhs-analyzer

# 查看状态
sudo systemctl status xhs-analyzer

# 查看日志
sudo journalctl -u xhs-analyzer -f
```

### Nginx 反向代理（生产环境）

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }
}
```

---

## 配置说明

### 系统配置文件 `config.py`

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| GEMINI_API_BASE | 大模型API地址 | http://127.0.0.1:8045/v1 |
| GEMINI_API_KEY | API密钥 | - |
| GEMINI_MODEL | 模型名称 | gemini-3-flash |
| XHS_COOKIE | 小红书Cookie | - |
| ENABLE_SENTIMENT_ANALYSIS | 情感分析开关 | True |

### 获取小红书Cookie

1. 打开浏览器访问 https://www.xiaohongshu.com
2. 登录账号
3. 按F12打开开发者工具
4. 切换到 Network 标签
5. 刷新页面
6. 点击任意请求，在 Headers 中找到 Cookie
7. 复制完整Cookie值

### 环境变量配置

```bash
# Linux
export GEMINI_API_BASE="http://your-api-server:8045/v1"
export GEMINI_API_KEY="your-api-key"
export XHS_COOKIE="your-cookie"

# Windows PowerShell
$env:GEMINI_API_BASE="http://your-api-server:8045/v1"
$env:GEMINI_API_KEY="your-api-key"
$env:XHS_COOKIE="your-cookie"
```

---

## 常见问题

### 1. Playwright 安装失败

**Windows:**
```powershell
# 手动安装
playwright install chromium
```

**Linux:**
```bash
# 安装系统依赖
playwright install-deps chromium
playwright install chromium
```

### 2. 端口被占用

修改 `app.py` 最后一行的端口号：
```python
app.run(debug=False, host='0.0.0.0', port=5002, threaded=True)
```

### 3. Cookie 失效

- 小红书Cookie有效期约1-2周
- 定期更新Cookie以保持爬虫正常工作
- 在Web界面的"系统设置"中更新Cookie

### 4. 内存不足

减少并发爬取数量，在创建任务时：
- 减少 `max_works`（默认20，可改为5-10）
- 减少 `comments_per_work`（默认10，可改为5）

### 5. Linux 中文乱码

```bash
# 安装中文字体
sudo apt install fonts-wqy-zenhei fonts-wqy-microhei  # Ubuntu/Debian
sudo yum install wqy-zenhei-fonts  # CentOS/RHEL
```

### 6. 防火墙配置

```bash
# Ubuntu/Debian
sudo ufw allow 5001

# CentOS/RHEL
sudo firewall-cmd --add-port=5001/tcp --permanent
sudo firewall-cmd --reload
```

---

## 项目目录结构

```
xhs2/
├── app.py              # Flask主应用
├── config.py           # 配置文件
├── requirements.txt    # Python依赖
├── start.bat           # Windows启动脚本
├── start.sh            # Linux启动脚本
├── data/               # 数据库存储
├── output/             # 导出文件（词云、Excel）
├── logs/               # 日志文件
├── fonts/              # 字体文件
├── static/             # 静态资源
├── templates/          # HTML模板
├── models/             # 数据模型
├── services/           # 业务服务
├── utils/              # 工具函数
└── tests/              # 测试文件
```

---

## 技术支持

如遇问题，请查看日志文件：
- `logs/task.log` - 任务日志
- `logs/crawler.log` - 爬虫日志
- `logs/classifier.log` - 分类器日志
