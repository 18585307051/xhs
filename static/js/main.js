// 小红书评论分析系统 - 前端脚本

let currentTaskId = null;
let progressInterval = null;
let allComments = [];
let currentFilter = 'all';

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    loadTasks();
    initEventListeners();
});

// 初始化事件监听
function initEventListeners() {
    // 创建任务表单
    document.getElementById('taskForm').addEventListener('submit', handleCreateTask);

    // 导出按钮
    document.getElementById('exportExcel').addEventListener('click', () => exportFile('excel'));
    document.getElementById('exportPositiveImg').addEventListener('click', () => exportFile('positive'));
    document.getElementById('exportNegativeImg').addEventListener('click', () => exportFile('negative'));

    // 筛选按钮
    document.querySelectorAll('.filter-bar button').forEach(btn => {
        btn.addEventListener('click', function() {
            currentFilter = this.dataset.filter;
            document.querySelectorAll('.filter-bar button').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            renderComments();
        });
    });
}

// 加载任务列表
async function loadTasks() {
    try {
        const response = await fetch('/api/tasks');
        const result = await response.json();

        if (result.success) {
            renderTasks(result.data);
        }
    } catch (error) {
        console.error('加载任务失败:', error);
    }
}

// 渲染任务列表
function renderTasks(tasks) {
    const container = document.getElementById('taskList');

    if (!tasks || tasks.length === 0) {
        container.innerHTML = '<p class="empty-message">暂无任务，请创建新任务</p>';
        return;
    }

    container.innerHTML = tasks.map(task => `
        <div class="task-card ${task.status}">
            <div class="task-info">
                <h3>${escapeHtml(task.keyword)}</h3>
                <p>状态: ${getStatusText(task.status)} | 创建时间: ${formatTime(task.created_at)}</p>
            </div>
            <div class="task-actions">
                ${task.status === 'pending' || task.status === 'failed' ?
                    `<button class="btn btn-primary btn-sm" onclick="startTask(${task.id})">启动</button>` : ''}
                ${task.status === 'completed' ?
                    `<button class="btn btn-success btn-sm" onclick="viewResults(${task.id})">查看结果</button>` : ''}
                ${task.status === 'running' ?
                    `<button class="btn btn-sm" onclick="viewProgress(${task.id})">查看进度</button>` : ''}
            </div>
        </div>
    `).join('');
}

// 创建任务
async function handleCreateTask(e) {
    e.preventDefault();

    const keyword = document.getElementById('keyword').value.trim();
    const maxWorks = parseInt(document.getElementById('maxWorks').value) || 200;
    const commentsPerWork = parseInt(document.getElementById('commentsPerWork').value) || 50;

    if (!keyword) {
        alert('请输入搜索关键词');
        return;
    }

    try {
        // 创建任务
        const createResponse = await fetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ keyword, max_works: maxWorks, comments_per_work: commentsPerWork })
        });

        const createResult = await createResponse.json();

        if (!createResult.success) {
            alert('创建任务失败: ' + createResult.error);
            return;
        }

        const taskId = createResult.data.task_id;

        // 立即启动任务
        await startTask(taskId);

        // 清空表单
        document.getElementById('keyword').value = '';

    } catch (error) {
        console.error('创建任务失败:', error);
        alert('创建任务失败');
    }
}

// 启动任务
async function startTask(taskId) {
    try {
        await fetch(`/api/tasks/${taskId}/start`, { method: 'POST' });

        // 刷新任务列表
        loadTasks();

        // 显示进度
        viewProgress(taskId);

    } catch (error) {
        console.error('启动任务失败:', error);
        alert('启动任务失败');
    }
}

// 查看进度
function viewProgress(taskId) {
    currentTaskId = taskId;

    document.getElementById('progressSection').style.display = 'block';
    document.getElementById('resultsSection').style.display = 'none';

    // 开始轮询进度
    if (progressInterval) {
        clearInterval(progressInterval);
    }

    progressInterval = setInterval(() => fetchProgress(taskId), 2000);
    fetchProgress(taskId);
}

// 获取进度
async function fetchProgress(taskId) {
    try {
        const response = await fetch(`/api/tasks/${taskId}`);
        const result = await response.json();

        if (!result.success) return;

        const task = result.data;

        // 更新进度显示
        document.getElementById('progressStatus').textContent = getStatusText(task.status);
        document.getElementById('progressText').textContent = `${task.current || 0}/${task.total || 0}`;
        document.getElementById('progressMessage').textContent = task.message || '';

        const percentage = task.total > 0 ? (task.current / task.total * 100) : 0;
        document.getElementById('progressFill').style.width = percentage + '%';

        // 如果任务完成或失败，停止轮询
        if (task.status === 'completed') {
            clearInterval(progressInterval);
            loadTasks();
            viewResults(taskId);
        } else if (task.status === 'failed') {
            clearInterval(progressInterval);
            loadTasks();
            alert('任务失败: ' + (task.message || '未知错误'));
        }

    } catch (error) {
        console.error('获取进度失败:', error);
    }
}

// 查看结果
async function viewResults(taskId) {
    currentTaskId = taskId;

    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'block';

    try {
        const response = await fetch(`/api/tasks/${taskId}/results`);
        const result = await response.json();

        if (!result.success) {
            alert('获取结果失败');
            return;
        }

        const data = result.data;

        // 更新统计
        document.getElementById('statTotal').textContent = data.statistics.total;
        document.getElementById('statPositive').textContent = data.statistics.positive;
        document.getElementById('statNegative').textContent = data.statistics.negative;
        document.getElementById('statPositiveRate').textContent = data.statistics.positive_rate;

        // 存储评论并渲染
        allComments = data.comments || [];
        renderComments();

        // 渲染词云
        renderWordcloud('positiveWordcloud', data.wordcloud.positive, '#28a745');
        renderWordcloud('negativeWordcloud', data.wordcloud.negative, '#dc3545');

    } catch (error) {
        console.error('获取结果失败:', error);
        alert('获取结果失败');
    }
}

// 渲染评论
function renderComments() {
    const tbody = document.getElementById('commentsBody');

    let filtered = allComments;
    if (currentFilter === '好评') {
        filtered = allComments.filter(c => c.sentiment === '好评');
    } else if (currentFilter === '差评') {
        filtered = allComments.filter(c => c.sentiment === '差评');
    }

    tbody.innerHTML = filtered.map(comment => `
        <tr>
            <td>${escapeHtml(comment.comment || comment.content || '')}</td>
            <td>${escapeHtml(comment.keywords || '')}</td>
            <td>
                <span class="sentiment-tag ${getSentimentClass(comment.sentiment)}">
                    ${escapeHtml(comment.sentiment || '未分类')}
                </span>
            </td>
        </tr>
    `).join('');
}

// 渲染词云
function renderWordcloud(containerId, data, color) {
    const chart = echarts.init(document.getElementById(containerId));

    if (!data || data.length === 0) {
        chart.setOption({
            title: {
                text: '暂无数据',
                left: 'center',
                top: 'center',
                textStyle: { color: '#999', fontSize: 16 }
            }
        });
        return;
    }

    const option = {
        series: [{
            type: 'wordCloud',
            shape: 'circle',
            left: 'center',
            top: 'center',
            width: '90%',
            height: '90%',
            sizeRange: [14, 60],
            rotationRange: [-45, 45],
            rotationStep: 15,
            gridSize: 8,
            drawOutOfBound: false,
            textStyle: {
                fontFamily: 'sans-serif',
                fontWeight: 'bold',
                color: function(params) {
                    const colors = [color, shadeColor(color, 20), shadeColor(color, 40), shadeColor(color, -20)];
                    return colors[Math.floor(Math.random() * colors.length)];
                }
            },
            emphasis: {
                textStyle: {
                    shadowBlur: 10,
                    shadowColor: '#333'
                }
            },
            data: data
        }]
    };

    chart.setOption(option);
    window.addEventListener('resize', () => chart.resize());
}

// 导出文件
function exportFile(type) {
    if (!currentTaskId) return;

    let url;
    if (type === 'excel') {
        url = `/api/tasks/${currentTaskId}/export`;
    } else {
        url = `/api/tasks/${currentTaskId}/wordcloud/${type}`;
    }

    window.open(url, '_blank');
}

// 工具函数
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function getStatusText(status) {
    const statusMap = {
        'pending': '待运行',
        'running': '爬取中',
        'analyzing': '分析中',
        'generating': '生成中',
        'completed': '已完成',
        'failed': '失败'
    };
    return statusMap[status] || status;
}

function getSentimentClass(sentiment) {
    if (sentiment === '好评') return 'positive';
    if (sentiment === '差评') return 'negative';
    return 'neutral';
}

function formatTime(timestamp) {
    if (!timestamp) return '-';
    const date = new Date(timestamp);
    return date.toLocaleString('zh-CN');
}

function shadeColor(color, percent) {
    const num = parseInt(color.replace('#', ''), 16);
    const amt = Math.round(2.55 * percent);
    const R = (num >> 16) + amt;
    const G = (num >> 8 & 0x00FF) + amt;
    const B = (num & 0x0000FF) + amt;
    return '#' + (0x1000000 +
        (R < 255 ? R < 1 ? 0 : R : 255) * 0x10000 +
        (G < 255 ? G < 1 ? 0 : G : 255) * 0x100 +
        (B < 255 ? B < 1 ? 0 : B : 255)
    ).toString(16).slice(1);
}
