-- =============================================================
-- TikTok 英国热门商品分析系统 — DDL 模式
-- 数据库: tiktok_trending (MySQL 8.0)
-- =============================================================

CREATE DATABASE IF NOT EXISTS tiktok_trending
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE tiktok_trending;

-- ---------------------------------------------------------
-- 1. products — 商品主表
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    id              BIGINT UNSIGNED  NOT NULL AUTO_INCREMENT,
    product_id      VARCHAR(64)      NOT NULL COMMENT 'TikTok 唯一商品 ID',
    title           VARCHAR(512)     NOT NULL DEFAULT '' COMMENT '商品标题',
    author          VARCHAR(128)     NOT NULL DEFAULT '' COMMENT '视频作者',
    category        VARCHAR(128)     NOT NULL DEFAULT '' COMMENT '商品分类关键词',
    price_gbp       DECIMAL(10, 2)   NOT NULL DEFAULT 0.00 COMMENT '英镑价格',
    total_sales     BIGINT UNSIGNED  NOT NULL DEFAULT 0 COMMENT '总销量/播放量',
    daily_sales     INT UNSIGNED     NOT NULL DEFAULT 0 COMMENT '日增量销量',
    total_reviews   BIGINT UNSIGNED  NOT NULL DEFAULT 0 COMMENT '总评论数',
    avg_rating      DECIMAL(3, 2)    NOT NULL DEFAULT 0.00 COMMENT '平均评分（0-5）',
    video_count     BIGINT UNSIGNED  NOT NULL DEFAULT 0 COMMENT '点赞数/关联视频数量',
    ai_score        TINYINT UNSIGNED DEFAULT NULL COMMENT 'AI 预测热门分数（0-100）',
    ai_reason       VARCHAR(256)     DEFAULT NULL COMMENT 'AI 分析简短原因',
    created_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_product_id (product_id),
    INDEX idx_category (category),
    INDEX idx_ai_score (ai_score DESC),
    INDEX idx_category_created (category, created_at DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------
-- 2. daily_sales_snapshots — 销售历史快照
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS daily_sales_snapshots (
    id              BIGINT UNSIGNED  NOT NULL AUTO_INCREMENT,
    product_id      VARCHAR(64)      NOT NULL COMMENT '外键 → products.product_id',
    snapshot_date   DATE             NOT NULL,
    total_sales     INT UNSIGNED     NOT NULL DEFAULT 0,
    daily_increment INT UNSIGNED     NOT NULL DEFAULT 0,
    video_count     INT UNSIGNED     NOT NULL DEFAULT 0,
    created_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_product_date (product_id, snapshot_date),
    INDEX idx_product_id (product_id),
    INDEX idx_snapshot_date (snapshot_date DESC),
    CONSTRAINT fk_snapshot_product
        FOREIGN KEY (product_id) REFERENCES products(product_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------
-- 3. ai_analysis_reports — 完整 AI 分析历史
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS ai_analysis_reports (
    id              BIGINT UNSIGNED  NOT NULL AUTO_INCREMENT,
    product_id      VARCHAR(64)      NOT NULL COMMENT '外键 → products.product_id',
    score           TINYINT UNSIGNED NOT NULL COMMENT 'AI 评分 0-100',
    reason          VARCHAR(256)     NOT NULL COMMENT '简短原因',
    raw_input       JSON             NOT NULL COMMENT '发送给 AI 的完整商品数据',
    raw_output      JSON             NOT NULL COMMENT 'AI 返回的完整 JSON 响应',
    prompt_version  VARCHAR(32)      NOT NULL DEFAULT 'v1' COMMENT '提示词模板版本',
    model_name      VARCHAR(64)      NOT NULL DEFAULT '' COMMENT '使用的模型',
    latency_ms      INT UNSIGNED     NOT NULL DEFAULT 0 COMMENT 'API 调用延迟',
    created_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_product_id (product_id),
    INDEX idx_score (score DESC),
    INDEX idx_created_at (created_at DESC),
    CONSTRAINT fk_analysis_product
        FOREIGN KEY (product_id) REFERENCES products(product_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------
-- 4. user_credentials — 持久化用户凭证（重启不丢失）
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS user_credentials (
    id                  INT UNSIGNED     NOT NULL AUTO_INCREMENT,
    username            VARCHAR(128)     NOT NULL COMMENT '用户名',
    cookies             TEXT             NOT NULL COMMENT '加密后的 Cookie',
    session_id          TEXT             NOT NULL COMMENT '加密后的 Session ID',
    refresh_token       TEXT             NOT NULL COMMENT '加密后的 Refresh Token',
    device_id           VARCHAR(256)     NOT NULL DEFAULT '' COMMENT '设备 ID',
    user_agent          VARCHAR(512)     NOT NULL DEFAULT '' COMMENT 'User-Agent',
    max_requests_per_minute INT UNSIGNED NOT NULL DEFAULT 30 COMMENT '每分钟最大请求数',
    created_at          DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
