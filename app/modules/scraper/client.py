"""
爬虫客户端 — 通过 subprocess 在独立进程中运行"真人模式"采集。

真人模式：undetected-chromedriver 有头浏览器 + 用户真实 Cookie
+ 模拟真人滚动/等待，从 TikTok 搜索页提取真实视频/商品数据。
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import AsyncIterator

from app.core.config import get_settings
from app.modules.user_pool.service import acquire_user
from app.modules.user_pool.crypto import decrypt_credential

logger = logging.getLogger(__name__)
settings = get_settings()

WORKER_PATH = Path(__file__).parent / "worker.py"


class TikTokClient:
    """子进程爬虫 — 在独立 Python 进程中运行 Playwright。"""

    async def scrape_category(
        self,
        category: str,
        max_pages: int = 3,
        checkpoint_file: str = "checkpoint.json",
    ) -> AsyncIterator[dict]:
        user = acquire_user()
        if user is None:
            raise RuntimeError("用户池中没有可用用户")

        cookie_str = user.cookies or ""
        try:
            cookie_str = decrypt_credential(user.cookies)
        except Exception:
            cookie_str = user.cookies or ""

        env = {
            "PW_CATEGORY": category,
            "PW_MAX_PAGES": str(max_pages),
            "PW_COOKIE": cookie_str,
            "PW_UA": user.user_agent,
            "PYTHONIOENCODING": "utf-8",
        }
        # 继承当前 PATH 以便找到 python3.12
        full_env = {**os.environ, **env}

        proc = await asyncio.to_thread(
            subprocess.run,
            [sys.executable, str(WORKER_PATH)],
            capture_output=True,
            env=full_env,
            cwd=str(WORKER_PATH.parent),
            timeout=180,
        )
        stdout, stderr = proc.stdout, proc.stderr

        # 打印 stderr 日志
        if stderr:
            for line in stderr.decode("utf-8", errors="replace").splitlines():
                if line.strip():
                    logger.info("[子进程] %s", line)

        if proc.returncode != 0:
            logger.error("爬虫子进程异常退出 code=%d", proc.returncode)
            return

        try:
            products = json.loads(stdout.decode("utf-8").strip())
        except (json.JSONDecodeError, ValueError) as e:
            logger.error("解析结果失败: %s", e)
            return

        logger.info("子进程返回 %d 个商品", len(products))
        for item in products:
            yield item
