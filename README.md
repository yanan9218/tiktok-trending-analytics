# TikTok 英国站选品数据分析系统

生产级 TikTok Shop UK 爆款选品数据分析系统。

## 系统架构

```
┌─────────────────┐     ┌──────────────┐     ┌──────────────────┐
│   Streamlit     │────▶│   FastAPI    │────▶│   MySQL 8.0      │
│   可视化看板     │◀────│   后端服务    │◀────│   (SQLAlchemy)   │
└─────────────────┘     └──────┬───────┘     └──────────────────┘
                               │
                    ┌──────────┼──────────┐
                    ▼          ▼          ▼
              ┌────────┐ ┌────────┐ ┌──────────┐
              │ 用户凭证 │ │ 智能爬 │ │ DeepSeek │
              │   池    │ │ 虫引擎 │ │   AI     │
              └────────┘ └────────┘ └──────────┘
```

## 快速开始

### 1. 数据库初始化

```bash
mysql -u root -p < sql/schema.sql
```

### 2. 环境配置

```bash
cp .env.example .env
# 编辑 .env 文件填入你的数据库密码和 DeepSeek 密钥
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 启动后端

```bash
uvicorn app.main:app --reload
# API 文档地址 http://127.0.0.1:8000/docs
```

### 5. 启动看板

```bash
streamlit run app/dashboard/streamlit_app.py
```

## 模块说明

| 模块 | 路径 | 说明 |
|------|------|------|
| 用户凭证池 | `app/modules/user_pool/` | AES-256 加密凭证存储，含速率限制、过期检测、备用池自动补充 |
| 智能爬虫 | `app/modules/scraper/` | 异步 httpx 客户端，含反爬占位符、断点续抓、parsel HTML 回退解析 |
| AI 爆款分析 | `app/modules/analyzer/` | DeepSeek 提示词模板（4 维度评分），JSON 响应解析 |
| 可视化看板 | `app/dashboard/` | Streamlit 界面：筛选栏、评分排序列表、详情面板含趋势图 |
| 数据模型 | `app/models/` | SQLAlchemy ORM 模型：商品表、销量快照表、AI 分析记录表 |

## API 接口

- `GET  /api/v1/health` — 健康检查
- `POST /api/v1/user-pool/users` — 添加用户凭证
- `DELETE /api/v1/user-pool/users/{username}` — 删除用户
- `GET  /api/v1/user-pool/users` — 用户列表
- `GET  /api/v1/user-pool/health` — 用户池健康状态
- `POST /api/v1/scraper/scrape` — 抓取商品数据
- `POST /api/v1/analyze/batch` — 批量 AI 评分
- `POST /api/v1/analyze/single` — 单商品 AI 评分

## 核心设计要点

- **反封禁策略**：固定 IP + 轮换用户身份（Cookie/UA/设备 ID）。当某个用户达到速率限制或被封禁时，池子自动切换到下一个可用用户。
- **断点续抓**：爬虫每页请求后保存检查点文件。如果中断，重新启动时从上一次偏移量继续。
- **AI 评分**：DeepSeek 从 4 个维度（销量增速、评论情感、价格竞争力、供需比）评估商品，输出结构化 JSON。未配置 DeepSeek 密钥时自动使用模拟评分（75 分）。
- **加密存储**：用户凭证使用 AES-256-CBC 加密存储，密钥通过 `.env` 中的 `AES_SECRET_KEY` 配置。
