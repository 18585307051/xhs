"""小红书评论分析系统 - Flask主应用"""
import os
import sys
import json
import threading
import time
import importlib
from flask import Flask, render_template, request, jsonify, send_file
from config import Config, update_llm_config
from models.database import Database
from services import crawler as crawler_module
from services.crawler import XHSCrawler
from services.keyword_extractor import KeywordExtractor
from services.classifier import CommentClassifier
from services.wordcloud_generator import WordCloudGenerator
from services.excel_exporter import ExcelExporter
from services.gemini_client import GeminiClient
from utils.logger import task_logger, crawler_logger, classifier_logger

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
config = Config()

# 初始化数据库
db = Database(config.DATABASE_PATH)
db.init_database()  # 创建数据库表

task_logger.info("="*60)
task_logger.info("小红书评论分析系统启动")
task_logger.info(f"数据库路径: {config.DATABASE_PATH}")
task_logger.info(f"输出目录: {config.OUTPUT_DIR}")
task_logger.info(f"情感分析: {'启用' if config.ENABLE_SENTIMENT_ANALYSIS else '禁用'}")
task_logger.info(f"LLM精炼: {'启用' if config.USE_LLM else '禁用'}")
task_logger.info("="*60)


def get_services():
    """获取完整服务实例（用于任务执行）"""
    task_logger.debug("初始化完整服务实例...")

    gemini_client = GeminiClient(
        api_base=config.GEMINI_API_BASE,
        api_key=config.GEMINI_API_KEY,
        model=config.GEMINI_MODEL
    )
    task_logger.debug(f"Gemini客户端初始化完成 | api_base={config.GEMINI_API_BASE}")

    keyword_extractor = KeywordExtractor(
        gemini_api_base=config.GEMINI_API_BASE,
        gemini_api_key=config.GEMINI_API_KEY
    )
    task_logger.debug("关键词提取器初始化完成")

    classifier = CommentClassifier(
        gemini_api_base=config.GEMINI_API_BASE,
        gemini_api_key=config.GEMINI_API_KEY,
        model=config.GEMINI_MODEL
    )
    task_logger.debug("情感分类器初始化完成")

    # 使用下载好的中文字体
    font_path = os.path.join(os.path.dirname(__file__), 'fonts', 'SimHei.ttf')
    if not os.path.exists(font_path):
        font_path = None
        task_logger.warning(f"字体文件不存在: {font_path}")
    else:
        task_logger.debug(f"词云字体: {font_path}")

    wordcloud_generator = WordCloudGenerator(font_path=font_path)
    excel_exporter = ExcelExporter()

    return {
        'keyword_extractor': keyword_extractor,
        'classifier': classifier,
        'wordcloud_generator': wordcloud_generator,
        'excel_exporter': excel_exporter
    }


def get_wordcloud_generator():
    """只获取词云生成器（用于查看结果，避免重复初始化分类器）"""
    font_path = os.path.join(os.path.dirname(__file__), 'fonts', 'SimHei.ttf')
    if not os.path.exists(font_path):
        font_path = None
    return WordCloudGenerator(font_path=font_path)


@app.route('/')
def index():
    """主页"""
    task_logger.debug("访问主页")
    return render_template('index.html')


@app.route('/api/llm-settings', methods=['GET'])
def get_llm_settings():
    """获取系统设置"""
    return jsonify({
        'success': True,
        'data': {
            'api_base': Config.GEMINI_API_BASE,
            'api_key': Config.GEMINI_API_KEY,
            'model': Config.GEMINI_MODEL,
            'cookie': Config.XHS_COOKIE,
            'enable_sentiment': Config.ENABLE_SENTIMENT_ANALYSIS
        }
    })


@app.route('/api/llm-settings', methods=['POST'])
def save_llm_settings():
    """保存系统设置"""
    task_logger.info("API: 保存系统设置")
    try:
        data = request.get_json()
        api_base = data.get('api_base', '').strip()
        api_key = data.get('api_key', '').strip()
        model = data.get('model', '').strip()
        cookie = data.get('cookie', '').strip()
        enable_sentiment = data.get('enable_sentiment', True)

        if not api_base or not api_key or not model:
            return jsonify({'success': False, 'error': '大模型配置字段不能为空'}), 400

        if update_llm_config(api_base, api_key, model, cookie if cookie else None, enable_sentiment):
            task_logger.info(f"系统设置已保存 | model={model} | enable_sentiment={enable_sentiment}")
            return jsonify({'success': True, 'message': '设置已保存'})
        else:
            return jsonify({'success': False, 'error': '保存失败'}), 500

    except Exception as e:
        task_logger.error(f"保存系统设置失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    """获取任务列表"""
    task_logger.debug("API: 获取任务列表")
    start_time = time.time()

    tasks = db.get_all_tasks()
    elapsed = time.time() - start_time

    task_logger.debug(f"API: 返回 {len(tasks)} 个任务 | 耗时: {elapsed:.3f}秒")
    return jsonify({
        'success': True,
        'data': tasks
    })


@app.route('/api/tasks', methods=['POST'])
def create_task():
    """创建新任务"""
    data = request.json
    keyword = data.get('keyword', '').strip()
    max_works = data.get('max_works', 20)
    comments_per_work = data.get('comments_per_work', 10)

    task_logger.info(f"API: 创建任务请求 | keyword={keyword} | max_works={max_works} | comments_per_work={comments_per_work}")

    if not keyword:
        task_logger.warning("API: 创建任务失败 - 关键词为空")
        return jsonify({'success': False, 'error': '关键词不能为空'}), 400

    # 创建任务
    task_id = db.create_task(keyword, max_works, comments_per_work)
    task_logger.info(f"API: 任务创建成功 | task_id={task_id}")

    return jsonify({
        'success': True,
        'data': {'task_id': task_id}
    })


@app.route('/api/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    """获取任务详情"""
    task_logger.debug(f"API: 获取任务详情 | task_id={task_id}")

    task = db.get_task(task_id)
    if not task:
        task_logger.warning(f"API: 任务不存在 | task_id={task_id}")
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    progress = db.get_task_progress(task_id)
    task.update(progress)

    task_logger.debug(f"API: 任务详情 | task_id={task_id} | status={task['status']} | works={task.get('total_works', 0)} | comments={task.get('comments_count', 0)}")
    return jsonify({
        'success': True,
        'data': task
    })


@app.route('/api/tasks/<int:task_id>/start', methods=['POST'])
def start_task(task_id):
    """启动任务（爬取+分析）"""
    task_logger.info(f"API: 启动任务请求 | task_id={task_id}")

    task = db.get_task(task_id)
    if not task:
        task_logger.warning(f"API: 任务不存在 | task_id={task_id}")
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    if task['status'] not in ['pending', 'failed']:
        task_logger.warning(f"API: 任务已运行 | task_id={task_id} | status={task['status']}")
        return jsonify({'success': False, 'error': '任务已运行'}), 400

    # 更新状态
    db.update_task_status(task_id, 'running')
    task_logger.info(f"API: 任务状态更新为running | task_id={task_id}")

    # 启动后台线程
    thread = threading.Thread(
        target=run_task,
        args=(task_id,)
    )
    # 不使用daemon线程，Playwright在daemon线程中可能有问题
    thread.daemon = False
    thread.start()

    task_logger.info(f"API: 后台线程已启动 | task_id={task_id}")
    return jsonify({'success': True})


def run_task(task_id):
    """运行任务（后台线程）"""
    task_logger.info("="*60)
    task_logger.info(f"[任务开始] task_id={task_id}")
    task_logger.info("="*60)

    start_time = time.time()

    try:
        task = db.get_task(task_id)
        keyword = task['keyword']
        max_works = task['max_works']
        comments_per_work = task['comments_per_work']

        task_logger.info(f"任务参数 | keyword={keyword} | max_works={max_works} | comments_per_work={comments_per_work}")

        services = get_services()

        # 1. 爬取数据 - 使用subprocess避免线程+Playwright问题
        task_logger.info(f"[阶段1/4] 开始爬取数据")
        db.update_task_status(task_id, 'crawling')
        db.update_task_progress(task_id, 0, 0, '正在爬取数据...')

        import subprocess
        import tempfile

        # 创建临时输出文件
        output_file = os.path.join(tempfile.gettempdir(), f'crawler_output_{task_id}.json')

        # 运行爬虫子进程
        crawler_script = os.path.join(BASE_DIR, 'run_crawler_process.py')
        cmd = [
            sys.executable,
            crawler_script,
            keyword,
            str(max_works),
            str(comments_per_work),
            output_file
        ]

        task_logger.info(f"启动爬虫子进程")
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300,
                                   cwd=BASE_DIR)
            if result.returncode != 0:
                task_logger.error(f"爬虫子进程错误: {result.stderr}")
        except subprocess.TimeoutExpired:
            task_logger.error("爬虫子进程超时")
            result = None
        except Exception as e:
            task_logger.error(f"爬虫子进程异常: {e}")
            result = None

        # 读取结果
        data = []
        if result and os.path.exists(output_file):
            try:
                with open(output_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                os.remove(output_file)
            except Exception as e:
                task_logger.error(f"读取爬虫结果失败: {e}")

        task_logger.info(f"[阶段1/4] 爬取完成 | 获取到 {len(data) if data else 0} 条评论")

        if not data:
            task_logger.info(f"爬取结果为空，任务完成（无评论）")
            db.update_task_status(task_id, 'completed')
            db.update_task_progress(task_id, 0, 0, '爬取完成，暂无评论')
            return

        # 2. 分析评论
        task_logger.info(f"[阶段2/4] 开始分析评论")
        db.update_task_status(task_id, 'analyzing')
        db.update_task_progress(task_id, 0, len(data), '正在分析评论...')

        analyzed_count = 0
        for i, item in enumerate(data):
            try:
                # 提取关键词
                keywords = services['keyword_extractor'].extract_single(
                    item['comment'],
                    use_llm=config.USE_LLM
                )
                task_logger.debug(f"关键词提取 [{i+1}/{len(data)}] | {item['comment'][:30]}... | 关键词: {keywords}")

                # 分类
                if config.ENABLE_SENTIMENT_ANALYSIS:
                    sentiment = services['classifier'].classify_single(
                        item['comment'],
                        keywords
                    )
                    classifier_logger.debug(f"情感分类 [{i+1}/{len(data)}] | sentiment={sentiment} | {item['comment'][:30]}...")
                else:
                    sentiment = '未分类'
                    task_logger.debug(f"情感分析已禁用 | 使用默认分类: 未分类")

                # 保存结果
                db.create_comment_full(
                    task_id,
                    item['work_id'],
                    item['comment'],
                    ','.join(keywords),
                    sentiment,
                    search_keyword=keyword,
                    author=item.get('author', ''),
                    like_count=item.get('like_count', 0),
                    work_title=item.get('work_title', '')
                )

                analyzed_count += 1
                if analyzed_count % 10 == 0:
                    task_logger.info(f"分析进度 | {analyzed_count}/{len(data)} | 已完成 {analyzed_count/len(data)*100:.1f}%")

            except Exception as e:
                task_logger.error(f"分析评论失败 [{i+1}] | 错误: {e}")
                continue

        task_logger.info(f"[阶段2/4] 分析完成 | 成功分析 {analyzed_count}/{len(data)} 条评论")

        # 3. 生成词云
        task_logger.info(f"[阶段3/4] 开始生成词云")
        db.update_task_status(task_id, 'generating')
        db.update_task_progress(task_id, 0, 0, '正在生成词云...')

        comments = db.get_classified_comments(task_id)
        positive_freq, negative_freq = services['wordcloud_generator'].generate_word_freq(comments)

        task_logger.info(f"词频统计 | 好评词数: {len(positive_freq)} | 差评词数: {len(negative_freq)}")

        # 确保输出目录存在
        output_dir = os.path.join(config.OUTPUT_DIR, str(task_id))
        os.makedirs(output_dir, exist_ok=True)
        task_logger.debug(f"输出目录: {output_dir}")

        positive_path = os.path.join(output_dir, 'positive.png')
        negative_path = os.path.join(output_dir, 'negative.png')

        services['wordcloud_generator'].generate_both_images(
            positive_freq, negative_freq,
            positive_path, negative_path
        )
        task_logger.info(f"词云图片生成完成 | {positive_path} | {negative_path}")

        # 4. 导出Excel
        task_logger.info(f"[阶段4/4] 开始导出Excel")

        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_keyword = ''.join(c for c in keyword if c.isalnum() or c in '_-')
        excel_filename = f'comments_{safe_keyword}_{timestamp}.xlsx'
        excel_path = os.path.join(output_dir, excel_filename)

        full_comments = db.get_comments_full_for_export(task_id)
        services['excel_exporter'].export_to_excel_full(full_comments, excel_path)

        task_logger.info(f"Excel导出完成 | {excel_path} | 共 {len(full_comments)} 条记录")

        # 完成
        elapsed = time.time() - start_time
        db.update_task_status(task_id, 'completed')
        db.update_task_progress(task_id, len(data), len(data), '任务完成')

        task_logger.info("="*60)
        task_logger.info(f"[任务完成] task_id={task_id} | 总耗时: {elapsed:.2f}秒")
        task_logger.info(f"统计 | 评论数: {len(data)} | 分析数: {analyzed_count} | 输出: {output_dir}")
        task_logger.info("="*60)

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        elapsed = time.time() - start_time

        task_logger.error("="*60)
        task_logger.error(f"[任务失败] task_id={task_id} | 耗时: {elapsed:.2f}秒")
        task_logger.error(f"错误: {e}")
        task_logger.exception(f"详细堆栈:\n{error_detail}")
        task_logger.error("="*60)

        db.update_task_status(task_id, 'failed')
        db.update_task_progress(task_id, 0, 0, str(e))


@app.route('/api/tasks/<int:task_id>/results', methods=['GET'])
def get_results(task_id):
    """获取任务结果"""
    task_logger.debug(f"API: 获取任务结果 | task_id={task_id}")
    start_time = time.time()

    task = db.get_task(task_id)
    if not task:
        task_logger.warning(f"API: 任务不存在 | task_id={task_id}")
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    comments = db.get_classified_comments(task_id)

    # 统计
    total = len(comments)
    positive = sum(1 for c in comments if c.get('sentiment') == '好评')
    negative = sum(1 for c in comments if c.get('sentiment') == '差评')
    unclassified = total - positive - negative
    classified = positive + negative  # 已分类数量

    task_logger.debug(f"统计 | 总数: {total} | 好评: {positive} | 差评: {negative} | 未分类: {unclassified}")

    # 生成词频（只初始化词云生成器，不初始化分类器）
    wordcloud_generator = get_wordcloud_generator()
    positive_freq, negative_freq = wordcloud_generator.generate_word_freq(comments)

    # ECharts数据（限制前50）
    positive_echarts = wordcloud_generator.generate_echarts_data(positive_freq, top_n=50)
    negative_echarts = wordcloud_generator.generate_echarts_data(negative_freq, top_n=50)

    # 词频表格数据
    positive_table = wordcloud_generator.generate_freq_table(positive_freq, top_n=100)
    negative_table = wordcloud_generator.generate_freq_table(negative_freq, top_n=100)

    elapsed = time.time() - start_time
    task_logger.debug(f"API: 结果返回 | task_id={task_id} | 耗时: {elapsed:.3f}秒")

    return jsonify({
        'success': True,
        'data': {
            'task': task,
            'statistics': {
                'total': total,
                'positive': positive,
                'negative': negative,
                'unclassified': unclassified,
                'positive_rate': f'{positive / classified * 100:.1f}%' if classified > 0 else '0%',
                'negative_rate': f'{negative / classified * 100:.1f}%' if classified > 0 else '0%'
            },
            'comments': comments[:100],
            'wordcloud': {
                'positive': positive_echarts,
                'negative': negative_echarts
            },
            'freq_table': {
                'positive': positive_table,
                'negative': negative_table
            }
        }
    })


@app.route('/api/tasks/<int:task_id>/export', methods=['GET'])
def export_excel(task_id):
    """导出Excel"""
    task_logger.info(f"API: 导出Excel | task_id={task_id}")

    task = db.get_task(task_id)
    if not task:
        task_logger.warning(f"API: 任务不存在 | task_id={task_id}")
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    # 查找最新生成的Excel文件
    output_dir = os.path.join(config.OUTPUT_DIR, str(task_id))
    if not os.path.exists(output_dir):
        task_logger.warning(f"API: 输出目录不存在 | {output_dir}")
        return jsonify({'success': False, 'error': '没有可导出的文件'}), 404

    # 查找Excel文件
    excel_files = [f for f in os.listdir(output_dir) if f.endswith('.xlsx') and f.startswith('comments_')]
    if not excel_files:
        task_logger.warning(f"API: 没有Excel文�� | task_id={task_id}")
        return jsonify({'success': False, 'error': '没有可导出的文件'}), 404

    # 使用最新的文件
    excel_files.sort(reverse=True)
    excel_path = os.path.join(output_dir, excel_files[0])

    task_logger.info(f"API: 导出文件 | {excel_path}")
    return send_file(excel_path, as_attachment=True)


@app.route('/api/tasks/<int:task_id>/wordcloud/<type>', methods=['GET'])
def get_wordcloud_image(task_id, type):
    """获取词云图片"""
    task_logger.debug(f"API: 获取词云图片 | task_id={task_id} | type={type}")

    if type not in ['positive', 'negative']:
        task_logger.warning(f"API: 无效的词云类型 | type={type}")
        return jsonify({'success': False, 'error': '无效类型'}), 400

    image_path = os.path.join(config.OUTPUT_DIR, str(task_id), f'{type}.png')

    if not os.path.exists(image_path):
        task_logger.warning(f"API: 词云图片不存在 | {image_path}")
        return jsonify({'success': False, 'error': '图片不存在'}), 404

    return send_file(image_path)


@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    """删除任务"""
    task_logger.info(f"API: 删除任务请求 | task_id={task_id}")

    task = db.get_task(task_id)
    if not task:
        task_logger.warning(f"API: 任务不存在 | task_id={task_id}")
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    # 不允许删除运行中的任务
    if task['status'] in ['running', 'crawling', 'analyzing', 'generating']:
        task_logger.warning(f"API: 任务运行中，无法删除 | task_id={task_id} | status={task['status']}")
        return jsonify({'success': False, 'error': '任务运行中，无法删除'}), 400

    success = db.delete_task(task_id)
    if success:
        task_logger.info(f"API: 任务删除成功 | task_id={task_id}")
        return jsonify({'success': True})
    else:
        task_logger.error(f"API: 任务删除失败 | task_id={task_id}")
        return jsonify({'success': False, 'error': '删除失败'}), 500


if __name__ == '__main__':
    task_logger.info("Flask服务器启动 | port=5001")
    app.run(debug=False, host='0.0.0.0', port=5001, threaded=True)
