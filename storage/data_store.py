"""
数据存储模块
支持 JSON（原始数据）和 CSV（汇总表格）双格式保存
"""
from __future__ import annotations  # 兼容 Python 3.8/3.9 的类型注解

import json
import csv
import os
from datetime import datetime
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))
from config import OUTPUT_CONFIG


class DataStore:
    """数据持久化管理器"""

    def __init__(self, output_dir: str = None):
        self.output_dir = Path(output_dir or OUTPUT_CONFIG["output_dir"])
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _timestamp(self) -> str:
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    def save_raw(self, notes: list[dict], keyword: str) -> str:
        """保存原始采集数据为 JSON"""
        filename = f"xhs_{keyword}_{self._timestamp()}.json"
        filepath = self.output_dir / filename

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(notes, f, ensure_ascii=False, indent=2)

        print(f"💾 原始数据已保存: {filepath} ({len(notes)} 条)")
        return str(filepath)

    def save_csv(self, notes: list[dict], keyword: str) -> str:
        """保存汇总数据为 CSV（便于 Excel 查看）"""
        filename = f"xhs_{keyword}_{self._timestamp()}.csv"
        filepath = self.output_dir / filename

        if not notes:
            return ""

        # 展平嵌套数据
        flat_notes = []
        for note in notes:
            flat = {
                "ID": note.get("id", ""),
                "关键词": note.get("keyword", ""),
                "标题": note.get("title", ""),
                "作者": note.get("author", ""),
                "点赞数": note.get("likes", 0),
                "评论数": note.get("comments_count", 0),
                "正文摘要": note.get("content", "")[:200],
                "标签": " ".join(note.get("tags", [])),
                "链接": note.get("url", ""),
                "采集时间": note.get("collected_at", ""),
                # 分析结果
                "爆点评分": note.get("analysis", {}).get("viral_score", ""),
                "情绪标签": " ".join(note.get("analysis", {}).get("emotion_tags", [])),
                "核心价值": note.get("analysis", {}).get("core_value", ""),
                # 改写结果
                "改写标题": note.get("rewrite", {}).get("rewritten_title", ""),
                "改写正文": note.get("rewrite", {}).get("rewritten_content", "")[:200],
                "推荐标签": " ".join(note.get("rewrite", {}).get("rewritten_tags", [])),
            }
            flat_notes.append(flat)

        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=flat_notes[0].keys())
            writer.writeheader()
            writer.writerows(flat_notes)

        print(f"📊 CSV 已保存: {filepath}")
        return str(filepath)

    def save_topics(self, topics: list[dict], keyword: str) -> str:
        """保存 AI 生成的选题灵感"""
        filename = f"topics_{keyword}_{self._timestamp()}.json"
        filepath = self.output_dir / filename

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(topics, f, ensure_ascii=False, indent=2)

        print(f"💡 选题灵感已保存: {filepath} ({len(topics)} 个选题)")
        return str(filepath)

    def save_report(self, report: str, keyword: str) -> str:
        """保存趋势分析报告（Markdown）"""
        filename = f"report_{keyword}_{self._timestamp()}.md"
        filepath = self.output_dir / filename

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"# 小红书趋势分析报告 - {keyword}\n\n")
            f.write(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")
            f.write(report)

        print(f"📝 趋势报告已保存: {filepath}")
        return str(filepath)

    def save_rewrite_md(self, notes: list, keyword: str) -> str:
        """
        把改写结果单独保存为 .md 文件
        每篇一个区块，方便客户直接复制粘贴
        """
        rewrites = [n for n in notes if n.get("rewrite", {}).get("rewritten_content")]
        if not rewrites:
            print("⚠️  没有改写内容，跳过 md 保存")
            return ""

        filename = f"rewrite_{keyword}_{self._timestamp()}.md"
        filepath = self.output_dir / filename

        lines = [
            f"# 改写内容 · {keyword}",
            f"> 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}  |  共 {len(rewrites)} 篇\n",
        ]

        for i, note in enumerate(rewrites, 1):
            rw = note["rewrite"]
            lines += [
                "---",
                f"## 第 {i} 篇",
                f"**原标题：** {note.get('title', '')}  |  "
                f"👍 {note.get('likes', 0)}  |  "
                f"来源：[原文链接]({note.get('url', '')})\n",
                f"### {rw.get('rewritten_title', '（无标题）')}\n",
                rw.get("rewritten_content", ""),
                "\n" + " ".join(rw.get("rewritten_tags", [])),
                "",
            ]

        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        print(f"📝 改写 MD 已保存: {filepath}")
        return str(filepath)


        """加载最新的采集数据（避免重复爬取）"""
        files = sorted(
            self.output_dir.glob(f"xhs_{keyword}_*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True,
        )
        if not files:
            return []

        with open(files[0], "r", encoding="utf-8") as f:
            data = json.load(f)
        print(f"📂 加载缓存数据: {files[0]} ({len(data)} 条)")
        return data

    def print_summary(self, notes: list[dict]):
        """打印数据摘要到控制台"""
        if not notes:
            print("⚠️  暂无数据")
            return

        sorted_notes = sorted(notes, key=lambda x: x.get("likes", 0), reverse=True)
        print("\n" + "="*60)
        print(f"📊 数据摘要（共 {len(notes)} 篇）")
        print("="*60)
        print(f"平均点赞：{sum(n.get('likes',0) for n in notes) // len(notes)}")
        print(f"最高点赞：{sorted_notes[0].get('likes', 0)} —— {sorted_notes[0].get('title','')[:30]}")
        print("\nTOP 5 笔记：")
        for i, n in enumerate(sorted_notes[:5], 1):
            print(f"  {i}. [{n.get('likes',0):>6}👍] {n.get('title','')[:40]}")
        print("="*60)
