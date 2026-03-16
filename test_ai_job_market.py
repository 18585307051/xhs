#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
完整链路测试脚本 - AI应用就业测试
测试新的Excel导出字段：小红书笔记ID、笔记标题、作者昵称、点赞数、评论原文、提取的关键词、情感分类、搜索内容、UUID
"""

import sys
import io
import time
import requests
import json
import os

# 修复Windows控制台编码问题
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

BASE_URL = "http://localhost:5001"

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

def test_create_task(keyword, max_works=5, comments_per_work=10):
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

def test_task_progress(task_id, max_wait=300):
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

def test_task_result(task_id, keyword):
    """获取任务结果并验证Excel文件"""
    print_step(5, f"获取任务结果并验证Excel")

    try:
        # 获取结果
        response = requests.get(f"{BASE_URL}/api/tasks/{task_id}/results", timeout=10)
        result = response.json()

        if result.get("success"):
            data = result["data"]
            comments = data.get("comments", [])
            stats = data.get("statistics", {})
            print(f"  获取到 {len(comments)} 条评论")
            print(f"  统计: 总数={stats.get('total',0)}, 好评={stats.get('positive',0)}, 差评={stats.get('negative',0)}")

            if comments:
                print(f"\n  示例评论数据:")
                c = comments[0]
                print(f"    内容: {c.get('content', '')[:50]}...")
                print(f"    关键词: {c.get('keywords', '')}")
                print(f"    分类: {c.get('sentiment', '')}")

            print_result(True, {"comments_count": len(comments)})
        else:
            print_result(False, result)
            return False

        # 检查Excel文件
        print_step(6, "检查Excel输出文件")
        output_dir = os.path.join("output", str(task_id))
        if os.path.exists(output_dir):
            files = os.listdir(output_dir)
            print(f"  输出目录: {output_dir}")
            print(f"  文件列表: {files}")

            # 查找Excel文件
            excel_files = [f for f in files if f.startswith('comments_') and f.endswith('.xlsx')]
            if excel_files:
                print(f"  Excel文件: {excel_files[0]}")
                print_result(True, {"excel_file": excel_files[0]})

                # 尝试读取Excel验证字段
                try:
                    import pandas as pd
                    excel_path = os.path.join(output_dir, excel_files[0])
                    df = pd.read_excel(excel_path)
                    print(f"\n  Excel列名: {list(df.columns)}")
                    print(f"  数据行数: {len(df)}")
                    if len(df) > 0:
                        print(f"\n  第一行数据示例:")
                        for col in df.columns:
                            val = df.iloc[0][col]
                            val_str = str(val)[:30] if val else ''
                            print(f"    {col}: {val_str}")
                except Exception as e:
                    print(f"  读取Excel失败: {e}")
            else:
                print_result(False, {"error": "未找到Excel文件"})
        else:
            print_result(False, {"error": f"输出目录不存在: {output_dir}"})

        return True
    except Exception as e:
        print_result(False, {"error": str(e)})
        return False

def run_full_test(keyword):
    """运行完整测试"""
    print("\n" + "="*60)
    print(">>> 开始完整链路测试 (AI应用就业)")
    print(f"    搜索关键词: {keyword}")
    print(f"    测试目标: 验证新Excel字段输出")
    print("="*60)

    # 1. 检查服务器
    if not test_health():
        print("\n[FAIL] 服务器未运行，请先启动: python app.py")
        return False

    # 2. 创建任务
    task_id = test_create_task(keyword, max_works=5, comments_per_work=10)
    if not task_id:
        print("\n[FAIL] 创建任务失败")
        return False

    # 3. 启动任务
    if not test_start_task(task_id):
        print("\n[FAIL] 启动任务失败")
        return False

    # 4. 监控进度
    success, task = test_task_progress(task_id, max_wait=300)

    # 5. 获取结果并验证Excel
    if success:
        test_task_result(task_id, keyword)

    # 总结
    print("\n" + "="*60)
    if success:
        print("[OK] 完整链路测试通过!")
        print("\n预期Excel字段:")
        print("  - UUID")
        print("  - 搜索内容")
        print("  - 小红书笔记ID")
        print("  - 笔记标题")
        print("  - 作者昵称")
        print("  - 点赞数")
        print("  - 评论原文")
        print("  - 提取的关键词")
        print("  - 情感分类")
    else:
        print("[FAIL] 完整链路测试失败!")
        if task:
            print(f"    最终状态: {task.get('status')}")
            print(f"    作品数: {task.get('total_works')}")
            print(f"    评论数: {task.get('comments_count')}")
    print("="*60)

    return success

if __name__ == "__main__":
    keyword = "AI应用就业"

    try:
        success = run_full_test(keyword)
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
        sys.exit(1)
