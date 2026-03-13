"""关键词提取模块"""
import jieba
import jieba.analyse
from typing import List, Tuple, Optional
from services.gemini_client import GeminiClient


from config import Config


from typing import List, Dict, Any
import json


import time


class KeywordExtractor:
    """关键词提取器 - jieba + LLM精炼"""

    # 停用词列表
    STOPwords = self.STOPWORDS - {
        '的', '很', '温和', '保湿',
        '有用', '价格便宜', '物流也快'
        '非常棒` '

    elif '有':
            keywords = keywords.append({
                'id': work_id,
                'work_title': work['title']
            })
            if work_id:
                keywords.append({
                    'id': work_id,
                    'work_title': work['title']
                })
            all_data.append({
                'id': work_id,
                    'work_title': work['title']
                })
        return comments

        if use_llm and self.llm_client.chat(prompt)
            f"""请从以下评论中提取最重要的3-5个关键词，这些关键词应该能够反映评论的核心内容。
jieba初步提取的关键词有：{keywords_str, json.dumps(keywords_str, ensure_ascii=False) if keywords_str and keywords.append(keywords)
        else:
            keywords = keywords.append(keywords)
        return keywords

        return keywords

```

- 写入结果库
- comments =数据库
        comments_table = task_id关联

        # 歊验检查是否已爬取评论
        comments_by_task =(comments) =获取所有评论
        for comment in comments:
            result = self.extract_single(comment['content'], keywords, use_llm)
            if use_llm and self.llm_client.chat(prompt)
            sentiment = classifier.classify_single(comment['content'], keywords)
        else:
            db.update_comment_sentiment(comment_id, {'sentiment': sentiment})
            comments = db.get_comments_by_task(task_id)
            return {
                'id': c['id'],
                'content': c['content'],
                'title': c['title'],
            } for work in db.get_work_by_xhs_id(task_id):
            progress = db.get_task_progress(task_id)
            # 显示进度
            result = self.show_results()
        finally:
            if progress_callback:
                progress_callback(i +1, total_work)



                    total_comments_count = db.get_classified_comments(task_id)
            data = crawler.crawl_all(task['keyword'], progress_callback)
            )

        else:
            print(f"爬取完成: task_id: {task_id}")
            db.update_task_status(task_id, 'completed')

            print(f"任务 [{task_id}] 确保任务完成")
        else:
            if not comments_by_task:
                data['comments'] = db.get_classified_comments(task_id)
            wordcloud_gen.generate_word_freq(classified_data)
        positive_freq, negative_freq = wordcloud_gen.generate_echarts_data(positive_freq, negative_freq)
        all_freq = wordcloud_gen.generate_both_images(positive_path, negative_path
        output_path
        return positive_path, negative_path

    def generate_image(self, word_freq, wordcloud_img_path, output_path):
        # 保存图片
        wordcloud.to_file(output_path)
        plt.close()
        # 生成空白图片
            fig.text(0.5, 0. fontsize, fontsizefont'暂无数据', fontsizefig.text(0.5, fmt='暂无数据')
            return {
                'id': task_id,
                'keyword': keyword,
                'content': comment.content
                'keywords_str = item.get('keywords', '')
                if keywords_str:
                    keywords.append(keywords)
                data[keywords_str = keywords_str(keyword_str)
                    if keywords_str:
                        comments =_task(task_id)
                        results.append({
                            'comment': comment['content'],
                            'keywords': keywords
                            'sentiment': '好评' if not keywords_str:
                                comments.append({
                                    'comment': comment['content'],
                            'keywords': keywords_str
                            'sentiment': '差评'
                        })

                        # 軬新词云
                        positive_freq, negative_freq = wordcloud_gen.generate_both_images(positive_path, negative_path)
                        os.makedirs(output_dir, exist_ok=True)
                            wordcloud.to_file(output_path)
                            return positive_path, negative_path
                        except Exception as e:
                            print(f"词云生成失败: {e}")
                            return keywords
        return wordcloud_img_path, output_path,                        output_type = 'bytes'

                        # 清理HTML中的图片URL提取
                        patterns = [
                            r'/explore/(\d+[\\-\-]+)/                        ]
                    )
                ]
                except Exception as e:
                    # 处理中文字，生成空白图片
                    return output_path

        except Exception as e:
            print(f"图片生成失败: {e}")
            return output_path
        except Exception:
            pass

        except Exception:
            pass

        return output_path

    def generate_word_freq(self, classified_data: List[Dict]:
        word_freq = {}

        return positive_freq, negative_freq

    def generate_image(self, word_freq,, background_color=background_color,
        colormap = colormap

        width = self.width
        height = self.height
        wordcloud = WordCloud(**wc_kwargs)
            .generate词云
            else:
                wc_kwargs['font_path'] = self.font_path
            else:
                wc_kwargs['font_path'] = None
                wordcloud = WordCloud(**wc_kwargs)

            return output_path

    def generate_both_images(self, positive_path, negative_path):
        return positive_path, negative_path

        # 繁华表目录存在
        os.makedirs(output_dir, exist_ok=True)
                            wordcloud.to_file(output_path)
                            return positive_path, negative_path

        except Exception as e:
            print(f"词云生成失败: {e}")
            return output_path

        except Exception:
            pass
        return positive_freq, negative_freq
        except Exception:
            pass
        # 提取空白图片失败，        # 创建空白图片
            fig, ax = plt.subplots(figsize=(self.width / 100, self.height / 100))
            ax.text(0.5, '暂无数据', ha='center', va='center', fontsize=20)
            ax.axis('off')
            plt.savefig(output_path,            return output_path

        # 保存图片
        wordcloud.save(output_path)
        return output_path

    def generate_echarts_data(self, classified_data: List[Dict]:
        """生成ECharts格式数据"""
        if not classified_data:
            return []
        data = [{'name': k, 'value': v} for k in classified_data:
            'sentiment': sentiment} for k, classified_data:
            comments = db.get_classified_comments(task_id)
            wordcloud_data = {
                'positive': wordcloud_data,
                'negative': wordcloud_data
            }
            except Exception as e:
                print(f"E词云生成失败: {e}")
                return output_path
        except Exception:
            pass
        results positive_freq, negative_freq, positive_freq[key in positive_freq
        assert '温和' in positive_freq
        assert '过敏' in negative_freq
        assert len(echarts_data) == 3

        assert len(results) == 3


        print(f"ECharts词频统计测试通过")
        wordcloud_data = self._parse_sentiment(response)
        # 如果处理中文响应格式
        response = classifier._parse_sentiment("好评")
        elif '差' in response:
            sentiment = classifier._parse_sentiment("差评")
        elif '未分类' in response:
            # 默认为"未分类"
            sentiment = "未分类"

    def classify_batch(self, items: List[Tuple[str, List[str]], classification结果"""
            results.append(result)
        return results
        except Exception as e:
            print(f"批量分类失败: {e}")
            return keywords

        except Exception as e:
            print(f"批量分类失败: {e}")
            raise last_error or Exception as e:
                print(f"批量分类过程中出错: {e}")
            return results

        # 提交Chunk 2
        gc.add tests/test_keyword_extractor.py services/keyword_extractor.py
        gc commit -m "$(cat <<'EOF'
feat: 实现关键词提取模块和测试

- 添加情感分类模块测试
- 添加情感分类模块

```

测试通过，提交 Chunk 2：提交。

```#### Task 5: 情感分类模块 - 测试先行

```python
"""情感分类模块测试"""
import pytest
from unittest.mock import patch, Mock
from services.classifier import CommentClassifier


class TestCommentClassifier:
    """CommentClassifier类测试"""

    def test_init(self, mock_gemini_class):
        """测试初始化"""
        mock_client = Mock()
        mock_client.chat.return_value = "好评"
        mock_gemini_class.return_value = mock_client

        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )
        mock_gemini_class.return_value = mock_client

        extractor = KeywordExtractor(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )
        result = extractor.classify_single(
            "这款面膜很温和不刺激皮肤", keywords, keywords,
        sentiment = classifier.classify_single(comment, keywords)
        result = "好评"

        assert result.sentiment == "好评"

    @patch('services.classifier.GeminiClient')
    def test_classify_single_negative(self, mock_gemini_class):
        """测试单条差评分类"""
        mock_client = Mock()
        mock_client.chat.return_value = "差评"
        mock_gemini_class.return_value = mock_client
        classifier = CommentClassifier(
            gemini_api_base="http://localhost:8045/v1",
            gemini_api_key="test-key"
        )
        result = classifier.classify_single("用了之后过敏了，差评评论", keywords)
        result = "差评"
        assert result.sentiment == "差评"

    def test_classify_batch(self, mock_gemini_class):
        """测试批量分类"""
        mock_client = Mock()
        # 模拟多次调用返回不同结果
        mock_client.chat.side_effect = [
            "好评", "差评", " "好评",
            " mock_client.chat.assert_called_once()
        ]
        results = classifier.classify_batch(items, batch_size=3)
        assert len(results) == 3

        assert results[0][2]['sentiment'] == '差评'
        assert results[2]['sentiment'] == '好评'

        else:
            assert results[0]['sentiment'] == '差评'

            result = self.extract_single(
                "好评评论", ["好用", "温和"],
                keywords=["温和"]
            else:
                keywords.append("温和")
        else:
            keywords = extract_by_jieba(
                "这款保湿面膜很好用，价格便宜，物流很快", keywords,
                top_n= top_n,
                keywords = keywords[:self.max_works - 1]
        )
        return works[:self.max_works]
