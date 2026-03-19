"""词云生成模块"""
from typing import Dict, List
import os


class WordCloudGenerator:
    """词云生成器 - 支持ECharts和PNG图片"""

    def __init__(self, width: int = 800, height: int = 600,
                 font_path: str = None):
        """
        初始化词云生成器

        Args:
            width: 图片宽度
            height: 图片高度
            font_path: 中文字体路径（可选）
        """
        self.width = width
        self.height = height
        self.font_path = font_path

    def generate_word_freq(self, classified_data: List[Dict]) -> tuple:
        """
        根据分类数据生成词频统计

        Args:
            classified_data: 分类后的评论数据
                [{'keywords': [...], 'sentiment': '好评'}, ...]

        Returns:
            (positive_freq, negative_freq) 好评和差评的词频字��
        """
        positive_freq = {}
        negative_freq = {}

        for item in classified_data:
            sentiment = item.get('sentiment', '未分类')
            keywords = item.get('keywords', [])

            # 处理keywords可能是字符串的情况
            if isinstance(keywords, str):
                keywords = [k.strip() for k in keywords.split(',') if k.strip()]

            if sentiment == '好评':
                for keyword in keywords:
                    positive_freq[keyword] = positive_freq.get(keyword, 0) + 1
            elif sentiment == '差评':
                for keyword in keywords:
                    negative_freq[keyword] = negative_freq.get(keyword, 0) + 1

        return positive_freq, negative_freq

    def generate_echarts_data(self, word_freq: Dict[str, int], top_n: int = 50) -> List[Dict]:
        """
        生成ECharts词云格式数据

        Args:
            word_freq: 词频字典 {'word': count, ...}
            top_n: 只取前N个词，默认50

        Returns:
            ECharts格式数据 [{'name': 'word', 'value': count}, ...]
        """
        if not word_freq:
            return []

        sorted_words = sorted(word_freq.items(),
                              key=lambda x: x[1],
                              reverse=True)[:top_n]

        return [
            {'name': word, 'value': count}
            for word, count in sorted_words
        ]

    def generate_freq_table(self, word_freq: Dict[str, int], top_n: int = 100) -> List[Dict]:
        """
        生成词频表格数据

        Args:
            word_freq: 词频字典 {'word': count, ...}
            top_n: 只取前N个词，默认100

        Returns:
            表格格式数据 [{'rank': 1, 'word': 'xxx', 'count': 10}, ...]
        """
        if not word_freq:
            return []

        sorted_words = sorted(word_freq.items(),
                              key=lambda x: x[1],
                              reverse=True)[:top_n]

        return [
            {'rank': idx + 1, 'word': word, 'count': count}
            for idx, (word, count) in enumerate(sorted_words)
        ]

    def generate_image(self, word_freq: Dict[str, int], output_path: str,
                       background_color: str = 'white',
                       colormap: str = 'viridis') -> str:
        """
        生成词云图片

        Args:
            word_freq: 词频字典
            output_path: 输出文件路径
            background_color: 背景颜色
            colormap: 颜色映射

        Returns:
            输出文件路径
        """
        try:
            from wordcloud import WordCloud
            import matplotlib.pyplot as plt

            if not word_freq:
                # 生成空白图片
                fig, ax = plt.subplots(figsize=(self.width / 100, self.height / 100))
                ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=20)
                ax.axis('off')
                plt.savefig(output_path, bbox_inches='tight', dpi=100)
                plt.close()
                return output_path

            # 准备���云参数
            wc_kwargs = {
                'width': self.width,
                'height': self.height,
                'background_color': background_color,
                'colormap': colormap,
                'max_words': 200
            }

            # 添加中文字体支持
            if self.font_path and os.path.exists(self.font_path):
                wc_kwargs['font_path'] = self.font_path

            # 生成词云
            wordcloud = WordCloud(**wc_kwargs).generate_from_frequencies(word_freq)

            # 保存图片
            plt.figure(figsize=(self.width / 100, self.height / 100))
            plt.imshow(wordcloud, interpolation='bilinear')
            plt.axis('off')
            plt.savefig(output_path, bbox_inches='tight', dpi=100)
            plt.close()

            return output_path

        except ImportError:
            print("警告: wordcloud或matplotlib未安装，无法生成图片")
            return output_path
        except Exception as e:
            print(f"词云图片生成失败: {e}")
            return output_path

    def generate_both_images(self, positive_freq: Dict[str, int],
                             negative_freq: Dict[str, int],
                             positive_path: str, negative_path: str) -> tuple:
        """
        同时生成好评和差评词云图片

        Args:
            positive_freq: 好评词频
            negative_freq: 差评词频
            positive_path: 好评词云输出路径
            negative_path: 差评词云输出路径

        Returns:
            (positive_path, negative_path)
        """
        # 确保输出目录存在
        os.makedirs(os.path.dirname(positive_path) or '.', exist_ok=True)
        os.makedirs(os.path.dirname(negative_path) or '.', exist_ok=True)

        # 生成好评词云（绿色系）
        self.generate_image(
            positive_freq, positive_path,
            background_color='white',
            colormap='Greens'
        )

        # 生成差评词云（红色系）
        self.generate_image(
            negative_freq, negative_path,
            background_color='white',
            colormap='Reds'
        )

        return positive_path, negative_path
