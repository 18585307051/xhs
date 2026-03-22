// ���红书评论分析系统 - 前端脚本

let currentTaskId = null;
let progressInterval = null;
let allComments = [];
let allTasks = [];
let currentFilter = 'all';
let currentPage = 1;
let pageSize = 10;
let searchKeyword = '';
let taskSearchKeyword = '';

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    initSidebar();
    loadTasks();
    initEventListeners();
});

// 初始化侧边栏
function initSidebar() {
    const sidebar = document.getElementById('sidebar');
    const mainContent = document.getElementById('mainContent');
    const toggleBtn = document.getElementById('sidebarToggle');
    const resizeHandle = document.getElementById('sidebarResizeHandle');

    // 创建展开按钮
    const expandBtn = document.createElement('button');
    expandBtn.className = 'sidebar-expand-btn';
    expandBtn.innerHTML = '▶';
    expandBtn.title = '展开任务列表';
    document.body.appendChild(expandBtn);

    // 收起按钮点击
    toggleBtn.addEventListener('click', function() {
        sidebar.classList.add('collapsed');
        mainContent.classList.add('expanded');
        expandBtn.classList.add('show');
        toggleBtn.innerHTML = '▶';
    });

    // 展开按钮点击
    expandBtn.addEventListener('click', function() {
        sidebar.classList.remove('collapsed');
        mainContent.classList.remove('expanded');
        expandBtn.classList.remove('show');
        toggleBtn.innerHTML = '◀';
    });

    // 拖拽缩放功能
    let isResizing = false;
    const minWidth = 200;
    const maxWidth = 500;

    resizeHandle.addEventListener('mousedown', function(e) {
        isResizing = true;
        resizeHandle.classList.add('resizing');
        document.body.style.cursor = 'col-resize';
        document.body.style.userSelect = 'none';
        e.preventDefault();
    });

    document.addEventListener('mousemove', function(e) {
        if (!isResizing) return;

        const newWidth = e.clientX;
        if (newWidth >= minWidth && newWidth <= maxWidth) {
            sidebar.style.width = newWidth + 'px';
        }
    });

    document.addEventListener('mouseup', function() {
        if (isResizing) {
            isResizing = false;
            resizeHandle.classList.remove('resizing');
            document.body.style.cursor = '';
            document.body.style.userSelect = '';
        }
    });
}

// 初始化事件监听
function initEventListeners() {
    // 新建任务按钮
    document.getElementById('newTaskBtn').addEventListener('click', showCreateForm);

    // 取消按钮
    document.getElementById('cancelTaskBtn').addEventListener('click', hideCreateForm);

    // 创建任务表单
    document.getElementById('taskForm').addEventListener('submit', handleCreateTask);

    // 导出按钮
    document.getElementById('exportExcel').addEventListener('click', () => exportFile('excel'));

    // 筛选按钮
    document.querySelectorAll('.filter-bar button').forEach(btn => {
        btn.addEventListener('click', function() {
            currentFilter = this.dataset.filter;
            currentPage = 1; // 重置页码
            document.querySelectorAll('.filter-bar button').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            renderComments();
        });
    });

    // 每页显示数量选择
    document.getElementById('pageSize').addEventListener('change', function() {
        pageSize = parseInt(this.value);
        currentPage = 1; // 重置页码
        renderComments();
    });

    // 评论搜索
    document.getElementById('commentSearch').addEventListener('input', function() {
        searchKeyword = this.value.trim().toLowerCase();
        currentPage = 1;
        renderComments();
    });

    // 清除搜索
    document.getElementById('clearSearch').addEventListener('click', function() {
        document.getElementById('commentSearch').value = '';
        searchKeyword = '';
        currentPage = 1;
        renderComments();
    });

    // 任务搜索
    document.getElementById('taskSearch').addEventListener('input', function() {
        taskSearchKeyword = this.value.trim().toLowerCase();
        renderTasks(allTasks);
    });

    // 大模型设置按钮
    document.getElementById('settingsBtn').addEventListener('click', openSettingsModal);
    document.getElementById('settingsClose').addEventListener('click', closeSettingsModal);
    document.getElementById('settingsCancel').addEventListener('click', closeSettingsModal);
    document.getElementById('settingsSave').addEventListener('click', saveSettings);
    document.getElementById('settingsModal').addEventListener('click', function(e) {
        if (e.target === this) closeSettingsModal();
    });
}

// 显示创建任务表单
function showCreateForm() {
    document.getElementById('createTaskSection').style.display = 'block';
    document.getElementById('taskProgressSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'none';
    document.getElementById('keyword').focus();
}

// 隐藏创建任务表单
function hideCreateForm() {
    document.getElementById('createTaskSection').style.display = 'none';
    document.getElementById('keyword').value = '';
}

// 加载任务列表
async function loadTasks() {
    try {
        const response = await fetch('/api/tasks');
        const result = await response.json();

        if (result.success) {
            renderTasks(result.data);

            // 自动选择第一个任务
            if (result.data && result.data.length > 0 && !currentTaskId) {
                const firstTask = result.data[0];
                selectTask(firstTask.id, firstTask.status);
            }
        }
    } catch (error) {
        console.error('加载任务失败:', error);
    }
}

// 渲染任务列表
function renderTasks(tasks) {
    const container = document.getElementById('taskList');
    allTasks = tasks; // 保存所有任务用于搜索

    if (!tasks || tasks.length === 0) {
        container.innerHTML = '<p style="color:#999;text-align:center;padding:20px;">暂无任务</p>';
        return;
    }

    // 按时间倒序排列
    tasks.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

    // 搜索过滤
    let filteredTasks = tasks;
    if (taskSearchKeyword) {
        filteredTasks = tasks.filter(task =>
            task.keyword.toLowerCase().includes(taskSearchKeyword)
        );
    }

    if (filteredTasks.length === 0) {
        container.innerHTML = '<p style="color:#999;text-align:center;padding:20px;">未找到匹配的任务</p>';
        return;
    }

    container.innerHTML = filteredTasks.map(task => `
        <div class="task-card ${task.status} ${currentTaskId === task.id ? 'active' : ''}"
             onclick="selectTask(${task.id}, '${task.status}')">
            <div class="task-title">${escapeHtml(task.keyword)}</div>
            <div class="task-meta">
                <span>${task.comments_per_work || 0}评/作品</span>
                <span class="task-status ${task.status}">${getStatusText(task.status)}</span>
            </div>
            <div class="task-actions" onclick="event.stopPropagation()">
                <span class="task-created">${formatDateTime(task.created_at)}</span>
                <button class="btn-delete" onclick="deleteTask(${task.id}, '${escapeHtml(task.keyword)}')">删除</button>
            </div>
        </div>
    `).join('');
}

// 格式化日期时间
function formatDateTime(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    return `${month}-${day} ${hours}:${minutes}`;
}

// 选择任务
function selectTask(taskId, status) {
    currentTaskId = taskId;

    // 更新选中状态
    document.querySelectorAll('.task-card').forEach(card => card.classList.remove('active'));
    if (event && event.currentTarget) {
        event.currentTarget.classList.add('active');
    } else {
        // 自动选择时，通过taskId找到对应的卡片
        const cards = document.querySelectorAll('.task-card');
        cards.forEach(card => {
            if (card.getAttribute('onclick').includes(`selectTask(${taskId}`)) {
                card.classList.add('active');
            }
        });
    }

    // 根据状态显示不同内容
    if (status === 'pending') {
        startTask(taskId);
    } else if (status === 'failed') {
        // 失败任务不自动重新开始，显示失败提示
        showFailedMessage(taskId);
    } else if (status === 'running' || status === 'analyzing' || status === 'generating') {
        viewProgress(taskId);
    } else if (status === 'completed') {
        viewResults(taskId);
    }
}

// 显示失败任务提示
function showFailedMessage(taskId) {
    document.getElementById('createTaskSection').style.display = 'none';
    document.getElementById('taskProgressSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'block';

    // 清空结果显示区域，显示失败提示
    const resultsSection = document.getElementById('resultsSection');
    const statsCards = resultsSection.querySelector('.stats-cards');
    const wordcloudContainer = resultsSection.querySelector('.wordcloud-container');
    const freqTableContainer = document.getElementById('freqTableContainer');
    const commentsSection = resultsSection.querySelector('.comments-section');

    // 隐藏所有内容
    if (statsCards) statsCards.style.display = 'none';
    if (wordcloudContainer) wordcloudContainer.style.display = 'none';
    if (freqTableContainer) freqTableContainer.style.display = 'none';
    if (commentsSection) commentsSection.style.display = 'none';

    // 显示失败提示
    let failMsg = document.getElementById('failMessage');
    if (!failMsg) {
        failMsg = document.createElement('div');
        failMsg.id = 'failMessage';
        failMsg.className = 'fail-message';
        failMsg.innerHTML = `
            <div class="fail-icon">❌</div>
            <div class="fail-text">任务执行失败</div>
            <div class="fail-desc">该任务爬取结果为空，可能是关键词没有相关内容或Cookie已失效</div>
            <button class="btn btn-retry-large" onclick="retryTask(${taskId})">重新开始</button>
        `;
        resultsSection.insertBefore(failMsg, resultsSection.firstChild.nextSibling);
    } else {
        failMsg.innerHTML = `
            <div class="fail-icon">❌</div>
            <div class="fail-text">任务执行失败</div>
            <div class="fail-desc">该任务爬取结果为空，可能是关键词没有相关内容或Cookie已失效</div>
            <button class="btn btn-retry-large" onclick="retryTask(${taskId})">重新开始</button>
        `;
        failMsg.style.display = 'block';
    }
}

// 显示空数据提示（任务完成但无评论）
function showEmptyMessage(taskId) {
    const resultsSection = document.getElementById('resultsSection');

    // 隐藏统计卡片和评论列表
    const statsCards = resultsSection.querySelector('.stats-cards');
    const wordcloudContainer = resultsSection.querySelector('.wordcloud-container');
    const freqTableContainer = document.getElementById('freqTableContainer');
    const commentsSection = resultsSection.querySelector('.comments-section');
    const exportButtons = resultsSection.querySelector('.export-buttons');

    if (statsCards) statsCards.style.display = 'none';
    if (wordcloudContainer) wordcloudContainer.style.display = 'none';
    if (freqTableContainer) freqTableContainer.style.display = 'none';
    if (commentsSection) commentsSection.style.display = 'none';
    if (exportButtons) exportButtons.style.display = 'none';

    // 显示空数据提示
    let emptyMsg = document.getElementById('emptyMessage');
    if (!emptyMsg) {
        emptyMsg = document.createElement('div');
        emptyMsg.id = 'emptyMessage';
        emptyMsg.className = 'empty-message';
        emptyMsg.innerHTML = `
            <div class="empty-icon">📭</div>
            <div class="empty-text">暂无评论数据</div>
            <div class="empty-desc">该关键词下的作品暂无评论，请尝试其他关键词</div>
        `;
        resultsSection.insertBefore(emptyMsg, resultsSection.firstChild.nextSibling);
    } else {
        emptyMsg.style.display = 'block';
    }
}

// 重新开始失败的任务
async function retryTask(taskId, keyword) {
    const confirmed = await showConfirm(`确定要重新开始任务 "${keyword || ''}" 吗？`);
    if (!confirmed) {
        return;
    }

    // 隐藏失败提示
    const failMsg = document.getElementById('failMessage');
    if (failMsg) failMsg.style.display = 'none';

    // 显示统计卡片
    const resultsSection = document.getElementById('resultsSection');
    const statsCards = resultsSection.querySelector('.stats-cards');
    if (statsCards) statsCards.style.display = 'grid';

    // 重新开始任务
    await startTask(taskId);
    loadTasks();
}

// 创建任务
async function handleCreateTask(e) {
    e.preventDefault();

    const keyword = document.getElementById('keyword').value.trim();
    const maxWorks = parseInt(document.getElementById('maxWorks').value) || 20;
    const commentsPerWork = parseInt(document.getElementById('commentsPerWork').value) || 10;

    if (!keyword) {
        showToast('请输入搜索关键词','error');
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
            showToast('创建任务失败: ' + createResult.error,'error');
            return;
        }

        const taskId = createResult.data.task_id;

        // 隐藏表单
        hideCreateForm();

        // 刷新任务列表并启动任务
        await loadTasks();
        await startTask(taskId);

    } catch (error) {
        console.error('创建任务失败:', error);
        showToast('创建任务失败','error');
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
        showToast('启动任务失败','error');
        
    }
}

// 查看进度
function viewProgress(taskId) {
    currentTaskId = taskId;

    document.getElementById('createTaskSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'none';
    document.getElementById('taskProgressSection').style.display = 'block';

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
        document.getElementById('progressStatus').textContent = '状态: ' + getStatusText(task.status);
        document.getElementById('progressCount').textContent = `${task.completed_works || 0}/${task.total_works || 0}`;
        document.getElementById('progressMessage').textContent = task.message || '处理中...';

        const total = task.total_works || task.max_works || 1;
        const current = task.completed_works || 0;
        const percentage = total > 0 ? (current / total * 100) : 0;
        document.getElementById('progressFill').style.width = percentage + '%';

        // 如果任务完成或失败，停止轮询
        if (task.status === 'completed') {
            clearInterval(progressInterval);
            loadTasks();
            viewResults(taskId);
        } else if (task.status === 'failed') {
            clearInterval(progressInterval);
            loadTasks();
            document.getElementById('progressMessage').textContent = '任务失败: ' + (task.message || '未知错误');
        }

    } catch (error) {
        console.error('获取进度失败:', error);
    }
}

// 查看结果
async function viewResults(taskId) {
    currentTaskId = taskId;

    document.getElementById('createTaskSection').style.display = 'none';
    document.getElementById('taskProgressSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'block';

    // 隐藏失败提示，显示正常内容
    const failMsg = document.getElementById('failMessage');
    if (failMsg) failMsg.style.display = 'none';

    const resultsSection = document.getElementById('resultsSection');
    const statsCards = resultsSection.querySelector('.stats-cards');
    const wordcloudContainer = resultsSection.querySelector('.wordcloud-container');
    const freqTableContainer = document.getElementById('freqTableContainer');
    const commentsSection = resultsSection.querySelector('.comments-section');

    if (statsCards) statsCards.style.display = 'grid';
    if (commentsSection) commentsSection.style.display = 'block';

    try {
        const response = await fetch(`/api/tasks/${taskId}/results`);
        const result = await response.json();

        if (!result.success) {
            showToast('获取结果失败: ' + (result.error || '未知错误'),'error');
            return;
        }

        const data = result.data;

        // 安全获取统计数据
        const stats = data.statistics || { total: 0, positive: 0, negative: 0, positive_rate: '0%' };

        // 更新统计
        document.getElementById('statTotal').textContent = stats.total;
        document.getElementById('statPositive').textContent = stats.positive;
        document.getElementById('statNegative').textContent = stats.negative;
        document.getElementById('statPositiveRate').textContent = stats.positive_rate;

        // 隐藏失败提示（如果存在）
        const failMsg = document.getElementById('failMessage');
        if (failMsg) failMsg.style.display = 'none';

        // 如果评论数为0，显示空数据提示
        if (stats.total === 0) {
            showEmptyMessage(taskId);
            return;
        }

        // 存储评论并渲染
        allComments = data.comments || [];
        renderComments();

        // 根据统计数据决定是否显示词云和词频表格
        const wordcloudContainer = document.querySelector('.wordcloud-container');
        const freqTableContainer = document.getElementById('freqTableContainer');
        const wordcloudData = data.wordcloud || { positive: [], negative: [] };
        const freqTableData = data.freq_table || { positive: [], negative: [] };

        if (stats.positive === 0 && stats.negative === 0) {
            // 没有好评和差评，隐藏词云和词频表格
            wordcloudContainer.style.display = 'none';
            if (freqTableContainer) freqTableContainer.style.display = 'none';
        } else {
            // 有数据，显示词云（只显示前100个词）
            wordcloudContainer.style.display = 'grid';
            renderWordcloud('positiveWordcloud', (wordcloudData.positive || []).slice(0, 100), '#28a745');
            renderWordcloud('negativeWordcloud', (wordcloudData.negative || []).slice(0, 100), '#dc3545');

            // 显示词频表格
            if (freqTableContainer) {
                freqTableContainer.style.display = 'grid';
                renderFreqTable('positiveFreqBody', freqTableData.positive || []);
                renderFreqTable('negativeFreqBody', freqTableData.negative || []);
            }
        }

    } catch (error) {
        console.error('获取结果失败:', error);
        showToast('获取结果失败','error');
    }
}

// 渲染词频表格
function renderFreqTable(tbodyId, data) {
    const tbody = document.getElementById(tbodyId);
    if (!tbody) return;

    if (!data || data.length === 0) {
        tbody.innerHTML = '<tr><td colspan="3" style="text-align:center;color:#999;">暂无数据</td></tr>';
        return;
    }

    tbody.innerHTML = data.map(item => `
        <tr>
            <td>${item.rank}</td>
            <td>${escapeHtml(item.word)}</td>
            <td>${item.count}</td>
        </tr>
    `).join('');
}

// 渲染评论
function renderComments() {
    const tbody = document.getElementById('commentsBody');

    let filtered = allComments;

    // 情感分类筛选
    if (currentFilter === '好评') {
        filtered = filtered.filter(c => c.sentiment === '好评');
    } else if (currentFilter === '差评') {
        filtered = filtered.filter(c => c.sentiment === '差评');
    }

    // 搜索过滤
    if (searchKeyword) {
        filtered = filtered.filter(c => {
            const content = (c.comment || c.content || '').toLowerCase();
            const keywords = (c.keywords || '').toLowerCase();
            return content.includes(searchKeyword) || keywords.includes(searchKeyword);
        });
    }

    // 更新筛选计数
    document.getElementById('filterCount').textContent = `共 ${filtered.length} 条`;

    if (filtered.length === 0) {
        tbody.innerHTML = '<tr><td colspan="3" style="text-align:center;color:#999;">暂无数据</td></tr>';
        document.getElementById('pagination').innerHTML = '';
        return;
    }

    // 计算分页
    const totalPages = Math.ceil(filtered.length / pageSize);
    if (currentPage > totalPages) {
        currentPage = totalPages;
    }
    const startIndex = (currentPage - 1) * pageSize;
    const endIndex = startIndex + pageSize;
    const pageData = filtered.slice(startIndex, endIndex);

    tbody.innerHTML = pageData.map(comment => `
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

    // 渲染分页
    renderPagination(totalPages);
}

// 渲染分页控件
function renderPagination(totalPages) {
    const pagination = document.getElementById('pagination');

    if (totalPages <= 1) {
        pagination.innerHTML = '';
        return;
    }

    let html = '';

    // 上一页
    html += `<button class="page-btn" onclick="goToPage(${currentPage - 1})" ${currentPage === 1 ? 'disabled' : ''}>上一页</button>`;

    // 页码
    const maxVisiblePages = 5;
    let startPage = Math.max(1, currentPage - Math.floor(maxVisiblePages / 2));
    let endPage = Math.min(totalPages, startPage + maxVisiblePages - 1);

    if (endPage - startPage < maxVisiblePages - 1) {
        startPage = Math.max(1, endPage - maxVisiblePages + 1);
    }

    if (startPage > 1) {
        html += `<button class="page-btn" onclick="goToPage(1)">1</button>`;
        if (startPage > 2) {
            html += `<span class="page-ellipsis">...</span>`;
        }
    }

    for (let i = startPage; i <= endPage; i++) {
        html += `<button class="page-btn ${i === currentPage ? 'active' : ''}" onclick="goToPage(${i})">${i}</button>`;
    }

    if (endPage < totalPages) {
        if (endPage < totalPages - 1) {
            html += `<span class="page-ellipsis">...</span>`;
        }
        html += `<button class="page-btn" onclick="goToPage(${totalPages})">${totalPages}</button>`;
    }

    // 下一页
    html += `<button class="page-btn" onclick="goToPage(${currentPage + 1})" ${currentPage === totalPages ? 'disabled' : ''}>下一页</button>`;

    pagination.innerHTML = html;
}

// 跳转到指定页
function goToPage(page) {
    currentPage = page;
    renderComments();
    // 滚动到评论区域
    document.querySelector('.comments-section').scrollIntoView({ behavior: 'smooth' });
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

// 删除任务
async function deleteTask(taskId, keyword) {
    const confirmed = await showConfirm(`确定删除任务"${keyword}"吗？\n此操作将删除该任务的所有数据，不可恢复。`);
    if (!confirmed) {
        return;
    }

    try {
        const response = await fetch(`/api/tasks/${taskId}`, {
            method: 'DELETE'
        });
        const result = await response.json();

        if (result.success) {
            // 如果删除的是当前任务，清除显示
            if (currentTaskId === taskId) {
                currentTaskId = null;
                document.getElementById('resultsSection').style.display = 'none';
                document.getElementById('taskProgressSection').style.display = 'none';
            }
            // 刷新任务列表
            loadTasks();
        } else {
            showToast('删除失败: ' + (result.error || '未知错误'),'error');
        }
    } catch (error) {
        console.error('删除任务失败:', error);
        showToast('删除失败','error');
    }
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

// ============ 大模型设置 ============
async function openSettingsModal() {
    const modal = document.getElementById('settingsModal');
    modal.style.display = 'flex';

    // 加载当前设置
    try {
        const response = await fetch('/api/llm-settings');
        const result = await response.json();
        if (result.success) {
            document.getElementById('apiBase').value = result.data.api_base || '';
            document.getElementById('apiKey').value = result.data.api_key || '';
            document.getElementById('modelName').value = result.data.model || '';
            document.getElementById('cookieInput').value = result.data.cookie || '';
            document.getElementById('enableSentiment').checked = result.data.enable_sentiment !== false;
        }
    } catch (error) {
        console.error('加载设置失败:', error);
    }
}

function closeSettingsModal() {
    document.getElementById('settingsModal').style.display = 'none';
}

// 显示Toast提示
function showToast(message, type = 'success') {
    let toast = document.getElementById('toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'toast';
        toast.className = 'toast';
        document.body.appendChild(toast);
    }

    toast.textContent = message;
    toast.className = 'toast ' + type;
    toast.classList.add('show');

    setTimeout(() => {
        toast.classList.remove('show');
    }, 2000);
}

// 显示确认对话框
function showConfirm(message) {
    return new Promise((resolve) => {
        // 创建遮罩层
        let overlay = document.getElementById('confirmOverlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.id = 'confirmOverlay';
            overlay.className = 'confirm-overlay';
            document.body.appendChild(overlay);
        }

        // 创建对话框
        let dialog = document.getElementById('confirmDialog');
        if (!dialog) {
            dialog = document.createElement('div');
            dialog.id = 'confirmDialog';
            dialog.className = 'confirm-dialog';
            dialog.innerHTML = `
                <div class="confirm-message" id="confirmMessage"></div>
                <div class="confirm-buttons">
                    <button class="btn btn-secondary" id="confirmCancel">取消</button>
                    <button class="btn btn-primary" id="confirmOk">确定</button>
                </div>
            `;
            document.body.appendChild(dialog);
        }

        document.getElementById('confirmMessage').textContent = message;
        overlay.style.display = 'block';
        dialog.style.display = 'block';

        const okBtn = document.getElementById('confirmOk');
        const cancelBtn = document.getElementById('confirmCancel');

        const cleanup = () => {
            overlay.style.display = 'none';
            dialog.style.display = 'none';
            okBtn.onclick = null;
            cancelBtn.onclick = null;
        };

        okBtn.onclick = () => {
            cleanup();
            resolve(true);
        };

        cancelBtn.onclick = () => {
            cleanup();
            resolve(false);
        };

        overlay.onclick = () => {
            cleanup();
            resolve(false);
        };
    });
}

async function saveSettings() {
    const apiBase = document.getElementById('apiBase').value.trim();
    const apiKey = document.getElementById('apiKey').value.trim();
    const model = document.getElementById('modelName').value.trim();
    const cookie = document.getElementById('cookieInput').value.trim();
    const enableSentiment = document.getElementById('enableSentiment').checked;

    if (!apiBase || !apiKey || !model) {
        showToast('大模型配置字段不能为空', 'error');
        return;
    }

    try {
        const response = await fetch('/api/llm-settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                api_base: apiBase,
                api_key: apiKey,
                model: model,
                cookie: cookie,
                enable_sentiment: enableSentiment
            })
        });
        const result = await response.json();

        if (result.success) {
            showToast('设置已保存', 'success');
            closeSettingsModal();
        } else {
            showToast('保存失败: ' + (result.error || '未知错误'), 'error');
        }
    } catch (error) {
        console.error('保存设置失败:', error);
        showToast('保存失败', 'error');
    }
}
