"""
小红书爬虫模块 - 基于 DrissionPage
绕过反爬机制，采集笔记数据
"""
from __future__ import annotations  # 兼容 Python 3.8/3.9 的类型注解

import time
import random
import json
import re
from datetime import datetime
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))
from config import SCRAPER_CONFIG, XHS_BASE_URL

try:
    from DrissionPage import ChromiumPage, ChromiumOptions
    from DrissionPage.errors import ElementNotFoundError
except ImportError:
    raise ImportError("请先安装: pip install DrissionPage")


class XHSScraper:
    """
    小红书数据采集器
    
    特性:
    - 基于真实 Chromium 浏览器，绕过 JS 指纹检测
    - 支持登录态保持 (Cookie 复用)
    - 自动滚动加载更多内容
    - 随机延迟模拟人工操作
    """

    def __init__(self, headless: bool = None, cookies_path: str = None):
        self.headless = headless if headless is not None else SCRAPER_CONFIG["headless"]
        self.cookies_path = cookies_path or "xhs_cookies.json"
        self.page = None
        self.collected_ids = set()  # 去重用

    # ─────────────────────────────────────────
    # 浏览器初始化
    # ─────────────────────────────────────────

    def _init_browser(self):
        """初始化 Chromium 浏览器，配置反检测参数"""
        options = ChromiumOptions()

        if self.headless:
            options.headless()

        # 反检测：禁用 webdriver 特征
        options.set_argument("--disable-blink-features=AutomationControlled")
        options.set_argument("--no-sandbox")
        options.set_argument("--disable-dev-shm-usage")

        # PC UA，保证搜索列表正常加载
        options.set_user_agent(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )

        # 窗口大小
        options.set_argument("--window-size=1440,900")

        self.page = ChromiumPage(addr_or_opts=options)
        self._inject_stealth_js()
        print("✅ 浏览器初始化完成")

    def _inject_stealth_js(self):
        """注入反检测 JS，隐藏自动化特征"""
        stealth_js = """
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4,5]});
        Object.defineProperty(navigator, 'languages', {get: () => ['zh-CN', 'zh', 'en']});
        window.chrome = {runtime: {}};
        """
        self.page.run_js(stealth_js)

    def _random_sleep(self, min_sec: float = None, max_sec: float = None):
        """随机延迟，模拟人工操作节奏"""
        lo, hi = SCRAPER_CONFIG["request_interval"]
        time.sleep(random.uniform(min_sec or lo, max_sec or hi))

    # ─────────────────────────────────────────
    # Cookie 管理 (保持登录态)
    # ─────────────────────────────────────────

    def load_cookies(self) -> bool:
        """加载已保存的 Cookie（避免重复登录）"""
        if not Path(self.cookies_path).exists():
            return False
        try:
            with open(self.cookies_path, "r") as f:
                cookies = json.load(f)
            self.page.get(XHS_BASE_URL)
            for ck in cookies:
                self.page.set.cookies(ck)
            self.page.refresh()
            time.sleep(3)
            print(f"✅ Cookie 加载成功: {self.cookies_path}")
            return True
        except Exception as e:
            print(f"⚠️  Cookie 加载失败: {e}")
            return False

    def save_cookies(self):
        """保存当前 Cookie，下次直接复用"""
        cookies = self.page.cookies()
        with open(self.cookies_path, "w") as f:
            json.dump(cookies, f, ensure_ascii=False, indent=2)
        print(f"✅ Cookie 已保存: {self.cookies_path}")

    def wait_for_manual_login(self):
        """
        打开小红书，自动检测登录完成，无需手动按回车
        程序会每3秒检查一次是否已登录，登录成功自动继续
        """
        self.page.get(XHS_BASE_URL)
        print("\n" + "="*50)
        print("📱 请在打开的浏览器窗口中登录小红书")
        print("   扫码 或 账号密码 均可")
        print("   登录成功后程序自动继续，无需操作终端")
        print("="*50)

        # 每3秒检测一次，最多等5分钟
        for i in range(100):
            time.sleep(3)
            if self._is_logged_in():
                print("✅ 检测到登录成功，自动继续...")
                self.save_cookies()
                return
            if i % 5 == 0:
                print(f"   ⏳ 等待登录中... ({i*3}s)")

        print("⚠️  等待超时（5分钟），请重新运行程序")

    def _is_logged_in(self) -> bool:
        """检测当前页面是否处于登录状态"""
        try:
            current_url = self.page.url
            # 如果跳转到登录页，说明未登录
            if "signin" in current_url or "login" in current_url:
                return False
            # 找用户头像或个人信息入口，存在则已登录
            login_indicators = [
                "css:.user-avatar",
                "css:.avatar",
                "css:[class*='avatar']",
                "css:.user-info",
                "css:[data-type='user']",
            ]
            for sel in login_indicators:
                try:
                    el = self.page.ele(sel, timeout=1)
                    if el:
                        return True
                except Exception:
                    continue
            return False
        except Exception:
            return False

    def ensure_logged_in(self):
        """确保处于登录状态，否则引导手动登录"""
        self._init_browser()
        if not self.load_cookies():
            print("⚠️  未找到登录状态，需要手动登录")
            self.wait_for_manual_login()
        else:
            # 验证 Cookie 是否有效
            self.page.get(XHS_BASE_URL)
            time.sleep(3)
            if "login" in self.page.url:
                print("⚠️  Cookie 已失效，需要重新登录")
                self.wait_for_manual_login()

    # ─────────────────────────────────────────
    # 核心采集 - 搜索关键词
    # ─────────────────────────────────────────

    def search_notes(self, keyword: str, sort: str = "综合", limit: int = None) -> list[dict]:
        """
        搜索关键词，采集笔记列表

        Args:
            keyword: 搜索词，如 "护肤""穿搭"
            sort: 排序方式 - "综合" | "最新" | "最热"
            limit: 最多采集多少篇，None 则使用配置文件默认值

        Returns:
            笔记数据列表
        """
        print(f"\n🔍 开始搜索: [{keyword}] 排序: {sort}  上限: {limit}")
        notes = []

        try:
            search_url = f"https://www.xiaohongshu.com/search_result?keyword={keyword}&source=web_search_result_notes"
            self.page.get(search_url)
            self._random_sleep(3, 5)
            self._switch_sort(sort)

            # 滚动采集卡片，摘要文字直接从卡片提取，不进详情页
            notes = self._scroll_and_collect(keyword, limit=limit)

        except Exception as e:
            print(f"❌ 搜索失败 [{keyword}]: {e}")

        success = sum(1 for n in notes if n.get("content"))
        print(f"✅ [{keyword}] 采集完成：{len(notes)} 篇，有摘要 {success} 篇")
        return notes

    def _click_and_extract(self, note: dict) -> dict:
        """
        点击进入笔记详情页 → 提取正文/图片/标签 → 退回搜索结果页
        模拟真实用户行为，比直接跳URL更稳定
        """
        try:
            # 移动端 URL 格式，避免 PC 端"扫码查看"拦截
            mobile_url = note["url"].replace(
                "www.xiaohongshu.com/explore",
                "www.xiaohongshu.com/discovery/item"
            )
            self.page.get(mobile_url)
            self._random_sleep(3, 5)

            # ── 提取正文：用JS找页面中最大的文本块 ──────────────
            content = self._js_extract_content()
            if content:
                note["content"] = content
                print(f"      ✅ 正文 {len(content)} 字")
            else:
                print(f"      ⚠️  正文为空（可能需要登录或页面未渲染）")

            # ── 提取图片 ──────────────────────────────────────────
            note["images"] = self._js_extract_images()

            # ── 提取标签 ──────────────────────────────────────────
            note["tags"] = self._js_extract_tags()

            # ── 退回搜索结果页 ────────────────────────────────────
            self.page.back()
            self._random_sleep(2, 3)

        except Exception as e:
            print(f"      ❌ 提取失败: {e}")
            # 出错也尝试退回
            try:
                self.page.back()
                self._random_sleep(1, 2)
            except Exception:
                pass

        return note

    def _switch_sort(self, sort: str):
        """切换排序方式"""
        sort_map = {"综合": 0, "最新": 1, "最热": 2}
        idx = sort_map.get(sort, 0)
        try:
            tabs = self.page.eles("css:.filter-tab-item", timeout=5)
            if tabs and len(tabs) > idx:
                tabs[idx].click()
                self._random_sleep(1.5, 3)
        except Exception:
            pass  # 排序控件可能不存在，忽略

    def _scroll_and_collect(self, keyword: str, limit: int = None) -> list[dict]:
        """滚动页面并采集笔记卡片"""
        notes = []
        max_notes = limit or SCRAPER_CONFIG.get("max_notes", 50)
        scroll_times = SCRAPER_CONFIG["scroll_times"]

        for scroll_i in range(scroll_times):
            if len(notes) >= max_notes:
                break

            # 采集当前可见的笔记卡片
            batch = self._extract_note_cards(keyword)
            new_count = 0
            for note in batch:
                if note["id"] not in self.collected_ids:
                    self.collected_ids.add(note["id"])
                    notes.append(note)
                    new_count += 1

            print(f"   第 {scroll_i+1} 屏 | 新增 {new_count} 篇 | 累计 {len(notes)} 篇")

            # 向下滚动
            self.page.scroll.down(800)
            self._random_sleep(2, 4)

        return notes[:max_notes]

    def _extract_note_cards(self, keyword: str) -> list[dict]:
        """从当前页面提取笔记卡片数据"""
        notes = []

        # 小红书笔记卡片选择器（可能随版本变化需调整）
        card_selectors = [
            "css:.note-item",
            "css:.feeds-page .note-item",
            "css:[data-v-note-item]",
            "css:.search-result-list .note-item",
        ]

        cards = []
        for selector in card_selectors:
            try:
                cards = self.page.eles(selector, timeout=3)
                if cards:
                    break
            except Exception:
                continue

        for card in cards:
            try:
                note = self._parse_card(card, keyword)
                if note:
                    notes.append(note)
            except Exception:
                continue

        return notes

    def _parse_card(self, card, keyword: str) -> dict | None:
        """解析单个笔记卡片，提取结构化数据"""
        try:
            # 链接和 ID
            link_el = card.ele("css:a", timeout=1)
            href = link_el.attr("href") if link_el else ""
            note_id = self._extract_note_id(href)
            if not note_id:
                return None

            # 用 JS 把整张卡片的可见文字全部拿出来，去噪后当正文摘要
            card_text = ""
            try:
                card_text = card.run_js("return arguments[0].innerText", card.ele("css:*", timeout=1)) or ""
            except Exception:
                pass
            # 退路：用 DrissionPage 自带的 .text
            if not card_text:
                card_text = card.text or ""

            # 从全文中分离标题/作者/点赞 → 剩余部分是摘要
            lines = [l.strip() for l in card_text.splitlines() if l.strip()]

            title  = self._safe_text(card, ["css:.title", "css:span.title", "css:a span", "css:footer span"])
            author = self._safe_text(card, ["css:.author", "css:.nickname", "css:.user-name"])
            likes  = self._safe_text(card, ["css:.like-count", "css:.likes", "css:[class*='like']"])
            cover  = self._safe_attr(card, ["css:img.cover", "css:.cover img", "css:img"], "src")

            # 摘要：把卡片全文去掉标题/作者/点赞噪音后的部分
            noise = {title, author, likes}
            snippet_lines = [l for l in lines if l and l not in noise and len(l) > 3]
            # 过滤纯数字行（点赞数等）
            snippet_lines = [l for l in snippet_lines if not l.replace(",", "").replace(".", "").isdigit()]
            content = " ".join(snippet_lines[:8])  # 最多取8行拼成摘要

            return {
                "id": note_id,
                "keyword": keyword,
                "title": title,
                "author": author,
                "likes": self._parse_count(likes),
                "cover_url": cover,
                "url": f"https://www.xiaohongshu.com{href}" if href.startswith("/") else href,
                "collected_at": datetime.now().isoformat(),
                "content": content,   # 卡片摘要，够 DeepSeek 改写用
                "tags": [],
                "images": [],
                "comments_count": 0,
            }
        except Exception:
            return None

    # ─────────────────────────────────────────
    # 详情页采集
    # ─────────────────────────────────────────

    def get_note_detail(self, note: dict) -> dict:
        """
        访问笔记详情页，获取完整正文、标签、图片等

        Args:
            note: 笔记基础数据（含 url）

        Returns:
            补充完整内容后的笔记数据
        """
        try:
            self.page.get(note["url"])
            self._random_sleep(3, 5)

            # ── 第一层：JS 从页面状态数据直接提取 ──────────────────
            js_data = self._extract_via_js(note["id"])
            if js_data:
                note.update(js_data)
                print(f"      ✅ JS提取成功，正文: {len(note.get('content',''))} 字")
                return note

            # ── 第二层：多选择器逐一尝试 ────────────────────────────
            print(f"      ⚠️  JS提取失败，尝试CSS选择器...")
            time.sleep(3)

            content_selectors = [
                "css:#detail-desc",
                "css:.note-text",
                "css:[class*='content']",
                "css:[class*='desc']",
                "css:.note-content",
                "css:article",
            ]
            for sel in content_selectors:
                try:
                    el = self.page.ele(sel, timeout=2)
                    if el and len(el.text.strip()) > 10:
                        note["content"] = el.text.strip()
                        print(f"      ✅ 选择器命中: {sel}")
                        break
                except Exception:
                    continue

            img_selectors = ["css:.swiper-slide img", "css:[class*='slide'] img", "css:.image-view img"]
            for sel in img_selectors:
                try:
                    imgs = self.page.eles(sel, timeout=2)
                    if imgs:
                        note["images"] = [img.attr("src") for img in imgs if img.attr("src")]
                        break
                except Exception:
                    continue

            tag_selectors = ["css:.tag", "css:[class*='tag']", "css:a[href*='search']"]
            for sel in tag_selectors:
                try:
                    tags = self.page.eles(sel, timeout=2)
                    if tags:
                        note["tags"] = [t.text.strip().lstrip("#") for t in tags
                                        if t.text.strip() and len(t.text.strip()) < 20]
                        break
                except Exception:
                    continue

            # ── 第三层：仍然空 → dump HTML 供调试 ───────────────────
            if not note.get("content"):
                self._dump_page_html(note["id"])
                print(f"      ❌ 正文未取到 → 已保存 debug_{note['id']}.html")
                print(f"         用浏览器打开该文件，搜索笔记正文所在的 class 名，告诉我")

        except Exception as e:
            print(f"   ⚠️  详情采集失败 [{note.get('id', '?')}]: {e}")

        return note

    def collect_with_details(self, keyword: str, fetch_detail: bool = True) -> list[dict]:
        """
        一键完整采集：搜索列表 + 详情页正文

        Args:
            keyword: 搜索关键词
            fetch_detail: 是否进入详情页采集正文（更慢但数据更完整）
        """
        notes = self.search_notes(keyword)

        if fetch_detail and notes:
            print(f"\n📄 正在采集 {len(notes)} 篇笔记详情...")
            for i, note in enumerate(notes, 1):
                print(f"   [{i}/{len(notes)}] {note.get('title', '')[:30]}...")
                notes[i-1] = self.get_note_detail(note)
                self._random_sleep(2, 5)

        return notes

    # ─────────────────────────────────────────
    # 工具方法
    # ─────────────────────────────────────────

    def _js_extract_content(self) -> str:
        """
        用 JS 从详情页提取正文
        策略：找页面中字数最多的文本节点，即为正文
        """
        js = """
        (function() {
            // 优先找有意义的容器
            var selectors = [
                '#detail-desc',
                '[class*="desc"]',
                '[class*="content"]',
                '[class*="note-text"]',
                '[class*="body"]',
                'article'
            ];
            for (var i = 0; i < selectors.length; i++) {
                var el = document.querySelector(selectors[i]);
                if (el && el.innerText && el.innerText.trim().length > 20) {
                    return el.innerText.trim();
                }
            }
            // 兜底：找页面所有元素里文字最长的那个
            var all = document.querySelectorAll('div, p, span, section');
            var best = '', bestLen = 0;
            for (var j = 0; j < all.length; j++) {
                var t = all[j].innerText ? all[j].innerText.trim() : '';
                // 排除导航、评论区等噪音（子元素太多说明是容器）
                if (t.length > bestLen && all[j].children.length < 10) {
                    bestLen = t.length;
                    best = t;
                }
            }
            return bestLen > 20 ? best : '';
        })()
        """
        try:
            result = self.page.run_js(js)
            return (result or "").strip()
        except Exception:
            return ""

    def _js_extract_images(self) -> list:
        """用 JS 提取详情页所有图片 URL"""
        js = """
        (function() {
            var imgs = document.querySelectorAll('img');
            var urls = [];
            for (var i = 0; i < imgs.length; i++) {
                var src = imgs[i].src || imgs[i].dataset.src || '';
                // 过滤掉头像、icon等小图（URL中通常含avatar/icon关键字）
                if (src && !src.includes('avatar') && !src.includes('icon')
                    && src.startsWith('http')) {
                    urls.push(src);
                }
            }
            return urls;
        })()
        """
        try:
            return self.page.run_js(js) or []
        except Exception:
            return []

    def _js_extract_tags(self) -> list:
        """用 JS 提取话题标签"""
        js = """
        (function() {
            var tags = [];
            // 找所有含#号的链接或span
            var els = document.querySelectorAll('a, span');
            for (var i = 0; i < els.length; i++) {
                var t = els[i].innerText ? els[i].innerText.trim() : '';
                if (t.startsWith('#') && t.length > 1 && t.length < 30) {
                    tags.push(t.replace('#', ''));
                }
            }
            return [...new Set(tags)];  // 去重
        })()
        """
        try:
            return self.page.run_js(js) or []
        except Exception:
            return []

    def _safe_text(self, parent, selectors: list, default: str = "") -> str:
        """尝试多个选择器提取文字"""
        for sel in selectors:
            try:
                el = parent.ele(sel, timeout=1)
                if el and el.text.strip():
                    return el.text.strip()
            except Exception:
                continue
        return default

    def _safe_attr(self, parent, selectors: list, attr: str, default: str = "") -> str:
        """尝试多个选择器提取属性"""
        for sel in selectors:
            try:
                el = parent.ele(sel, timeout=1)
                if el and el.attr(attr):
                    return el.attr(attr)
            except Exception:
                continue
        return default

    def _extract_note_id(self, href: str) -> str:
        """从链接中提取笔记 ID"""
        if not href:
            return ""
        patterns = [
            r"/explore/([a-f0-9]{24})",
            r"/discovery/item/([a-f0-9]{24})",
            r"noteId=([a-f0-9]{24})",
            r"/([a-f0-9]{24})$",
        ]
        for pattern in patterns:
            m = re.search(pattern, href)
            if m:
                return m.group(1)
        return ""

    def _parse_count(self, text: str) -> int:
        """把 '1.2万' '3k' 等转为整数"""
        if not text:
            return 0
        text = text.strip().replace(",", "")
        try:
            if "万" in text:
                return int(float(text.replace("万", "")) * 10000)
            if "k" in text.lower():
                return int(float(text.lower().replace("k", "")) * 1000)
            return int(re.sub(r"[^\d]", "", text) or 0)
        except Exception:
            return 0

    def close(self):
        """关闭浏览器"""
        if self.page:
            self.page.quit()
            print("🔒 浏览器已关闭")
