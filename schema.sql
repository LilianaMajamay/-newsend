-- 新闻推送系统数据库初始化脚本
-- 使用前请确认已创建数据库：CREATE DATABASE news_db DEFAULT CHARACTER SET utf8mb4;

-- 新闻记录表（news_id 唯一，用于跨进程去重）
CREATE TABLE IF NOT EXISTS news_records (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    news_id VARCHAR(128) NOT NULL COMMENT '新闻唯一ID（来源_源ID）',
    content TEXT NOT NULL COMMENT '新闻内容',
    `time` DATETIME NOT NULL COMMENT '新闻发生时间',
    category VARCHAR(32) NOT NULL DEFAULT '其他新闻' COMMENT '新闻分类',
    importance TINYINT NOT NULL DEFAULT 1 COMMENT '重要性评级 1-5',
    ai_analysis TEXT NULL COMMENT 'AI分析结果',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '入库时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_news_id (news_id),
    KEY idx_time (time),
    KEY idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='新闻记录表';

-- 行业板块表（供 AI 分析提供板块上下文）
CREATE TABLE IF NOT EXISTS stock_industry_boards (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    board_name VARCHAR(64) NOT NULL COMMENT '行业板块名称',
    update_date DATE NOT NULL COMMENT '更新日期',
    PRIMARY KEY (id),
    KEY idx_update_date (update_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='行业板块表';

-- 概念板块表
CREATE TABLE IF NOT EXISTS stock_concept_boards (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    board_name VARCHAR(64) NOT NULL COMMENT '概念板块名称',
    update_date DATE NOT NULL COMMENT '更新日期',
    PRIMARY KEY (id),
    KEY idx_update_date (update_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='概念板块表';
