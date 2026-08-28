"""
爬虫子进程 — 真人模式采集 TikTok 商品/视频数据。

使用 undetected-chromedriver 有头浏览器（真实窗口），
加载用户真实 Cookie，模拟真人滚动/等待行为，
从 DOM 提取视频卡片的真实数据（标题、作者、播放量等）。
"""
import json
import os
import random
import sys
import time

category = os.environ["PW_CATEGORY"]
max_pages = int(os.environ.get("PW_MAX_PAGES", "2"))
cookie_str = os.environ.get("PW_COOKIE", "")
user_agent = os.environ.get("PW_UA", "")


def log(msg):
    """安全输出日志到 stderr（UTF-8，避免 Windows GBK 编码崩溃）。"""
    try:
        sys.stderr.buffer.write((msg + "\n").encode("utf-8"))
        sys.stderr.buffer.flush()
    except Exception:
        pass


def human_delay(a=1.0, b=2.5):
    """模拟真人随机等待。"""
    time.sleep(random.uniform(a, b))


def main():
    import undetected_chromedriver as uc

    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--lang=en-GB")
    if user_agent:
        options.add_argument(f"--user-agent={user_agent}")

    # 真人模式：有头浏览器（显示真实窗口）
    driver = uc.Chrome(options=options, headless=False)
    driver.set_page_load_timeout(60)

    all_items = []
    seen_ids = set()

    try:
        # 先访问首页注入 Cookie（保持登录态）
        if cookie_str:
            try:
                driver.get("https://www.tiktok.com/")
                human_delay(3, 5)
                for pair in cookie_str.split(";"):
                    pair = pair.strip()
                    if "=" in pair:
                        n, v = pair.split("=", 1)
                        try:
                            driver.add_cookie({
                                "name": n.strip(),
                                "value": v.strip(),
                                "domain": ".tiktok.com",
                                "path": "/",
                            })
                        except Exception:
                            pass
                log(f"[真人] Cookie 注入完成 ({len(cookie_str)} 字符)")
            except Exception as e:
                log(f"[真人] Cookie 注入失败: {e}")

        for pn in range(max_pages):
            offset = pn * 20
            url = f"https://www.tiktok.com/search?q={category.replace(' ', '+')}&offset={offset}&region=GB"
            log(f"[真人] 第{pn+1}页: {url}")

            driver.get(url)
            human_delay(4, 7)  # 真人等待页面加载

            title = driver.title
            log(f"[真人] 页面标题: {title}")

            if "login" in title.lower():
                log("[真人] 检测到登录页，尝试注入 Cookie 后重试")
                if cookie_str:
                    try:
                        for pair in cookie_str.split(";"):
                            pair = pair.strip()
                            if "=" in pair:
                                n, v = pair.split("=", 1)
                                try:
                                    driver.add_cookie({"name": n.strip(), "value": v.strip(),
                                                       "domain": ".tiktok.com", "path": "/"})
                                except Exception:
                                    pass
                        driver.get(url)
                        human_delay(4, 6)
                        log(f"[真人] 重试后标题: {driver.title}")
                    except Exception as e:
                        log(f"[真人] 重试失败: {e}")

            # 模拟真人滚动（逐步下滑，带随机停顿）
            for _ in range(10):
                driver.execute_script(
                    "window.scrollBy(0, window.innerHeight * 0.6 + Math.random() * 200)"
                )
                human_delay(0.8, 1.8)

            # 从 DOM 提取视频卡片数据
            items = driver.execute_script("""
                const results = [];
                // 提取所有视频链接卡片
                const links = document.querySelectorAll('a[href*="/video/"]');
                links.forEach(a => {
                    const href = a.getAttribute('href') || '';
                    const idMatch = href.match(/video\\/(\\d+)/);
                    if (!idMatch) return;
                    // 向上找卡片容器
                    let card = a;
                    for (let i = 0; i < 5; i++) {
                        if (card.parentElement) card = card.parentElement;
                        else break;
                        if (card.textContent.length > 30) break;
                    }
                    const text = card.textContent || '';
                    // 作者从链接提取
                    const authorMatch = href.match(/@([A-Za-z0-9_.]+)/);
                    const author = authorMatch ? authorMatch[1] : '';
                    // 标题从 img alt 属性提取
                    const img = card.querySelector('img');
                    const alt = img ? (img.alt || img.getAttribute('alt') || '') : '';
                    let title = '';
                    if (alt) {
                        // 格式: "作者 使用 xxx 的声音创作的 标题 #话题"
                        title = alt.replace(/^\\S+\\s*使用.*?创作的\\s*/, '')
                                   .replace(/^@?[A-Za-z0-9_.]+\\s*使用.*?创作的\\s*/, '')
                                   .trim();
                    }
                    if (!title) {
                        // 兜底：从文本提取
                        const cleanText = text
                            .replace(/Top\\s*liked\\s*[\\d.]+[KMB]?/gi, '')
                            .replace(/^\\s*Top\\s*/i, '')
                            .replace(/^\\s*\\d+\\s*/g, '');
                        const tm = cleanText.match(/\\n\\s*([^\\n]{5,200}?)\\n/);
                        title = tm ? tm[1].trim() : '';
                    }
                    // 统计数字：TikTok 卡片(获赞最多排序)显示: Top liked徽标 + 点赞数 + 时间
                    const parse = s => {
                        if (!s) return 0;
                        s = s.toUpperCase().replace(/,/g, '').replace(/\\s/g, '');
                        let v = 0;
                        if (s.includes('B')) v = Math.round(parseFloat(s) * 1e9);
                        else if (s.includes('M')) v = Math.round(parseFloat(s) * 1e6);
                        else if (s.includes('K')) v = Math.round(parseFloat(s) * 1e3);
                        else v = parseInt(s) || 0;
                        // 合理性校验：TikTok 单条内容点赞/播放上限约 10 亿，超出视为解析错误
                        return v > 0 && v <= 2000000000 ? v : 0;
                    };
                    // 点赞数：Top liked 徽标后的第一个 K/M 数字；若无则取卡片第一个大数字（排除时间词）
                    let likeCount = 0;
                    const topLikedMatch = text.match(/Top\\s*liked\\s*([\\d.]+\\s*[KMB])/i);
                    if (topLikedMatch) {
                        likeCount = parse(topLikedMatch[1]);
                    } else {
                        // 排除 "X 天前/周前/小时前/月前/年前" 时间词后的数字序列
                        const clean = text.replace(/\\d+\\s*[天周小月年]前/g, '');
                        const first = clean.match(/([\\d.]+\\s*[KMB])/i);
                        if (first) likeCount = parse(first[1]);
                    }
                    const likeMatch = text.match(/([\\d.]+\\s*[KMB]?)\\s*(?:Like|likes|like)/i);
                    if (likeMatch) likeCount = parse(likeMatch[1]);
                    const commentMatch = text.match(/([\\d.]+\\s*[KMB]?)\\s*(?:Comment|comments|comment)/i);
                    const playMatch = text.match(/([\\d.]+\\s*[KMB]?)\\s*(?:views|Views|view|plays)/i);
                    const playCount = playMatch ? parse(playMatch[1]) : 0;
                    const commentCount = commentMatch ? parse(commentMatch[1]) : 0;
                    if (title || idMatch[1]) {
                        results.push({
                            product_id: idMatch[1],
                            title: (title || text.slice(0, 100)).slice(0, 500),
                            author: author,
                            price_gbp: 0,
                            total_sales: playCount,
                            daily_sales: 0,
                            total_reviews: commentCount,
                            avg_rating: 0,
                            video_count: likeCount,
                        });
                    }
                });
                // 去重
                const seen = new Set();
                return results.filter(r => {
                    if (seen.has(r.product_id)) return false;
                    seen.add(r.product_id);
                    return true;
                });
            """)

            log(f"[真人] 第{pn+1}页提取 {len(items)} 条视频数据")

            for item in items:
                pid = item.get("product_id")
                if pid and pid not in seen_ids:
                    seen_ids.add(pid)
                    all_items.append(item)

            if not items:
                log("[真人] 无更多数据，结束")
                break

            human_delay(2, 4)  # 翻页前休息

    except Exception as e:
        log(f"[真人] 采集异常: {e}")
        import traceback
        traceback.print_exc(file=sys.stderr)
    finally:
        try:
            driver.quit()
        except Exception:
            pass

    # 输出结果到 stdout（UTF-8，避免 Windows GBK 编码问题）
    payload = json.dumps(all_items, ensure_ascii=False)
    sys.stdout.buffer.write(payload.encode("utf-8"))
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
