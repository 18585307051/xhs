#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
完整链路测试脚本
测试从搜索内容输入到任务结束的全部流程
"""

import sys
import io
import time
import requests
import json

# 修复Windows控制台编码问题
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

BASE_URL = "http://localhost:5000"

def print_step(step, message):
    """打印步骤信息"""
    print(f"\n{'='*60}")
    print(f"[步骤 {step}] {message}")
    print('='*60)

def print_result(success, data=None):
    """打印结果"""
    if success:
        print("[OK] 成功")
    else:
        print("[FAIL] 失败")
    if data:
        print(f"数据: {json.dumps(data, ensure_ascii=False, indent=2)}")

def test_health():
    """测试服务器是否运行"""
    print_step(1, "检查服务器状态")
    try:
        response = requests.get(f"{BASE_URL}/api/tasks", timeout=5)
        if response.status_code == 200:
            print_result(True)
            return True
        else:
            print_result(False, {"status_code": response.status_code})
            return False
    except Exception as e:
        print_result(False, {"error": str(e)})
        return False

def test_create_task(keyword, max_works=10, comments_per_work=10):
    """创建任务"""
    print_step(2, f"创建任务 - 关键词: '{keyword}'")
    try:
        data = {
            "keyword": keyword,
            "max_works": max_works,
            "comments_per_work": comments_per_work
        }
        response = requests.post(f"{BASE_URL}/api/tasks", json=data, timeout=10)
        result = response.json()
        if result.get("success"):
            task_id = result["data"]["task_id"]
            print_result(True, {"task_id": task_id})
            return task_id
        else:
            print_result(False, result)
            return None
    except Exception as e:
        print_result(False, {"error": str(e)})
        return None

def test_start_task(task_id):
    """启动任务"""
    print_step(3, f"启动任务 ID: {task_id}")
    try:
        response = requests.post(f"{BASE_URL}/api/tasks/{task_id}/start", timeout=10)
        result = response.json()
        if result.get("success"):
            print_result(True)
            return True
        else:
            print_result(False, result)
            return False
    except Exception as e:
        print_result(False, {"error": str(e)})
        return False

def test_task_progress(task_id, max_wait=120):
    """监控任务进度"""
    print_step(4, f"监控任务进度 (最长等待 {max_wait} 秒)")

    start_time = time.time()
    last_status = None

    while time.time() - start_time < max_wait:
        try:
            response = requests.get(f"{BASE_URL}/api/tasks/{task_id}", timeout=10)
            result = response.json()

            if result.get("success"):
                task = result["data"]
                status = task["status"]

                # 只在状态变化时打印
                if status != last_status:
                    elapsed = int(time.time() - start_time)
                    print(f"  [{elapsed}s] 状态: {status} | 作品: {task['completed_works']}/{task['total_works']} | 评论: {task['comments_count']}")
                    last_status = status

                # 检查是否完成
                if status == "completed":
                    print_result(True, task)
                    return True, task
                elif status == "failed":
                    print_result(False, task)
                    return False, task

                time.sleep(2)
            else:
                print(f"  获取任务状态失败: {result}")
                time.sleep(2)

        except Exception as e:
            print(f"  请求错误: {e}")
            time.sleep(2)

    print_result(False, {"error": "超时"})
    return False, None

def test_task_result(task_id):
    """获取任务结果"""
    print_step(5, f"获取任务结果")
    try:
        # 获取结果 (正确的API端点)
        response = requests.get(f"{BASE_URL}/api/tasks/{task_id}/results", timeout=10)
        result = response.json()

        if result.get("success"):
            data = result["data"]
            comments = data.get("comments", [])
            stats = data.get("statistics", {})
            print(f"  获取到 {len(comments)} 条评论")
            print(f"  统计: 总数={stats.get('total',0)}, 好评={stats.get('positive',0)}, 差评={stats.get('negative',0)}")
            if comments:
                print(f"  示例评论: {comments[0]['content'][:30]}... 关键词: {comments[0].get('keywords','')}")
            print_result(True, {"comments_count": len(comments)})
            return True
        else:
            print_result(False, result)
            return False
    except Exception as e:
        print_result(False, {"error": str(e)})
        return False

def run_full_test(keyword):
    """运行完整测试"""
    print("\n" + "="*60)
    print(">>> 开始完整链路测试")
    print(f"    搜索关键词: {keyword}")
    print("="*60)

    # 1. 检查服务器
    if not test_health():
        print("\n[FAIL] 服务器未运行，请先启动: python app.py")
        return False

    # 2. 创建任务 (使用较小的数值加快测试)
    task_id = test_create_task(keyword, max_works=5, comments_per_work=10)
    if not task_id:
        print("\n[FAIL] 创建任务失败")
        return False

    # 3. 启动任务
    if not test_start_task(task_id):
        print("\n[FAIL] 启动任务失败")
        return False

    # 4. 监控进度 (增加等待时间，因为LLM分析需要时间)
    success, task = test_task_progress(task_id, max_wait=300)

    # 5. 获取结果 (无论成功失败都尝试获取)
    test_task_result(task_id)

    # 总结
    print("\n" + "="*60)
    if success:
        print("[OK] 完整链路测试通过!")
    else:
        print("[FAIL] 完整链路测试失败!")
        if task:
            print(f"    最终状态: {task.get('status')}")
            print(f"    作品数: {task.get('total_works')}")
            print(f"    评论数: {task.get('comments_count')}")
    print("="*60)

    return success

if __name__ == "__main__":
    # 使用命令行参数或默认关键词
    keyword = sys.argv[1] if len(sys.argv) > 1 else "新中国的希望"

    try:
        success = run_full_test(keyword)
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
        sys.exit(1)
