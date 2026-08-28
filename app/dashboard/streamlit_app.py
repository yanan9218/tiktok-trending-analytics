"""
基于 Streamlit 的 TikTok 英国站选品数据分析看板。

视图：
1. 顶部筛选栏 — 类目输入、时间选择、"开始分析"按钮
2. 商品列表 — 按 AI 评分降序排列，Top 10 高亮
3. 详情侧边栏 — 销量趋势折线图 + AI 分析详情

启动方式：
    streamlit run app/dashboard/streamlit_app.py
"""

import json
import os
import sys
from datetime import datetime
from typing import Optional

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

# ── 路径配置 ──────────────────────────────────────────────────
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

# ── 配置 ──────────────────────────────────────────────────────
API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api/v1")
DEEPSEEK_CONFIGURED = bool(os.getenv("DEEPSEEK_API_KEY", ""))

st.set_page_config(
    page_title="TikTok 英国站选品分析",
    page_icon="🇬🇧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── 会话状态 ──────────────────────────────────────────────────
if "products_df" not in st.session_state:
    st.session_state.products_df = pd.DataFrame()
if "selected_product" not in st.session_state:
    st.session_state.selected_product: Optional[dict] = None
if "analysis_running" not in st.session_state:
    st.session_state.analysis_running = False
if "current_page" not in st.session_state:
    st.session_state.current_page = "选品分析"

# ═══════════════════════════════════════════════════════════════
# 主界面布局 — 顶部标签页
# ═══════════════════════════════════════════════════════════════

st.title("🇬🇧 TikTok 英国站选品数据分析系统")



def _render_analysis_page():
    """渲染选品分析主页面：筛选栏 + 商品列表 + 详情面板。"""
    st.markdown(
        "抓取 TikTok 英国站趋势视频数据（标题/作者/点赞/播放），调用 AI 进行爆款潜力评分，"
        "通过可视化看板辅助选品决策。"
    )

    # ── 顶部筛选栏 ────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns([3, 2, 2, 2], vertical_alignment="bottom")

    with col1:
        category = st.text_input(
            "产品类目",
            value="outdoor",
            placeholder="例如: outdoor, Beauty Tools, Fitness",
            help="输入 TikTok Shop 英国站的产品类目关键词",
        )

    with col2:
        time_range = st.selectbox(
            "时间范围",
            options=["7d", "30d", "90d"],
            index=0,
            format_func=lambda x: {"7d": "近 7 天", "30d": "近 30 天", "90d": "近 90 天"}[x],
        )

    with col3:
        max_products = st.number_input("最大商品数", min_value=5, max_value=100, value=20, step=5)

    with col4:
        st.write("")  # 占位，让按钮与输入框底部对齐
        analyse_btn = st.button(
            "🚀 开始分析",
            type="primary",
            use_container_width=True,
            disabled=st.session_state.analysis_running or not category.strip(),
        )

    # ── 分析触发 ──────────────────────────────────────────────────

    if analyse_btn and category.strip():
        st.session_state.analysis_running = True
        st.session_state.products_df = pd.DataFrame()
        st.session_state.selected_product = None

        with st.spinner(f"正在抓取并分析 '{category}' ..."):
            try:
                scrape_resp = requests.post(
                    f"{API_BASE}/scraper/scrape",
                    json={"category": category, "time_range": time_range},
                    timeout=120,
                )
                scrape_resp.raise_for_status()
                scrape_data = scrape_resp.json()
                products_raw = scrape_data.get("products", [])

                if not products_raw:
                    st.error(
                        "⚠️ 未获取到 TikTok 商品数据。"
                        "请确保在「👤 用户池管理」中添加了你从浏览器复制的真实 Cookie，"
                        "当前演示 Cookie 无法获取 TikTok 数据。"
                    )
                    st.session_state.analysis_running = False
                    st.rerun()

                if DEEPSEEK_CONFIGURED:
                    analysis_resp = requests.post(
                        f"{API_BASE}/analyze/batch",
                        json={"products": products_raw},
                        timeout=300,
                    )
                    analysis_resp.raise_for_status()
                    analysis_results = analysis_resp.json().get("results", [])
                else:
                    analysis_results = [
                        {"product_id": p["product_id"], "score": 50, "reason": "演示模式 — 请配置 DeepSeek 密钥", "latency_ms": 0}
                        for p in products_raw
                    ]

                score_map = {r["product_id"]: r for r in analysis_results}
                for p in products_raw:
                    r = score_map.get(p["product_id"], {})
                    p["ai_score"] = r.get("score", 0)
                    p["ai_reason"] = r.get("reason", "")

                df = pd.DataFrame(products_raw)
                if not df.empty:
                    df = df.sort_values("ai_score", ascending=False).reset_index(drop=True)
                    df.index = df.index + 1
                    df.index.name = "排名"
                st.session_state.products_df = df

            except requests.RequestException as exc:
                st.error(f"API 请求失败: {exc}")
            except Exception as exc:
                st.error(f"分析出错: {exc}")
            finally:
                st.session_state.analysis_running = False
                st.rerun()

    if not st.session_state.products_df.empty:
        df = st.session_state.products_df

        col_main, col_detail = st.columns([7, 5])

        with col_main:
            st.subheader(f"📊 分析结果 — 共 {len(df)} 条趋势视频，按 AI 评分排序")

            display_df = df[
                ["product_id", "title", "author", "total_sales", "video_count",
                 "total_reviews", "ai_score", "ai_reason"]
            ].copy()

            display_df.columns = [
                "视频ID", "标题", "作者", "播放量",
                "点赞数", "评论数",
                "AI 评分", "AI 评语",
            ]

            def _fmt_count(v):
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    return "—"
                if v >= 1_000_000:
                    return f"{v/1_000_000:.1f}M"
                if v >= 1_000:
                    return f"{v/1_000:.1f}K"
                return str(v)

            display_df["播放量"] = display_df["播放量"].apply(_fmt_count)
            display_df["点赞数"] = display_df["点赞数"].apply(_fmt_count)
            display_df["评论数"] = display_df["评论数"].apply(_fmt_count)

            def _style_score(val):
                if val >= 80:
                    return "background-color: #28a745; color: white; font-weight: bold;"
                elif val >= 60:
                    return "background-color: #ffc107;"
                return ""

            def _highlight_row(row):
                rank = row.name
                styles = [""] * len(row)
                if rank <= 10:
                    styles = [
                        "background-color: #fff9e6; border-left: 4px solid #ffc107; font-weight: bold;"
                    ] * len(row)
                return styles

            styled = (
                display_df.style
                .apply(_highlight_row, axis=1)
                .map(_style_score, subset=["AI 评分"])
                .format({"AI 评分": "{}/100"})
            )

            st.dataframe(
                styled,
                use_container_width=True,
                height=min(60 * len(df) + 40, 600),
                on_select="rerun",
                selection_mode="single-row",
                key="product_table",
            )

            selection = st.session_state.get("product_table", {}).get("selection", {})
            rows = selection.get("rows", [])
            if rows:
                idx = rows[0]
                row_data = df.iloc[idx].to_dict()
                st.session_state.selected_product = row_data
                st.rerun()

        with col_detail:
            selected = st.session_state.get("selected_product")
            if selected:
                _render_detail_panel(selected)
            else:
                st.info("👆 点击商品行查看详情")

    elif not st.session_state.analysis_running:
        st.info(
            "在上方输入类目关键词，点击 **🚀 开始分析** 即可启动。"
            "请确保后端 API 服务已启动。"
        )


# ═══════════════════════════════════════════════════════════════
# 详情面板
# ═══════════════════════════════════════════════════════════════

def _render_detail_panel(product: dict):
    """渲染详情侧边栏：热度指标 + AI 分析。"""
    st.subheader(f"📦 {product.get('title', '商品')[:40]}")
    st.caption(f"ID: {product.get('product_id', '无')}")
    if product.get("author"):
        st.caption(f"👤 作者: @{product['author']}")

    # 核心指标卡片
    m1, m2, m3 = st.columns(3)
    m1.metric("AI 评分", f"{product.get('ai_score', 0)}/100")
    m2.metric("播放量", f"{product.get('total_sales', 0):,}")
    m3.metric("点赞数", f"{product.get('video_count', 0):,}")

    # 更多指标
    r1, r2, r3 = st.columns(3)
    r1.metric("评论数", f"{product.get('total_reviews', 0):,}")
    r2.metric("关联视频", f"{product.get('daily_sales', 0):,}")
    r3.metric("热度指数", f"{product.get('avg_rating', 0):.1f}")

    # ── 热度趋势图 ───────────────────────────────────────
    st.markdown("---")
    st.subheader("📈 热度趋势（近 7 天）")

    _draw_sales_trend(product)

    # ── AI 分析 ───────────────────────────────────────────
    st.markdown("---")
    st.subheader("🤖 AI 爆款分析")

    reason = product.get("ai_reason", "暂无分析结果。")
    score = product.get("ai_score", 0)

    # 评分仪表盘
    _draw_score_gauge(score)

    st.markdown(f"**评语：** {reason}")

    # 原始数据折叠
    with st.expander("📋 原始商品数据"):
        st.json(
            {
                k: v
                for k, v in product.items()
                if k not in ("reason",)
            }
        )


def _draw_sales_trend(product: dict):
    """绘制热度趋势折线图（基于点赞/播放数据）。"""
    base = product.get("video_count", product.get("total_sales", 100)) or 100
    daily = product.get("daily_sales", 10) or 10

    # 从现有数据构建 7 天模拟趋势
    dates = pd.date_range(end=datetime.now(), periods=7, freq="D")
    daily_values = [
        max(0, base - (7 - i) * daily + int(daily * (i * 0.3)))
        for i in range(7)
    ]

    trend_df = pd.DataFrame({"日期": dates, "热度值": daily_values})

    fig = px.line(
        trend_df,
        x="日期",
        y="热度值",
        markers=True,
        title="热度趋势（7 天预估）",
    )
    fig.update_layout(
        height=250,
        margin=dict(l=20, r=20, t=30, b=20),
        yaxis_title="热度值",
        xaxis_title="",
    )
    fig.update_traces(line_color="#28a745", line_width=3)
    st.plotly_chart(fig, use_container_width=True)


def _draw_score_gauge(score: int):
    """绘制 AI 评分圆形仪表盘。"""
    color = "#28a745" if score >= 80 else "#ffc107" if score >= 60 else "#dc3545"
    fig = px.pie(
        values=[score, 100 - score],
        names=["得分", "剩余"],
        hole=0.7,
        color_discrete_sequence=[color, "#e9ecef"],
    )
    fig.update_layout(
        height=180,
        margin=dict(l=0, r=0, t=0, b=0),
        showlegend=False,
        annotations=[
            dict(
                text=f"{score}",
                x=0.5,
                y=0.5,
                font_size=36,
                font_color=color,
                showarrow=False,
            )
        ],
    )
    st.plotly_chart(fig, use_container_width=True)




def _render_user_pool_manager():
    """渲染用户池管理面板：添加用户、列表、编辑、删除。"""
    # ── 添加用户表单 ───────────────────────────────────────────
    with st.container(border=True):
        st.markdown("**📥 添加用户**")
        with st.form("add_user_form", clear_on_submit=True):
            col_a, col_b = st.columns(2)
            new_username = col_a.text_input("用户名（商家账号）", key="new_username")
            new_device = col_b.text_input(
                "设备 ID（X-Tt-Device-Id，可选）",
                help="从浏览器 F12 → Network 请求头中获取 X-Tt-Device-Id",
                key="new_device",
            )
            new_cookies = st.text_area(
                "Cookie 字符串（登录后从浏览器复制）",
                placeholder="tt_chain_token=xxx; sessionid=yyy",
                height=60,
                help="F12 → Network → 任意请求 → Request Headers → 复制 Cookie 整段",
                key="new_cookies",
            )
            new_session = st.text_input(
                "Session ID（可选，已包含在 Cookie 中可不填）",
                key="new_session",
            )
            new_rpm = st.number_input("每分钟最大请求数", min_value=1, max_value=120, value=30, key="new_rpm")
            submitted = st.form_submit_button("✅ 添加", type="primary", use_container_width=True)
            if submitted and new_username and new_cookies:
                try:
                    resp = requests.post(
                        f"{API_BASE}/user-pool/users",
                        json={
                            "username": new_username,
                            "cookies": new_cookies,
                            "session_id": new_session or None,
                            "device_id": new_device,
                            "max_requests_per_minute": new_rpm,
                        },
                        timeout=10,
                    )
                    if resp.status_code == 200:
                        st.success(f"用户 '{new_username}' 已添加")
                        st.rerun()
                    else:
                        st.error(resp.json().get("detail", "添加失败"))
                except requests.RequestException as e:
                    st.error(f"请求失败: {e}")

    # ── 用户列表 ───────────────────────────────────────────────
    try:
        resp = requests.get(f"{API_BASE}/user-pool/users", timeout=5)
        users = resp.json() if resp.status_code == 200 else []
    except (requests.RequestException, ValueError):
        users = []

    # 池健康状态
    try:
        h = requests.get(f"{API_BASE}/user-pool/health", timeout=5).json()
        st.info(
            f"🧑‍🤝‍🧑 {h.get('total', 0)} 个用户 | "
            f"🟢 {h.get('status_breakdown', {}).get('active', 0)} 活跃 | "
            f"⏳ {h.get('status_breakdown', {}).get('rate_limited', 0)} 限流 | "
            f"❌ {h.get('status_breakdown', {}).get('expired', 0) + h.get('status_breakdown', {}).get('banned', 0)} 失效"
        )
    except (requests.RequestException, ValueError):
        pass

    if not users:
        st.caption("暂无用户，请添加上方第一个用户。")
    else:
        for u in users:
            _render_user_card(u)


def _render_user_card(u: dict):
    """渲染单个用户卡片，含状态、编辑、删除。"""
    status_map = {
        "active": ("🟢", "活跃"),
        "rate_limited": ("⏳", "限流"),
        "expired": ("🔴", "已过期"),
        "banned": ("⛔", "已封禁"),
    }
    icon, label = status_map.get(u.get("status", ""), ("⚪", "未知"))

    with st.container(border=True):
        cols = st.columns([1, 3, 1])
        cols[0].markdown(f"**{icon}**")
        cols[1].markdown(f"**{u.get('username', '?')}**")
        cols[2].markdown(f"<small>{label}</small>", unsafe_allow_html=True)

        # 凭证详情行
        st.caption(
            f"设备ID: `{u.get('device_id', '无')}` | "
            f"Cookie: {'✅ 已配置' if u.get('has_cookies') else '❌ 未配置'} | "
            f"Session: {'✅ 已配置' if u.get('has_session_id') else '❌ 未配置'} | "
            f"RefreshToken: {'✅ 已配置' if u.get('has_refresh_token') else '❌ 未配置'}"
        )
        # 速率详情行
        st.caption(
            f"请求量: {u.get('requests_this_minute', 0)}/{u.get('max_requests_per_minute', 30)}/min"
        )

        # 操作按钮行
        act_cols = st.columns(2)

        # 编辑按钮 → 弹出编辑区
        edit_key = f"edit_{u['username']}"
        if act_cols[0].button("✏️ 编辑", key=f"btn_edit_{u['username']}", use_container_width=True):
            st.session_state[edit_key] = not st.session_state.get(edit_key, False)

        # 删除按钮
        if act_cols[1].button("🗑️ 删除", key=f"btn_del_{u['username']}", use_container_width=True):
            try:
                resp = requests.delete(f"{API_BASE}/user-pool/users/{u['username']}", timeout=5)
                if resp.status_code == 200:
                    st.success(f"已删除 '{u['username']}'")
                    st.rerun()
            except requests.RequestException as e:
                st.error(f"删除失败: {e}")

        # 编辑表单（折叠）
        if st.session_state.get(edit_key, False):
            with st.form(key=f"edit_form_{u['username']}"):
                new_cookies_val = st.text_area(
                    "Cookie（留空则不修改）",
                    height=50,
                    placeholder="已配置，输入新值覆盖" if u.get("has_cookies") else "粘贴新的 Cookie 字符串",
                    key=f"ec_{u['username']}",
                )
                new_device_val = st.text_input(
                    "设备 ID（留空则不修改）",
                    value=u.get("device_id", ""),
                    key=f"ed_{u['username']}",
                )
                new_rpm_val = st.number_input(
                    "每分钟最大请求数",
                    min_value=1, max_value=120,
                    value=u.get("max_requests_per_minute", 30),
                    key=f"er_{u['username']}",
                )
                if st.form_submit_button("💾 保存修改", type="primary"):
                    payload = {"max_requests_per_minute": new_rpm_val}
                    if new_cookies_val:
                        payload["cookies"] = new_cookies_val
                    if new_device_val:
                        payload["device_id"] = new_device_val
                    try:
                        resp = requests.put(
                            f"{API_BASE}/user-pool/users/{u['username']}",
                            json=payload,
                            timeout=5,
                        )
                        if resp.status_code == 200:
                            st.success("已更新")
                            st.session_state[edit_key] = False
                            st.rerun()
                        else:
                            st.error("更新失败")
                    except requests.RequestException as e:
                        st.error(f"请求失败: {e}")


def _check_api() -> bool:
    """检测后端 API 是否可达。"""
    try:
        resp = requests.get(f"{API_BASE}/health", timeout=3)
        return resp.status_code == 200
    except (requests.RequestException, ConnectionError):
        return False


# ── 侧边栏 — 系统状态 ─────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ 系统状态")
    api_status = "🟢 已连接" if _check_api() else "🔴 无法连接"
    st.markdown(f"**后端 API 服务:** {api_status}")
    st.markdown(f"**DeepSeek AI:** {'🟢 已配置' if DEEPSEEK_CONFIGURED else '🟡 模拟模式'}")
    st.markdown("---")
    st.markdown("**启动方式：**")
    st.code("""
# 终端 1 — API 后端
uvicorn app.main:app --reload

# 终端 2 — 看板
streamlit run app/dashboard/streamlit_app.py
""")
    st.markdown("---")
    if st.button("🔄 重置", type="secondary"):
        st.session_state.products_df = pd.DataFrame()
        st.session_state.selected_product = None
        st.rerun()


# ── 顶部标签页导航 ────────────────────────────────────────────
page_names = ["📊 选品分析", "👤 用户池管理"]
tab1, tab2 = st.tabs(page_names)

# ── 标签页1：选品分析 ─────────────────────────────────────────
with tab1:
    _render_analysis_page()

# ── 标签页2：用户池管理 ───────────────────────────────────────
with tab2:
    _render_user_pool_manager()
