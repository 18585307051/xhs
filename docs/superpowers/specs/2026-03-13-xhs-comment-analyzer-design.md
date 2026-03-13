# 小红书评论分析系统设计文档

## 项目概述

构建一个小红书数据爬取分析词云统计系统，实现以下功能：
1. 用户输入搜索内容，爬取小红书搜索结果的前200个作品
2. 爬取每个作品的评论（数量用户可配置）
3. 提取评论关键词（jieba + 大模型精炼）
4. 使用Gemini大模型进行情感分类（好评/差评）
5. 生成词云并导出Excel

## 技术选型

| 项目 | 选择 | 说明 |
|------|------|------|
| 后端框架 | Flask | 轻量级Web框架 |
| 前端 | 原生HTML/CSS/JS + ECharts | 简单直接 |
| 爬虫 | Playwright | 模拟浏览器，处理动态加载 |
| 分词 | jieba + TF-IDF | 中文分词和��键词提取 |
| 大模型 | Gemini API | 关键词精炼和情感分类 |
| 数据存储 | SQLite | 轻量级数据库，支持断点续爬 |
| 词云 | ECharts + wordcloud | 前端渲染 + 图片下载 |
| Excel | pandas + openpyxl | 数据导出 |

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      Web界面 (Flask)                         │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐        │
│  │搜索输入 │  │进度展示 │  │词云展示 │  │Excel下载│        │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘        │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                      服务层                                  │
│  ┌─────���────┐  ┌──────────────┐  ┌───────────┐             │
│  │ Crawler  │→ │KeywordExtract│→ │Classifier │             │
│  │ (爬虫)   │  │ (关键词提取)  │  │ (分类)    │             │
│  └──────────┘  └──────────────┘  └───────────┘             │
│       │              │                  │                   │
│       ▼              ▼                  ▼                   │
│  ┌─────────────────────────────────────────────┐           │
│  │              SQLite 数据库                   │           │
│  └─────────────────────────────────────────────┘           │
│       │                                          │          │
│       ▼                                          ▼          │
│  ┌───────────┐                           ┌──────────────┐   │
│  │WordCloud │                           │ExcelHandler  │   │
│  │(词云生成)│                           │(Excel导出)   │   │
│  └───────────┘                           └──────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 项目结构

```
xhs2/
├── app.py                 # Flask入口和路由
├── config.py              # 配置管理（API密钥、Cookie等）
├── requirements.txt       # 依赖包
├── models/
│   ├── __init__.py
│   └── database.py        # SQLite模型和操作
├── services/
│   ├── __init__.py
│   ├── crawler.py         # 小红书爬虫
│   ├── keyword_extractor.py # 关键词提取
│   ├── classifier.py      # 大模型分类
│   ├── wordcloud_gen.py   # 词云生成
│   └── excel_handler.py   # Excel处理
├── utils/
│   ├── __init__.py
│   └── helpers.py         # 工具函数
├── templates/
│   └── index.html         # Web界面
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js         # 前端逻辑和ECharts
├── output/                # 导出文件目录
└── tests/                 # 测试代码
    ├── test_crawler.py
    ├── test_keyword_extractor.py
    ├── test_classifier.py
    ├── test_wordcloud.py
    ├── test_excel_handler.py
    ├── test_database.py
    └── test_api.py
```

## 数据流程

```
用户输入搜索内容
     │
     ▼
┌─────────────┐
│ 1. 爬取阶段 │  Playwright搜索小红书 → 获取前200个作品 → 爬取每个作品的评论
└─────────────┘
     │
     ▼
┌─────────────┐
│ 2. 存储阶段 │  评论原文存入SQLite (支持断点续爬)
└─────────────┘
     │
     ▼
┌─────────────┐
│ 3. 提取阶段 │  jieba分词 + TF-IDF提取关键词 → Gemini精炼优化
└─────────────┘
     │
     ▼
┌─────────────┐
│ 4. 分类阶段 │  Gemini批量情感分类 (好评/差评)，每批50条
└─────────────┘
     │
     ▼
┌─────────────┐
│ 5. 输出阶段 │  更新SQLite → 生成ECharts词云 → 导出Excel
└─────────────┘
```

## 模块设计

### 1. Crawler 爬虫模块

**文件**: `services/crawler.py`

```python
class XHSCrawler:
    def __init__(self, cookie: str, max_works: int = 200, comments_per_work: int = 50)

    def search(self, keyword: str) -> list[dict]
        """搜索小红书，返回作品列表"""

    def get_comments(self, work_id: str) -> list[dict]
        """获取单个作品的评论"""

    def crawl_all(self, keyword: str) -> list[dict]
        """完整爬取流程：搜索→遍历作品→爬评论"""
```

**关键点**：
- 使用Playwright模拟浏览器
- 支持cookie认证
- 支持断点续爬（检查SQLite中是否已爬取）

### 2. KeywordExtractor 关键词提取模块

**文件**: `services/keyword_extractor.py`

```python
class KeywordExtractor:
    def __init__(self, gemini_api_base: str, gemini_api_key: str)

    def extract_by_jieba(self, text: str, top_n: int = 5) -> list[str]
        """jieba分词 + TF-IDF提取关键词"""

    def refine_by_llm(self, text: str, keywords: list[str]) -> list[str]
        """Gemini大模型精炼关键词"""

    def extract(self, comments: list[str]) -> list[tuple[str, list[str]]]
        """批量提取：评论 → (评论原文, 关键词列表)"""
```

**关键点**：
- jieba使用停用词过滤，再用TF-IDF提取
- Gemini精炼时提供原始评论和jieba结果，让模型优化

### 3. Classifier 情感分类模块

**文件**: `services/classifier.py`

```python
class CommentClassifier:
    def __init__(self, gemini_api_base: str, gemini_api_key: str)

    def classify_single(self, comment: str, keywords: list[str]) -> str
        """单条评论分类，返回 '好评' 或 '差评'"""

    def classify_batch(self, items: list[tuple[str, list[str]]], batch_size: int = 50) -> list[tuple[str, list[str], str]]
        """批量分类，返回 (评论原文, 关键词, 分类结果)"""
```

**Gemini分类Prompt**：
```
你是一个评论情感分析专家。请判断以下评论的情感倾向。

评论原文：{comment}
提取的关键词：{keywords}

请只回答 "好评" 或 "差评"，不要有其他内容。
```

### 4. WordCloudGenerator 词云模块

**文件**: `services/wordcloud_gen.py`

```python
class WordCloudGenerator:
    def __init__(self, font_path: str = None)

    def generate_word_freq(self, classified_data: list) -> dict[str, int]
        """统计词频，返回 {关键词: 出现次数}"""

    def generate_echarts_data(self, word_freq: dict) -> list[dict]
        """生成ECharts格式数据: [{"name": "关键词", "value": 次数}, ...]"""

    def generate_image(self, word_freq: dict, output_path: str) -> str
        """生成PNG词云图片供下载"""
```

**关键点**：
- 分离好评/差评词云
- ECharts数据直接传给前端渲染
- PNG图片使用wordcloud库生成，支持中文字体

### 5. ExcelHandler Excel处理模块

**文件**: `services/excel_handler.py`

```python
class ExcelHandler:
    def export_to_excel(self, data: list[dict], output_path: str) -> str
        """导出数据到Excel，包含：评论原文、关键词、分类"""

    def read_from_excel(self, file_path: str) -> list[dict]
        """从Excel读取数据"""
```

**Excel格式**：
| 评论原文 | 关键词 | 分类 |
|---------|--------|------|
| 这款面膜很温和... | 温和,不刺激 | 好评 |
| 用了过敏... | 过敏,刺激 | 差评 |

## 数据库设计

**文件**: `models/database.py`

```sql
-- 搜索任务表
CREATE TABLE search_tasks (
    id INTEGER PRIMARY KEY,
    keyword TEXT NOT NULL,
    max_works INTEGER DEFAULT 200,
    comments_per_work INTEGER DEFAULT 50,
    status TEXT DEFAULT 'pending',  -- pending/running/completed/failed
    created_at TIMESTAMP,
    completed_at TIMESTAMP
);

-- 作品表
CREATE TABLE works (
    id INTEGER PRIMARY KEY,
    task_id INTEGER,
    xhs_work_id TEXT,
    title TEXT,
    author TEXT,
    like_count INTEGER,
    crawl_status TEXT DEFAULT 'pending',  -- 支持断点续爬
    FOREIGN KEY (task_id) REFERENCES search_tasks(id)
);

-- 评论表
CREATE TABLE comments (
    id INTEGER PRIMARY KEY,
    work_id INTEGER,
    content TEXT NOT NULL,
    keywords TEXT,           -- JSON格式存储关键词列表
    sentiment TEXT,          -- 好评/差评/NULL(未分类)
    crawl_time TIMESTAMP,
    FOREIGN KEY (work_id) REFERENCES works(id)
);
```

## API设计

**文件**: `app.py`

### 接口列表

```
POST /api/search
  请求: { "keyword": "面膜", "max_works": 200, "comments_per_work": 50 }
  响应: { "task_id": 1, "message": "任务已创建" }

GET /api/status/<task_id>
  响应: { "status": "running", "progress": "45/200 作品", "comments_count": 1234 }

GET /api/wordcloud/<task_id>
  响应: {
    "positive": [{"name": "温和", "value": 156}, ...],
    "negative": [{"name": "过敏", "value": 23}, ...]
  }

GET /api/export/<task_id>
  响应: Excel文件下载 (评论原文 + 关键词 + 分类)

GET /api/wordcloud-image/<task_id>?type=positive|negative|all
  响应: PNG图片下载
```

## Web界面设计

**文件**: `templates/index.html`

```
┌────────────────────────────────────────────────────────────┐
│  小红书评论分析系统                                          │
├────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 搜索内容: [____________]  作品数: [200▼] 评论数: [50▼] │  │
│  │            (在小红书搜索的内容)       [开始分析]       │  │
│  └──────────────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────────────┤
│  进度: ████████████░░░░░░░░ 60%  (120/200作品, 3560条评论)  │
├────────────────────────────────────────────────────────────┤
│  ┌─────────────────────┐  ┌─────────────────────┐         │
│  │     好评词云         │  │     差评词云         │         │
│  │   [ECharts渲染]      │  │   [ECharts渲染]      │         │
│  │                     │  │                     │         │
│  └─────────────────────┘  └─────────────────────┘         │
├────────────────────────────────────────────────────────────┤
│  [下载Excel] [下载好评词云] [下载差评词云] [下载全部词云]     │
└────────────────────────────────────────────────────────────┘
```

**交互流程**：
1. 输入搜索内容 → 点击开始分析
2. 轮询 `/api/status` 显示实时进度
3. 完成后自动加载词云
4. 按钮下载Excel和词云图片

## 配置管理

**文件**: `config.py`

```python
class Config:
    # Gemini API 配置
    GEMINI_API_BASE = "http://127.0.0.1:8045/v1"
    GEMINI_API_KEY = "sk-3408722146534b93a631e9512decd04d"

    # 小红书 Cookie
    XHS_COOKIE = "..."  # 用户提供的完整cookie

    # 数据库
    DATABASE_PATH = "data/xhs_analyzer.db"

    # 输出目录
    OUTPUT_DIR = "output"
```

## 测试策略

### 测试目录结构

```
tests/
├── test_crawler.py        # 爬虫模块测试
├── test_keyword_extractor.py  # 关键词提取测试
├── test_classifier.py     # 分类模块测试
├── test_wordcloud.py      # 词云生成测试
├── test_excel_handler.py  # Excel处理测试
├── test_database.py       # 数据库操作测试
└── test_api.py            # API接口测试
```

### 测试原则

1. 每个模块完成后立即写测试
2. 外部API（Gemini、小红书）使用Mock模拟
3. 测试覆盖率目标: 80%+
4. 使用pytest作为测试框架

### 测试示例

```python
# test_keyword_extractor.py
def test_jieba_extract():
    extractor = KeywordExtractor(...)
    result = extractor.extract_by_jieba("这款面膜很温和，不刺激皮肤")
    assert "温和" in result or "不刺激" in result

def test_llm_refine(mocker):
    mocker.patch('services.keyword_extractor.gemini_call', return_value=["温和", "不刺激"])
    extractor = KeywordExtractor(...)
    result = extractor.refine_by_llm("这款面膜很温和", ["温和"])
    assert "温和" in result
```

## 依赖包

**文件**: `requirements.txt`

```
flask>=2.3.0
playwright>=1.40.0
jieba>=0.42.1
pandas>=2.0.0
openpyxl>=3.1.0
wordcloud>=1.9.0
requests>=2.31.0
pytest>=7.4.0
pytest-mock>=3.12.0
```

## 实现任务拆分

1. **环境搭建** - 创建项目结构、安装依赖
2. **数据库模块** - SQLite模型和操作 + 测试
3. **爬虫模块** - Playwright爬虫 + 测试
4. **关键词提取模块** - jieba + Gemini精炼 + 测试
5. **分类模块** - Gemini情感分类 + 测试
6. **词云模块** - ECharts数据 + PNG生成 + 测试
7. **Excel模块** - 导出Excel + 测试
8. **Web界面** - Flask路由 + HTML/CSS/JS
9. **集成测试** - 端到端测试
10. **文档和提交** - README + Git提交

## 成功标准

1. 能够成功爬取小红书搜索结果的前200个作品评论
2. 关键词提取准确率 > 80%
3. 情感分类准确率 > 85%
4. 词云展示正常，支持好评/差评分离
5. Excel导出包含：评论原文、关键词、分类
6. 所有模块有对应测试，覆盖率 > 80%
