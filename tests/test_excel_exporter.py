"""Excel导出模块测试"""
import pytest
import os
import tempfile
import pandas as pd
from services.excel_exporter import ExcelExporter


class TestExcelExporter:
    """ExcelExporter类测试"""

    def test_init(self):
        """测试初始化"""
        exporter = ExcelExporter()
        assert exporter is not None

    def test_export_to_excel(self):
        """测试导出到Excel"""
        exporter = ExcelExporter()

        data = [
            {'comment': '这款��膜很温和', 'keywords': '温和,面膜', 'sentiment': '好评'},
            {'comment': '过敏了差评', 'keywords': '过敏', 'sentiment': '差评'},
            {'comment': '保湿效果不错', 'keywords': '保湿,效果', 'sentiment': '好评'},
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'test_export.xlsx')
            result = exporter.export_to_excel(data, output_path)

            assert result == output_path
            assert os.path.exists(output_path)

            # 验证Excel内容
            df = pd.read_excel(output_path)
            assert len(df) == 3
            assert '评论原文' in df.columns
            assert '关键词' in df.columns
            assert '分类' in df.columns

    def test_export_to_excel_empty(self):
        """测试空数据导出"""
        exporter = ExcelExporter()

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'test_empty.xlsx')
            result = exporter.export_to_excel([], output_path)

            assert result == output_path
            assert os.path.exists(output_path)

    def test_prepare_dataframe(self):
        """测试准备DataFrame"""
        exporter = ExcelExporter()

        data = [
            {'comment': '评论1', 'keywords': '关键词1', 'sentiment': '好评'},
            {'comment': '评论2', 'keywords': '关键词2', 'sentiment': '差评'},
        ]

        df = exporter._prepare_dataframe(data)

        assert len(df) == 2
        assert list(df.columns) == ['评论原文', '关键词', '分类']
        assert df.iloc[0]['评论原文'] == '评论1'
        assert df.iloc[0]['分类'] == '好评'

    def test_prepare_dataframe_with_missing_fields(self):
        """测试缺少字段的数据准备"""
        exporter = ExcelExporter()

        data = [
            {'comment': '评论1'},  # 缺少keywords和sentiment
            {'comment': '评论2', 'keywords': '关键词2'},  # 缺少sentiment
        ]

        df = exporter._prepare_dataframe(data)

        assert len(df) == 2
        assert df.iloc[0]['关键词'] == ''
        assert df.iloc[0]['分类'] == '未分类'
        assert df.iloc[1]['分类'] == '未分类'

    def test_format_keywords(self):
        """测试关键词格式化"""
        exporter = ExcelExporter()

        # 列表格式
        result1 = exporter._format_keywords(['温和', '保湿'])
        assert result1 == '温和,保湿'

        # 字符串格式
        result2 = exporter._format_keywords('温和,保湿')
        assert result2 == '温和,保湿'

        # 空值
        result3 = exporter._format_keywords(None)
        assert result3 == ''

        result4 = exporter._format_keywords([])
        assert result4 == ''
