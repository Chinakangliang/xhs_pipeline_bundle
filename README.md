# 🌸 XHS Pipeline · 小红书内容采集与 AI 改写系统

> 基于 DrissionPage + DeepSeek API 的小红书全流程内容工作台  
> A full-pipeline AI content tool for Xiaohongshu (RED)

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)]()

---

## 我们在解决什么问题？

小红书内容运营的核心矛盾是：**平台每天产生海量热点内容，但人工从发现热点到产出一篇可发布的文章，往往需要数小时。**

具体痛点包括：

- 🔎 **热点发现难**：靠人工刷屏找热点，费时且容易遗漏，更难判断哪篇值得借鉴
- ✍️ **改写效率低**：照抄违规，手动改写耗时，风格也难以统一
- 🎨 **排版繁琐**：改完还要手动加排版、想配图、打标签，链路过长
- 🔁 **难以复用**：每次都从零开始，运营经验无法沉淀成可复用的工作流

---

## 我们做了什么？

**XHS Pipeline** 是一套面向小红书内容运营的自动化工作台，将上述四个环节全部打通：

```
关键词扩展采集  →  热度筛选排序  →  AI 风格化改写  →  排版输出可发布文章
```

### 具体实现

**1. 不靠精确匹配，靠语义扩展找热点**

传统做法是直接搜索"女生成长"四个字，会错失大量相关热点。  
我们将一个话题方向拆解为多个语义相关关键词（如：自我成长、独立女性、情绪管理、女生心态、自律打卡），多路并发采集后去重合并，覆盖面更广、热点更全。

**2. 只改写最有价值的内容**

采集结果按点赞数排序，从所有关键词的结果中取热度 Top N，而不是随机改写。  
保证每次输出的都是当下最有传播势能的选题。

**3. 风格可控的 AI 改写**

引入 **SKILL 风格指南**机制——将博主的思维架构、表达方式、写作模式、遣词造句提炼成一份 Markdown 文件，每次改写时注入给 DeepSeek，确保 AI 输出始终符合账号人设，不是通用模板。

内置风格：**「内求定力 · 长期主义女性成长」**
- 温润克制，不贩卖焦虑
- 深度共鸣，描述孤独与挣扎
- 理性叙事，引入心理学视角
- 结尾提供仪式感建议

**4. 输出即可发布**

改写结果直接生成 `.md` 文件，包含：
- 段落排版与空行
- 重点句子加粗
- 图片占位符（`![配图](建议风格)`）
- 话题标签

打开文件，复制，发布。无需二次加工。

---

## 达到了什么效果？

| 环节 | 人工耗时 | 使用本工具 |
|------|----------|-----------|
| 热点发现与筛选 | 1~2 小时 | 自动完成 |
| 选出值得改写的内容 | 30 分钟 | 按热度自动排序 |
| 改写一篇文章 | 30~60 分钟 | 约 30 秒 |
| 排版 + 配图方案 | 20 分钟 | 随改写同步输出 |
| **合计** | **2~4 小时/篇** | **全流程 10~20 分钟** |

> 效率提升约 **10 倍**，且风格一致性由 SKILL 文件保证，不依赖个人发挥。

---

## 功能一览

| 功能 | 说明 |
|------|------|
| 多关键词语义扩展采集 | 一次运行覆盖多个相关词，结果合并去重 |
| 热度排序 Top N 筛选 | 按点赞数排序，只对最热内容投入改写资源 |
| SKILL 风格指南注入 | 将博主人设文件注入 AI，风格稳定可复现 |
| Markdown 排版输出 | 段落 / 加粗 / 图片占位 / 标签，开箱即发 |
| Cookie 持久登录 | 首次扫码后自动保存，后续无感运行 |
| 多风格热切换 | `skills/` 目录下增加 `.md` 文件即换人设 |
| 原始数据备份 | 同步输出 `.json` / `.csv`，数据可追溯 |

---

## 技术说明

### 系统要求

- Python **3.8+**
- Google Chrome 浏览器
- DeepSeek API Key（[申请地址](https://platform.deepseek.com)）
- 小红书账号

### 项目结构

```
xhs_pipeline/
│
├── main.py                          # 主入口，直接运行
├── config.py                        # 所有配置（Key / 任务参数 / 风格路径）
├── requirements.txt                 # Python 依赖
│
├── scraper/
│   └── xhs_scraper.py              # 采集器：Cookie 管理、搜索、JS 内容提取
│
├── processor/
│   └── content_processor.py        # 处理器：SKILL 注入、AI 改写、选题分析
│
├── storage/
│   └── data_store.py               # 存储：.md / .csv / .json 输出管理
│
├── skills/
│   └── 内求定力_长期主义女性成长.md  # 风格指南（可新增多个）
│
└── output/                          # 输出目录（自动创建）
```

### 安装

```bash
git clone https://github.com/your-username/xhs_pipeline.git
cd xhs_pipeline
pip install -r requirements.txt
```

**离线迁移（新设备无网环境）：**

```bash
# 原设备打包
pip download -r requirements.txt -d packages

# 新设备安装
pip install --no-index --find-links packages -r requirements.txt
```

### 配置

打开 `config.py`，修改以下参数：

```python
# DeepSeek API Key
DEEPSEEK_API_KEY = "sk-你的key"

# 采集任务
TASK = {
    "keywords":    ["自我成长", "独立女性", "情绪管理"],  # 语义扩展关键词
    "max_scrape":  10,     # 每词采集上限（测试用 5，正式用 20~50）
    "max_rewrite": 3,      # 改写热度 Top N
    "sort":        "最热", # 综合 / 最新 / 最热
}

# 风格指南（改这一行换人设）
SKILL_CONFIG = {
    "skill_file": "skills/内求定力_长期主义女性成长.md",
}
```

### 运行

```bash
python main.py
```

> ⚠️ Windows 用户请在终端（CMD / PowerShell）运行，或按 **Ctrl+F5**。  
> 不要使用 VS Code 的 F5 调试模式，会导致浏览器无法弹出。

**首次运行：** Chrome 自动打开小红书 → 手动扫码登录 → 程序自动检测到登录状态继续执行 → Cookie 保存，后续无需重复登录。

### 输出文件

```
output/
├── rewrite_女生成长_20260512_1430.md    ← ✅ 改写文章，直接复制发布
├── xhs_女生成长_汇总_20260512_1430.csv  ← 全量采集数据（Excel 查看）
└── xhs_女生成长_改写_20260512_1430.json ← 完整数据备份
```

### 常见问题

| 问题 | 解决方法 |
|------|----------|
| 浏览器没弹出 | 用终端运行 `python main.py`，不要用 VS Code F5 |
| DeepSeek 连接失败 | `config.py` 已内置 IP 绑定，若仍失败去 [ipaddress.com](https://www.ipaddress.com) 查最新 IP 更新 |
| 采集内容为空 | 小红书 PC 端详情页有扫码拦截，当前从卡片摘要提取约 100~200 字，够 AI 改写使用 |
| Cookie 失效 | 删除根目录 `xhs_cookies.json` 重新运行即可 |
| 想换话题 / 风格 | 改 `config.py` 的 `keywords` 和 `skill_file` 两处，无需动代码 |

---
---

## What Problem Are We Solving?

Content operations on Xiaohongshu (RED) face a core contradiction: **the platform generates massive amounts of trending content daily, but manually going from "spotting a trend" to "publishing a polished article" takes hours.**

Key pain points:
- **Trend discovery is slow** — scrolling manually to find hot posts is time-consuming and inconsistent
- **Rewriting is inefficient** — copying is a violation, manual rewriting takes time, and style is hard to keep consistent
- **Formatting is tedious** — after rewriting, you still need to add layout, pick image concepts, add hashtags
- **Nothing compounds** — every campaign starts from scratch; experience doesn't accumulate into a reusable system

---

## What Did We Build?

**XHS Pipeline** is an automated content workstation that connects all four steps:

```
Semantic keyword scraping  →  Engagement ranking  →  AI-styled rewriting  →  Formatted, publishable Markdown
```

### Key Design Decisions

**Semantic expansion instead of exact-match keywords**  
Searching only "女生成长" misses a huge surface area. We break a topic direction into semantically related keywords (e.g. self-growth, independent women, emotional management), collect across all of them, deduplicate, and surface a broader set of trending content.

**Rewrite only what's worth rewriting**  
All results are ranked by likes. Only the top N posts across all keywords get AI-rewritten — ensuring every output is based on content with proven engagement.

**SKILL files for consistent brand voice**  
Instead of generic AI output, each rewrite is guided by a SKILL file — a Markdown document that encodes a blogger's thinking framework, expression style, writing patterns, and vocabulary. The active SKILL is injected into every DeepSeek call as a system prompt. Swapping personas is as simple as changing one line in `config.py`.

**Output ready to publish**  
Rewritten articles are saved as `.md` files with paragraph spacing, bold highlights, image placeholders, and hashtags already in place. Open → copy → post.

---

## Results

| Step | Manual time | With this tool |
|------|-------------|---------------|
| Trend discovery & filtering | 1–2 hours | Automated |
| Selecting what to rewrite | 30 min | Auto-ranked by likes |
| Rewriting one article | 30–60 min | ~30 seconds |
| Layout + image concepts | 20 min | Generated alongside rewrite |
| **Total** | **2–4 hours/article** | **10–20 min end-to-end** |

> Roughly **10× faster**, with style consistency enforced by the SKILL file rather than relying on individual effort.

---

## Technical Reference

### Installation

```bash
git clone https://github.com/your-username/xhs_pipeline.git
cd xhs_pipeline
pip install -r requirements.txt
python main.py
```

### Tech Stack

| Layer | Technology |
|-------|-----------|
| Browser automation | DrissionPage (Chromium-based, bypasses bot detection) |
| AI rewriting | DeepSeek API (`deepseek-chat` model) |
| Style control | Custom SKILL `.md` files injected as system prompts |
| Output | Local filesystem — `.md` / `.csv` / `.json` |

### License

MIT License — free to use, modify, and distribute.

### Disclaimer

For research and personal learning only. Please comply with Xiaohongshu's Terms of Service and all applicable laws. The authors are not responsible for any misuse.

---

> Built with ❤️ using [DrissionPage](https://github.com/g1879/DrissionPage) & [DeepSeek API](https://platform.deepseek.com)
