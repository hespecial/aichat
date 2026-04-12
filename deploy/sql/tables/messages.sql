-- 消息表
CREATE TABLE IF NOT EXISTS `messages` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `conversation_id` BIGINT NOT NULL DEFAULT 0 COMMENT '会话ID',
    `role` VARCHAR(20) NOT NULL DEFAULT '' COMMENT '角色: user用户, assistant助手',
    `content` TEXT NOT NULL COMMENT '消息内容',
    `skill_data` JSON COMMENT '技能数据',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    INDEX `idx_conversation_id` (`conversation_id`),
    INDEX `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='消息表';
