"""Excel导出模块"""
from typing import List, Dict, Any, Optional
import os
import json
import pandas as pd


class ExcelExporter:
    """Excel导出器"""

    # 列名映射
    COLUMN_MAPPING = {
        'comment': '评论原文',
        'keywords': '关键词',
        'sentiment': '分类',
        'work_title': '作品标题',
        'work_id': '作品ID'
    }

    # 完整导出的列名映射
    FULL_COLUMN_MAPPING = {
        'uuid': 'UUID',
        'search_keyword': '搜索内容',
        'xhs_work_id': '小红书笔记ID',
        'work_title': '笔记标题',
        'author': '作者昵称',
        'like_count': '点赞数',
        'content': '评论原文',
        'keywords': '提取的关键词',
        'sentiment': '情感分类'
    }

    def __init__(self):
        """初始化Excel导出器"""
        pass

    def export_to_excel(self, data: List[Dict[str, Any]], output_path: str,
                        sheet_name: str = '评论分析结果') -> str:
        """
        导出数据到Excel文件

        Args:
            data: 评论数据列表
            output_path: 输出文件路径
            sheet_name: 工作表名称

        Returns:
            输出文件路径
        """
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        # 准备DataFrame
        df = self._prepare_dataframe(data)

        # 导出到Excel
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)

            # 自动调整列宽
            worksheet = writer.sheets[sheet_name]
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).str.len().max(),
                    len(col)
                ) + 2
                # 设置列宽，中文字符需要更宽
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length * 2, 50)

        return output_path

    def _prepare_dataframe(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        准备DataFrame

        Args:
            data: 原始数据列表

        Returns:
            格式化的DataFrame
        """
        if not data:
            # 返回空DataFrame，带正确的列名
            return pd.DataFrame(columns=['评论原文', '关键词', '分类'])

        rows = []
        for item in data:
            row = {
                '评论原文': item.get('comment', item.get('content', '')),
                '关键词': self._format_keywords(item.get('keywords', '')),
                '分类': item.get('sentiment', '未分类')
            }

            # 可选列
            if 'work_title' in item:
                row['作品标题'] = item['work_title']
            if 'work_id' in item:
                row['作品ID'] = item['work_id']

            rows.append(row)

        df = pd.DataFrame(rows)

        # 确保列顺序正确
        columns = ['评论原文', '关键词', '分类']
        if '作品标题' in df.columns:
            columns.append('作品标题')
        if '作品ID' in df.columns:
            columns.append('作品ID')

        return df[columns]

    def _format_keywords(self, keywords: Any) -> str:
        """
        格式化关键词

        Args:
            keywords: 关键词（可能是列表、字符串或None）

        Returns:
            格式化后的关键词字符串
        """
        if not keywords:
            return ''

        if isinstance(keywords, list):
            return ','.join(str(k) for k in keywords if k)

        if isinstance(keywords, str):
            return keywords

        return str(keywords)

    def export_with_statistics(self, data: List[Dict[str, Any]],
                                output_path: str) -> str:
        """
        导出数据到Excel，包含统计信息

        Args:
            data: 评论数据列表
            output_path: 输出文件路径

        Returns:
            输出文件路径
        """
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        # 准备数据
        df = self._prepare_dataframe(data)

        # 计算统计信息
        # total_count = len(df)
        positive_count = len(df[df['分类'] == '好评'])
        negative_count = len(df[df['分类'] == '差评'])
        total_count = positive_count + negative_count
        unclassified_count = len(df[df['分类'] == '未分类'])

        stats_data = {
            '统计项': ['总评论数(不包括未分类)', '好评数', '差评数', '未分类数',
                      '好评率', '差评率'],
            '数值': [
                total_count,
                positive_count,
                negative_count,
                unclassified_count,
                f'{positive_count / total_count * 100:.1f}%' if total_count > 0 else '0%',
                f'{negative_count / total_count * 100:.1f}%' if total_count > 0 else '0%'
            ]
        }
        stats_df = pd.DataFrame(stats_data)

        # 导出到Excel
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='评论详情', index=False)
            stats_df.to_excel(writer, sheet_name='统计信息', index=False)

        return output_path

    def export_to_excel_full(self, data: List[Dict[str, Any]], output_path: str,
                             sheet_name: str = '评论分析结果') -> str:
        """
        导出完整数据到Excel文件（包含所有字段）

        Args:
            data: 完整评论数据列表
            output_path: 输出文件路��
            sheet_name: 工作表名称

        Returns:
            输出文件路径
        """
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        # 准备DataFrame
        df = self._prepare_full_dataframe(data)

        # 导出到Excel
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=sheet_name, index=False)

            # 自动调整列宽
            worksheet = writer.sheets[sheet_name]
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).str.len().max(),
                    len(str(col))
                ) + 2
                # 设置列宽，中文字符需要更宽
                col_letter = chr(65 + idx) if idx < 26 else chr(64 + idx // 26) + chr(65 + idx % 26)
                worksheet.column_dimensions[col_letter].width = min(max_length * 2, 60)

        return output_path

    def _prepare_full_dataframe(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        准备完整数据的DataFrame

        Args:
            data: 完整数据列表

        Returns:
            格式化的DataFrame
        """
        # 定义列顺序
        columns_order = ['uuid', 'search_keyword', 'xhs_work_id', 'work_title',
                        'author', 'like_count', 'content', 'keywords', 'sentiment']

        if not data:
            # 返回空DataFrame，带正确的列名
            return pd.DataFrame(columns=[self.FULL_COLUMN_MAPPING.get(c, c) for c in columns_order])

        rows = []
        for item in data:
            row = {
                'UUID': item.get('uuid', ''),
                '搜索内容': item.get('search_keyword', ''),
                '小红书笔记ID': item.get('xhs_work_id', ''),
                '笔记标题': item.get('work_title', ''),
                '作者昵称': item.get('author', ''),
                '点赞数': item.get('like_count', 0),
                '评论原文': item.get('content', ''),
                '提取的关键词': self._format_keywords(item.get('keywords', '')),
                '情感分类': item.get('sentiment', '未分类')
            }
            rows.append(row)

        df = pd.DataFrame(rows)

        # 确保列顺序正确
        column_names = ['UUID', '搜索内容', '小红书笔记ID', '笔记标题',
                       '作者昵称', '点赞数', '评论原文', '提取的关键词', '情感分类']
        return df[column_names]
