"""词云生成模块测试"""
import pytest
import os
import tempfile
from unittest.mock import patch, Mock
from services.wordcloud_generator import WordCloudGenerator


class TestWordCloudGenerator:
    """WordCloudGenerator类测试"""

    def test_init(self):
        """测试初始化"""
        generator = WordCloudGenerator()
        assert generator is not None
        assert generator.width == 800
        assert generator.height == 600

    def test_init_with_params(self):
        """测试带参数初始化"""
        generator = WordCloudGenerator(width=1000, height=800)
        assert generator.width == 1000
        assert generator.height == 800

    def test_generate_word_freq(self):
        """测试词频统计"""
        generator = WordCloudGenerator()

        classified_data = [
            {'comment': '这款面膜很温和', 'keywords': ['温和', '面膜'], 'sentiment': '好评'},
            {'comment': '保湿效果不错', 'keywords': ['保湿', '效果'], 'sentiment': '好评'},
            {'comment': '过敏了差评', 'keywords': ['过敏'], 'sentiment': '差评'},
            {'comment': '温和好用', 'keywords': ['温和', '好用'], 'sentiment': '好评'},
        ]

        positive_freq, negative_freq = generator.generate_word_freq(classified_data)

        assert '温和' in positive_freq
        assert positive_freq['温和'] == 2
        assert '过敏' in negative_freq
        assert negative_freq['过敏'] == 1

    def test_generate_word_freq_empty(self):
        """测试空数据词频统计"""
        generator = WordCloudGenerator()

        positive_freq, negative_freq = generator.generate_word_freq([])

        assert positive_freq == {}
        assert negative_freq == {}

    def test_generate_echarts_data(self):
        """测试ECharts数据生成"""
        generator = WordCloudGenerator()

        word_freq = {'温和': 5, '保湿': 3, '过敏': 2}

        echarts_data = generator.generate_echarts_data(word_freq)

        assert len(echarts_data) == 3
        assert {'name': '温和', 'value': 5} in echarts_data
        assert {'name': '保湿', 'value': 3} in echarts_data
        assert {'name': '过敏', 'value': 2} in echarts_data

    def test_generate_echarts_data_empty(self):
        """测试空数据ECharts生成"""
        generator = WordCloudGenerator()

        echarts_data = generator.generate_echarts_data({})

        assert echarts_data == []

    def test_generate_image(self):
        """测试图片生成"""
        generator = WordCloudGenerator()

        word_freq = {'温和': 5, '保湿': 3}

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'test_wordcloud.png')
            result = generator.generate_image(word_freq, output_path)

            assert result == output_path
            # 验证文件已创建
            assert os.path.exists(output_path)

    def test_generate_both_images(self):
        """测试同时生成好坏评词云"""
        generator = WordCloudGenerator()

        positive_freq = {'温和': 5, '保湿': 3}
        negative_freq = {'过敏': 2, '刺激': 1}

        with tempfile.TemporaryDirectory() as tmpdir:
            positive_path = os.path.join(tmpdir, 'positive.png')
            negative_path = os.path.join(tmpdir, 'negative.png')

            pos_result, neg_result = generator.generate_both_images(
                positive_freq, negative_freq,
                positive_path, negative_path
            )

            assert pos_result == positive_path
            assert neg_result == negative_path
            # 验证文件已创建
            assert os.path.exists(positive_path)
            assert os.path.exists(negative_path)
