# =============================================
# 配置文件 - XHS Pipeline
# ★ 所有关键参数都在这里改，不需要动其他文件
# =============================================
import socket as _socket
_orig_getaddrinfo = _socket.getaddrinfo
def _force_deepseek_ip(host, port, *args, **kwargs):
    if host == "api.deepseek.com":
        host = "60.164.2.217"   # curl 验证可通的 IP，如失效换另一个
    return _orig_getaddrinfo(host, port, *args, **kwargs)
_socket.getaddrinfo = _force_deepseek_ip

# ── DeepSeek API ──────────────────────────
DEEPSEEK_API_KEY  = "sk-"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL    = "deepseek-chat"   # deepseek-chat / deepseek-reasoner

# ── 小红书 ────────────────────────────────
XHS_BASE_URL = "https://www.xiaohongshu.com"

# ══════════════════════════════════════════
# 任务参数（每次改这里）
# ══════════════════════════════════════════
TASK = {
    # 女生成长 语义扩展关键词，覆盖热点但不局限于四个字
    "keywords": ["自我成长", "独立女性", "情绪管理", "女生心态", "自律打卡"],

    # 每个关键词最多采集多少篇
    "max_scrape": 1,

    # 所有关键词合并后，只改写点赞最高的前N篇
    "max_rewrite": 3,

    # 排序方式: 综合 / 最新 / 最热
    "sort": "最热",
}

# ══════════════════════════════════════════
# 爬虫参数
# ══════════════════════════════════════════
SCRAPER_CONFIG = {
    "headless": False,           # True=无头/服务器，False=有界面/本地调试
    "wait_timeout": 15,          # 页面加载超时(秒)
    "scroll_times": 3,           # 列表页向下滚动几屏（每屏约10条）
    "request_interval": (2, 4),  # 操作间随机延迟范围(秒)，太小容易封号
}

# ══════════════════════════════════════════
# AI 改写参数
# ══════════════════════════════════════════
PROCESSOR_CONFIG = {
    "tone":         "温柔治愈",   # 温柔治愈 / 活泼可爱 / 专业种草 / 闺蜜分享
    "expand_ratio": 1.5,          # 内容扩充倍率，1.5 = 扩充50%
    "add_emoji":    True,         # 是否在改写内容中加 emoji
}

# ══════════════════════════════════════════
# 网络代理（国内访问 DeepSeek API 不稳定时配置）
# ══════════════════════════════════════════
PROXY = {
    "enabled": False,          # 改为 True 开启代理
    "http":  "http://127.0.0.1:7890",   # 改成你的代理地址
    "https": "http://127.0.0.1:7890",
}

OUTPUT_CONFIG = {
    "output_dir": "output",
}

# ══════════════════════════════════════════
# 写作风格 SKILL（改写时注入给 DeepSeek）
# ══════════════════════════════════════════
SKILL_CONFIG = {
    # 指向 skills/ 目录下的 .md 文件，改文件即换风格，None = 不使用
    "skill_file": "skills/promt.md",
}
