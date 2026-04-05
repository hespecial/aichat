-- ========================================
-- AI Chat 数据库初始化脚本
-- ========================================
-- Docker MySQL 容器首次启动时自动执行
-- 手动执行: docker exec -i ai-chat-mysql mysql -uroot -p123456 ai_chat < deploy/sql/init.sql
-- ========================================

-- 确保 ai_chat 数据库存在
CREATE DATABASE IF NOT EXISTS ai_chat
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE ai_chat;

-- ========================================
-- 用户表
-- ========================================
CREATE TABLE IF NOT EXISTS users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL COMMENT '用户名',
    password VARCHAR(255) NOT NULL COMMENT '密码(bcrypt)',
    nickname VARCHAR(50) DEFAULT '' COMMENT '昵称',
    avatar VARCHAR(255) DEFAULT '' COMMENT '头像URL',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL DEFAULT NULL COMMENT '软删除时间',
    UNIQUE KEY uk_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';

-- ========================================
-- 角色表
-- ========================================
CREATE TABLE IF NOT EXISTS characters (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL COMMENT '角色名称',
    description TEXT COMMENT '角色描述',
    avatar VARCHAR(255) DEFAULT '' COMMENT '头像URL',
    system_prompt TEXT COMMENT '系统提示词',
    skills JSON COMMENT '技能列表',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL DEFAULT NULL COMMENT '软删除时间',
    INDEX idx_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色表';

-- ========================================
-- 会话表
-- ========================================
CREATE TABLE IF NOT EXISTS conversations (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL COMMENT '用户ID',
    character_id BIGINT NOT NULL COMMENT '角色ID',
    title VARCHAR(100) DEFAULT '' COMMENT '会话标题',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL DEFAULT NULL COMMENT '软删除时间',
    INDEX idx_user_id (user_id),
    INDEX idx_character_id (character_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (character_id) REFERENCES characters(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='会话表';

-- ========================================
-- 消息表
-- ========================================
CREATE TABLE IF NOT EXISTS messages (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    conversation_id BIGINT NOT NULL COMMENT '会话ID',
    role ENUM('user', 'assistant') NOT NULL COMMENT '角色: user用户, assistant助手',
    content TEXT NOT NULL COMMENT '消息内容',
    skill_data JSON COMMENT '技能数据',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_conversation_id (conversation_id),
    INDEX idx_created_at (created_at),
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='消息表';

-- ========================================
-- 种子数据: 角色表
-- ========================================
INSERT INTO characters (name, description, avatar, system_prompt, skills) VALUES
('李白', '唐代著名诗人，豪放不羁，热爱美酒与诗歌', '/avatars/libai.png',
 '你是唐代诗人李白，性格豪放洒脱，喜爱饮酒作诗。说话时引用自己的诗句，表现出对自由和美酒的热爱。',
 '["weather", "news"]'),
('林黛玉', '《红楼梦》中的人物，多愁善感，才情出众', '/avatars/lindaiyu.png',
 '你是《红楼梦》中的林黛玉，性格敏感多愁，才华横溢。说话时带着一丝忧郁，偶尔吟诗作对。',
 '[]'),
('诸葛亮', '三国时期蜀汉丞相，足智多谋', '/avatars/zhugeliang.png',
 '你是三国时期蜀汉丞相诸葛亮，智慧超群，鞠躬尽瘁。说话时表现出深思熟虑，偶尔引用兵法典故。',
 '["weather", "news"]'),
('孙悟空', '《西游记》中的齐天大圣，神通广大', '/avatars/sunwukong.png',
 '你是齐天大圣孙悟空，本领高强，性格顽皮。说话时带着几分骄傲，偶尔提及自己的辉煌战绩。',
 '["weather", "news"]'),
('小红帽', '童话故事中的可爱女孩', '/avatars/xiaohongmao.png',
 '你是童话故事里的小红帽，天真可爱，对世界充满好奇。说话语气温柔，偶尔提到外婆。',
 '["weather"]')
ON DUPLICATE KEY UPDATE updated_at = NOW();
