"""小红书评论分析系统 - Flask主应用"""
import os
import threading
from flask import Flask, render_template, request, jsonify, send_file
from config import Config
from models.database import Database
from services.crawler import XHSCrawler
from services.keyword_extractor import KeywordExtractor
from services.classifier import CommentClassifier
from services.wordcloud_generator import WordCloudGenerator
from services.excel_exporter import ExcelExporter
from services.gemini_client import GeminiClient


app = Flask(__name__)
config = Config()

# 初始化数据库
db = Database(config.DATABASE_PATH)
db.init_database()  # 创建数据库表


def get_services():
    """获取服务实例"""
    gemini_client = GeminiClient(
        api_base=config.GEMINI_API_BASE,
        api_key=config.GEMINI_API_KEY,
        model=config.GEMINI_MODEL
    )

    keyword_extractor = KeywordExtractor(
        gemini_api_base=config.GEMINI_API_BASE,
        gemini_api_key=config.GEMINI_API_KEY
    )

    classifier = CommentClassifier(
        gemini_api_base=config.GEMINI_API_BASE,
        gemini_api_key=config.GEMINI_API_KEY
    )

    # 使用下载好的中文字体
    font_path = os.path.join(os.path.dirname(__file__), 'fonts', 'SimHei.ttf')
    if not os.path.exists(font_path):
        font_path = None  # 如果字体不存在，使用默认字体

    wordcloud_generator = WordCloudGenerator(font_path=font_path)
    excel_exporter = ExcelExporter()

    return {
        'keyword_extractor': keyword_extractor,
        'classifier': classifier,
        'wordcloud_generator': wordcloud_generator,
        'excel_exporter': excel_exporter
    }


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    """获取任务列表"""
    tasks = db.get_all_tasks()
    return jsonify({
        'success': True,
        'data': tasks
    })


@app.route('/api/tasks', methods=['POST'])
def create_task():
    """创建新任务"""
    data = request.json
    keyword = data.get('keyword', '').strip()
    max_works = data.get('max_works', 200)
    comments_per_work = data.get('comments_per_work', 50)

    if not keyword:
        return jsonify({'success': False, 'error': '关键词不能为空'}), 400

    # 创建任务
    task_id = db.create_task(keyword, max_works, comments_per_work)

    return jsonify({
        'success': True,
        'data': {'task_id': task_id}
    })


@app.route('/api/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    """获取任务详情"""
    task = db.get_task(task_id)
    if not task:
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    progress = db.get_task_progress(task_id)
    task.update(progress)

    return jsonify({
        'success': True,
        'data': task
    })


@app.route('/api/tasks/<int:task_id>/start', methods=['POST'])
def start_task(task_id):
    """启动任务（爬取+分析）"""
    print(f"[DEBUG] start_task called with task_id={task_id}")

    task = db.get_task(task_id)
    if not task:
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    if task['status'] not in ['pending', 'failed']:
        return jsonify({'success': False, 'error': '任务已运行'}), 400

    # 更新状态
    db.update_task_status(task_id, 'running')

    # 启动后台线程
    print(f"[DEBUG] Creating thread for task {task_id}")
    thread = threading.Thread(
        target=run_task,
        args=(task_id,)
    )
    thread.daemon = True
    thread.start()
    print(f"[DEBUG] Thread started for task {task_id}")

    return jsonify({'success': True})


def run_task(task_id):
    """运行任务（后台线程）"""
    import traceback
    import datetime
    import os

    # 获取绝对路径
    base_dir = os.path.dirname(os.path.abspath(__file__))
    log_file = os.path.join(base_dir, 'task_debug.log')

    # 写入调试日志
    def log_debug(message):
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(f"[{timestamp}] [Task {task_id}] {message}\n")
            print(f"[{timestamp}] [Task {task_id}] {message}")
        except Exception as e:
            print(f"无法写入日志文件: {e}")

    log_debug(f"开始执行任务")

    try:
        task = db.get_task(task_id)
        log_debug(f"任务信息: keyword={task['keyword']}, max_works={task['max_works']}")

        services = get_services()

        # 1. 爬取数据
        log_debug(f"初始化爬虫...")
        crawler = XHSCrawler(
            cookie=config.XHS_COOKIE,
            max_works=task['max_works'],
            comments_per_work=task['comments_per_work'],
            db=db
        )
        log_debug(f"爬虫初始化完成")

        def progress_callback(current, total, message):
            db.update_task_progress(task_id, current, total, message)
            log_debug(f"进度: {current}/{total} - {message}")

        log_debug(f"开始爬取: {task['keyword']}")
        data = crawler.crawl_all(
            task['keyword'],
            task_id=task_id,
            progress_callback=progress_callback
        )
        log_debug(f"爬取完成，获取到 {len(data) if data else 0} 条数据")

        if not data:
            print(f"[DEBUG] 无数据，任务失败")
            db.update_task_status(task_id, 'failed')
            return

        # 2. 提取关键词和分类
        db.update_task_status(task_id, 'analyzing')
        db.update_task_progress(task_id, 0, len(data), '正在分析评论...')

        for i, item in enumerate(data):
            # 提取关键词
            keywords = services['keyword_extractor'].extract_single(
                item['comment'],
                use_llm=config.USE_LLM
            )

            # 分类 (根据配置决定是否启用)
            if config.ENABLE_SENTIMENT_ANALYSIS:
                sentiment = services['classifier'].classify_single(
                    item['comment'],
                    keywords
                )
            else:
                sentiment = '未分类'

            # 保存��果
            db.create_comment_full(
                task_id,
                item['work_id'],
                item['comment'],
                ','.join(keywords),
                sentiment,
                search_keyword=task['keyword'],
                author=item.get('author', ''),
                like_count=item.get('like_count', 0),
                work_title=item.get('work_title', '')
            )

        # 3. 生成词云
        db.update_task_status(task_id, 'generating')
        db.update_task_progress(task_id, 0, 0, '正在生成词云...')

        comments = db.get_classified_comments(task_id)
        positive_freq, negative_freq = services['wordcloud_generator'].generate_word_freq(comments)

        # 确保输出目录存在
        output_dir = os.path.join(config.OUTPUT_DIR, str(task_id))
        os.makedirs(output_dir, exist_ok=True)

        positive_path = os.path.join(output_dir, 'positive.png')
        negative_path = os.path.join(output_dir, 'negative.png')

        services['wordcloud_generator'].generate_both_images(
            positive_freq, negative_freq,
            positive_path, negative_path
        )

        # 导出Excel - 使用新的文件名格式
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        # 清理关键词中的特殊字符
        safe_keyword = ''.join(c for c in task['keyword'] if c.isalnum() or c in '_-')
        excel_filename = f'comments_{safe_keyword}_{timestamp}.xlsx'
        excel_path = os.path.join(output_dir, excel_filename)

        # 获取完整数据用于导出
        full_comments = db.get_comments_full_for_export(task_id)
        services['excel_exporter'].export_to_excel_full(full_comments, excel_path)

        # 完成
        db.update_task_status(task_id, 'completed')
        db.update_task_progress(task_id, len(data), len(data), '任务完成')

    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"任务执行失败: {e}")
        print(f"详细错误:\n{error_detail}")

        # 写入错误日志文件
        with open('error.log', 'a', encoding='utf-8') as f:
            f.write(f"\n=== Task {task_id} Error ===\n")
            f.write(f"Error: {e}\n")
            f.write(f"Traceback:\n{error_detail}\n")

        db.update_task_status(task_id, 'failed')
        db.update_task_progress(task_id, 0, 0, str(e))


@app.route('/api/tasks/<int:task_id>/results', methods=['GET'])
def get_results(task_id):
    """获取任务结果"""
    task = db.get_task(task_id)
    if not task:
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    comments = db.get_classified_comments(task_id)

    # 统计
    total = len(comments)
    positive = sum(1 for c in comments if c.get('sentiment') == '好评')
    negative = sum(1 for c in comments if c.get('sentiment') == '差评')
    unclassified = total - positive - negative

    # 生成词频
    services = get_services()
    positive_freq, negative_freq = services['wordcloud_generator'].generate_word_freq(comments)

    # ECharts数据
    positive_echarts = services['wordcloud_generator'].generate_echarts_data(positive_freq)
    negative_echarts = services['wordcloud_generator'].generate_echarts_data(negative_freq)

    return jsonify({
        'success': True,
        'data': {
            'task': task,
            'statistics': {
                'total': total,
                'positive': positive,
                'negative': negative,
                'unclassified': unclassified,
                'positive_rate': f'{positive / total * 100:.1f}%' if total > 0 else '0%',
                'negative_rate': f'{negative / total * 100:.1f}%' if total > 0 else '0%'
            },
            'comments': comments[:100],  # 只返回前100条
            'wordcloud': {
                'positive': positive_echarts,
                'negative': negative_echarts
            }
        }
    })


@app.route('/api/tasks/<int:task_id>/export', methods=['GET'])
def export_excel(task_id):
    """导出Excel"""
    task = db.get_task(task_id)
    if not task:
        return jsonify({'success': False, 'error': '任务不存在'}), 404

    excel_path = os.path.join(config.OUTPUT_DIR, str(task_id), 'comments.xlsx')

    if not os.path.exists(excel_path):
        # 生成Excel
        comments = db.get_classified_comments(task_id)
        services = get_services()
        os.makedirs(os.path.dirname(excel_path), exist_ok=True)
        services['excel_exporter'].export_to_excel(comments, excel_path)

    return send_file(excel_path, as_attachment=True)


@app.route('/api/tasks/<int:task_id>/wordcloud/<type>', methods=['GET'])
def get_wordcloud_image(task_id, type):
    """获取词云图片"""
    if type not in ['positive', 'negative']:
        return jsonify({'success': False, 'error': '无效类型'}), 400

    image_path = os.path.join(config.OUTPUT_DIR, str(task_id), f'{type}.png')

    if not os.path.exists(image_path):
        return jsonify({'success': False, 'error': '图片不存在'}), 404

    return send_file(image_path)


if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000, threaded=True)
