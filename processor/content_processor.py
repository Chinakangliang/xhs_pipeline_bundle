"""
内容处理模块 - 基于 DeepSeek API
对采集的小红书内容进行改写、扩充、打标签
"""
from __future__ import annotations  # 兼容 Python 3.8/3.9 的类型注解

import json
import time
import requests
from typing import Optional
from pathlib import Path
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, PROCESSOR_CONFIG, PROXY, SKILL_CONFIG


class DeepSeekProcessor:
    """
    DeepSeek 内容处理器
    
    功能：
    - 分析笔记爆点/情绪点
    - 女性化口吻改写
    - 内容扩充
    - 自动生成标签
    - 提炼选题价值
    """

    def __init__(self):
        self.api_key = DEEPSEEK_API_KEY
        self.base_url = DEEPSEEK_BASE_URL
        self.model = DEEPSEEK_MODEL
        self.config = PROCESSOR_CONFIG
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    # ─────────────────────────────────────────
    # 核心 API 调用
    # ─────────────────────────────────────────

    def _call_api(self, system_prompt: str, user_prompt: str,
                  temperature: float = 0.7, json_mode: bool = False) -> str:
        """
        调用 DeepSeek API

        Args:
            system_prompt: 系统提示词（角色设定）
            user_prompt: 用户输入
            temperature: 创意度 0-1，越高越发散
            json_mode: 是否要求返回 JSON

        Returns:
            模型回复文字
        """
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": 1500,
        }

        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        proxies = {"http": PROXY["http"], "https": PROXY["https"]} if PROXY["enabled"] else None

        for attempt in range(3):
            try:
                resp = requests.post(
                    f"{self.base_url}/v1/chat/completions",
                    headers=self.headers,
                    json=payload,
                    timeout=120,
                    proxies=proxies,
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]
            except requests.exceptions.Timeout:
                print(f"   ⏳ 超时，第{attempt+1}次重试...")
                time.sleep(3 * (attempt + 1))
            except requests.exceptions.HTTPError as e:
                print(f"   ⚠️  API 错误 (第{attempt+1}次): {e}")
                time.sleep(2 ** attempt)
            except Exception as e:
                print(f"   ⚠️  调用失败 (第{attempt+1}次): {e}")
                time.sleep(2)

        return ""

    # ─────────────────────────────────────────
    # 功能1: 爆点分析
    # ─────────────────────────────────────────

    def analyze_viral_points(self, note: dict) -> dict:
        """
        分析笔记的情绪爆点、选题价值

        Returns:
            {
                "viral_score": 85,           # 爆点评分 0-100
                "emotion_tags": ["治愈","共鸣"],
                "core_value": "解决了xxx痛点",
                "hook": "吸引眼球的核心点",
                "improvement_tips": ["建议1", "建议2"],
            }
        """
        system = """你是一位顶级小红书运营专家，专精于分析内容爆点和情绪共鸣点。
请用 JSON 格式返回分析结果，不要有任何其他内容。"""

        user = f"""请分析这篇小红书笔记的爆点价值：

标题：{note.get('title', '无标题')}
点赞数：{note.get('likes', 0)}
正文：{note.get('content', '无正文')[:800]}
标签：{', '.join(note.get('tags', []))}

请返回 JSON 格式（必须严格遵守）：
{{
  "viral_score": <0-100的整数>,
  "emotion_tags": ["情绪标签1", "情绪标签2"],
  "core_value": "这篇内容的核心价值一句话",
  "hook": "最吸引眼球的点",
  "target_audience": "目标读者画像",
  "improvement_tips": ["可以改进的点1", "可以改进的点2"]
}}"""

        result_str = self._call_api(system, user, temperature=0.3, json_mode=True)
        try:
            return json.loads(result_str)
        except Exception:
            return {"viral_score": 0, "error": "解析失败", "raw": result_str}

    # ─────────────────────────────────────────
    # 功能2: 内容改写
    # ─────────────────────────────────────────

    def _load_skill(self) -> str:
        """读取 SKILL 风格指南文件，注入改写提示词"""
        skill_file = SKILL_CONFIG.get("skill_file")
        if not skill_file:
            return ""
        try:
            skill_path = Path(__file__).parent.parent / skill_file
            return skill_path.read_text(encoding="utf-8")
        except Exception as e:
            print(f"   ⚠️  SKILL 文件读取失败: {e}")
            return ""

    def rewrite_content(self, note: dict, style: str = None) -> dict:
        """
        对原始内容进行风格化改写

        Args:
            note: 原始笔记数据
            style: 改写风格，None 则使用配置文件默认值

        Returns:
            改写后的内容字典 {title, content, tags}
        """
        style     = style or self.config.get("tone", "温柔治愈")
        add_emoji = self.config.get("add_emoji", True)
        skill     = self._load_skill()

        skill_section = f"\n\n---\n## 你的写作风格指南（必须严格遵守）\n{skill}" if skill else ""

        system = f"""你是一位在小红书拥有百万粉丝的女性成长类博主，写作风格独特、有深度、有温度。{skill_section}"""

        emoji_instruction = "适当添加 emoji 表情增加亲和力" if add_emoji else "不使用 emoji"
        original_content = (note.get("content", "") or note.get("title", ""))[:500]

        user = f"""请改写以下内容：

【原标题】{note.get('title', '')}
【原正文】{original_content}
【原标签】{', '.join(note.get('tags', []))}

改写要求：
1. 风格：{style}，让人读起来像朋友倾诉，有温度有共鸣
2. 开头第一句要有吸引力，让人想继续读下去
3. 结尾加互动引导（如"你们有没有同感？""姐妹们扣1"）
4. {"适当加 emoji，让内容更生动" if add_emoji else "不用 emoji"}
5. 内容扩充约 {int(self.config.get('expand_ratio', 1.5) * 100 - 100)}%，增加细节和场景描写
6. 保持真实感，不要过于广告化

排版要求（用 Markdown 格式）：
- 正文每隔2-3段插入一个插图占位符，格式：`![配图](建议：xxx风格的图)`
- 段落之间空一行
- 重点句子用 **加粗** 标出
- 话题标签单独放在最后一行

请按以下格式输出（用---分隔）：
【新标题】
（标题）
---
【新正文】
（排版好的正文，含插图占位、加粗、段落空行）
---
【推荐标签】
（5-8个话题标签，带#号，空格分隔）"""

        result = self._call_api(system, user, temperature=0.8)
        return self._parse_rewrite_result(result, note)

    def _parse_rewrite_result(self, raw: str, original_note: dict) -> dict:
        """解析改写结果"""
        result = {
            "original_title": original_note.get("title", ""),
            "original_content": original_note.get("content", ""),
            "rewritten_title": "",
            "rewritten_content": "",
            "rewritten_tags": [],
            "raw_output": raw,
        }

        if not raw:
            return result

        parts = raw.split("---")
        for part in parts:
            part = part.strip()
            if "【新标题】" in part:
                title = part.replace("【新标题】", "").strip()
                result["rewritten_title"] = title
            elif "【新正文】" in part:
                content = part.replace("【新正文】", "").strip()
                result["rewritten_content"] = content
            elif "【推荐标签】" in part:
                tags_raw = part.replace("【推荐标签】", "").strip()
                tags = [t.strip() for t in tags_raw.split() if t.strip()]
                result["rewritten_tags"] = tags

        return result

    # ─────────────────────────────────────────
    # 功能3: 批量生成选题
    # ─────────────────────────────────────────

    def generate_topic_ideas(self, notes: list[dict], count: int = 10) -> list[dict]:
        """
        基于采集数据，生成新的选题灵感

        Args:
            notes: 采集的笔记列表
            count: 生成选题数量

        Returns:
            选题列表
        """
        # 提取高赞内容的标题和标签作为参考
        sorted_notes = sorted(notes, key=lambda x: x.get("likes", 0), reverse=True)
        top_titles = [n.get("title", "") for n in sorted_notes[:20] if n.get("title")]
        all_tags = []
        for n in sorted_notes[:30]:
            all_tags.extend(n.get("tags", []))
        top_tags = list(set(all_tags))[:20]

        keyword = notes[0].get("keyword", "该话题") if notes else "该话题"

        system = """你是一位顶级内容策略师，专精小红书爆款选题规律。
请用 JSON 格式返回，不要有任何其他内容。"""

        user = f"""基于以下 [{keyword}] 话题的热门笔记数据，生成 {count} 个爆款选题：

热门标题参考（按点赞排序）：
{chr(10).join(f"- {t}" for t in top_titles[:15])}

高频标签：{', '.join(top_tags[:15])}

请生成 {count} 个新选题，返回 JSON 格式：
{{
  "topics": [
    {{
      "title": "选题标题（直接可用的小红书标题）",
      "angle": "切入角度",
      "why_viral": "为什么会爆的原因",
      "content_outline": ["要点1", "要点2", "要点3"],
      "suggested_tags": ["标签1", "标签2", "标签3"]
    }}
  ]
}}"""

        result_str = self._call_api(system, user, temperature=0.85, json_mode=True)
        try:
            data = json.loads(result_str)
            return data.get("topics", [])
        except Exception:
            return []

    # ─────────────────────────────────────────
    # 功能4: 趋势洞察报告
    # ─────────────────────────────────────────

    def generate_trend_report(self, notes: list[dict]) -> str:
        """
        对采集数据进行综合趋势分析，输出洞察报告

        Returns:
            Markdown 格式的趋势报告
        """
        keyword = notes[0].get("keyword", "该话题") if notes else "未知话题"
        total = len(notes)
        avg_likes = sum(n.get("likes", 0) for n in notes) / max(total, 1)
        top3 = sorted(notes, key=lambda x: x.get("likes", 0), reverse=True)[:3]

        top3_info = "\n".join([
            f"  {i+1}. 《{n.get('title', '')}》 点赞:{n.get('likes', 0)}"
            for i, n in enumerate(top3)
        ])

        all_tags = []
        for n in notes:
            all_tags.extend(n.get("tags", []))
        from collections import Counter
        top_tags = Counter(all_tags).most_common(10)
        tags_info = ", ".join([f"{t}({c}次)" for t, c in top_tags])

        system = """你是一位数据驱动的内容分析师，擅长从小红书数据中挖掘趋势洞察。
请输出结构清晰、观点鲜明的分析报告，使用 Markdown 格式。"""

        user = f"""请对以下 [{keyword}] 话题的小红书数据进行深度趋势分析：

数据概况：
- 采集笔记数：{total} 篇
- 平均点赞数：{avg_likes:.0f}

TOP3 爆款笔记：
{top3_info}

高频标签 TOP10：
{tags_info}

请生成一份完整的趋势洞察报告，包含：
1. 核心趋势总结（3个核心发现）
2. 内容风格分析（什么类型内容最受欢迎）
3. 情绪关键词（用户最关注的情绪点）
4. 黄金发布时间建议
5. 3个可立即执行的内容建议

用 Markdown 格式，要有数据支撑，语言专业但不枯燥。"""

        return self._call_api(system, user, temperature=0.6)

    # ─────────────────────────────────────────
    # 批量处理入口
    # ─────────────────────────────────────────

    def process_notes(self, notes: list[dict],
                      do_analyze: bool = True,
                      do_rewrite: bool = True) -> list[dict]:
        """
        批量处理笔记

        Args:
            notes: 笔记列表
            do_analyze: 是否进行爆点分析
            do_rewrite: 是否进行内容改写

        Returns:
            处理后的笔记列表（原数据 + 新增分析/改写字段）
        """
        print(f"\n🤖 DeepSeek 开始处理 {len(notes)} 篇笔记...")
        results = []

        for i, note in enumerate(notes, 1):
            print(f"   [{i}/{len(notes)}] 处理: {note.get('title', '')[:30]}...")
            processed = dict(note)  # 复制原始数据

            if do_analyze and note.get("content"):
                print("     → 爆点分析...")
                processed["analysis"] = self.analyze_viral_points(note)
                time.sleep(0.5)

            if do_rewrite and (note.get("content") or note.get("title")):
                print("     → 内容改写...")
                processed["rewrite"] = self.rewrite_content(note)
                time.sleep(0.5)

            results.append(processed)

        print(f"✅ 处理完成！共 {len(results)} 篇")
        return results
