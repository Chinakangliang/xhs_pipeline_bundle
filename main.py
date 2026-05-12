#!/usr/bin/env python3
from __future__ import annotations
"""
XHS Pipeline 主入口
─────────────────────────────────────────
直接运行:  python main.py
所有参数在 config.py 的 TASK 字典里改
─────────────────────────────────────────
"""

import sys
import json
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from config import TASK, OUTPUT_CONFIG
from scraper.xhs_scraper import XHSScraper
from processor.content_processor import DeepSeekProcessor
from storage.data_store import DataStore


def run():
    keywords   = TASK["keywords"]
    max_scrape = TASK["max_scrape"]
    max_rewrite= TASK["max_rewrite"]
    sort       = TASK["sort"]
    store      = DataStore(OUTPUT_CONFIG["output_dir"])

    print("🌸" * 20)
    print("  XHS Pipeline 启动")
    print(f"  话题方向: 女生成长  关键词: {keywords}")
    print(f"  每词采集: {max_scrape} 篇  最终改写热度 Top{max_rewrite}")
    print("🌸" * 20)

    scraper   = XHSScraper()
    processor = DeepSeekProcessor()
    all_notes = []   # 汇总所有关键词采集结果

    try:
        # ── Step 1: 登录 ──────────────────────────────────
        scraper.ensure_logged_in()

        # ── Step 2: 逐关键词采集，全部汇总 ───────────────
        for kw in keywords:
            print(f"\n{'='*55}")
            print(f"🔍  关键词: {kw}")
            print(f"{'='*55}")
            notes = scraper.search_notes(kw, sort=sort, limit=max_scrape)
            if notes:
                all_notes.extend(notes)
                store.save_raw(notes, kw)
            else:
                print(f"⚠️  [{kw}] 未采集到数据")

        if not all_notes:
            print("❌ 所有关键词均未采集到数据，退出")
            return

        # ── Step 3: 去重 + 按点赞排序，取热度 Top N ──────
        seen = set()
        unique = []
        for n in all_notes:
            if n["id"] not in seen:
                seen.add(n["id"])
                unique.append(n)

        unique.sort(key=lambda x: x.get("likes", 0), reverse=True)
        print(f"\n📊 全部去重后共 {len(unique)} 篇，按点赞排序取前 {max_rewrite} 篇改写")
        for i, n in enumerate(unique[:max_rewrite], 1):
            print(f"   Top{i}  👍{n.get('likes',0)}  {n.get('title','')[:40]}")

        # ── Step 4: 只改写有正文的 Top N ─────────────────
        has_content = [n for n in unique if n.get("content", "").strip()]
        to_rewrite  = has_content[:max_rewrite]

        if not to_rewrite:
            print("⚠️  Top 篇均无正文摘要，无法改写，已保存原始数据")
            store.save_csv(unique, "女生成长_汇总")
            return

        print(f"\n🤖  DeepSeek 改写 Top{len(to_rewrite)} 篇...")
        for i, note in enumerate(to_rewrite, 1):
            print(f"   [{i}/{len(to_rewrite)}] {note.get('title','')[:40]}...")
            note["rewrite"] = processor.rewrite_content(note)

        # ── Step 5: 保存 ──────────────────────────────────
        # 改写文章 → 单独 .md（方便复制粘贴）
        store.save_rewrite_md(to_rewrite, "女生成长")
        # 汇总数据 → csv + json（备查）
        store.save_csv(unique, "女生成长_汇总")
        store.save_raw(to_rewrite, "女生成长_改写")
        store.print_summary(unique)

        print(f"\n📂  输出目录: {OUTPUT_CONFIG['output_dir']}/")
        print(f"    rewrite_女生成长_*.md   ← 改写文章，直接复制粘贴 ✅")
        print(f"    xhs_女生成长_汇总_*.csv ← 全量数据备查")

    finally:
        scraper.close()


if __name__ == "__main__":
    run()

