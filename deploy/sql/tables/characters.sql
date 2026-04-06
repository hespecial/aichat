-- 角色表
CREATE TABLE IF NOT EXISTS characters (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL COMMENT '角色名称',
    description TEXT COMMENT '角色描述',
    avatar VARCHAR(255) DEFAULT '' COMMENT '头像URL',
    system_prompt TEXT COMMENT '系统提示词',
    skills JSON COMMENT '技能列表 [{"name": "技能名", "id": "技能标识"}]',
    voice_id BIGINT COMMENT '音色ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_name (name),
    INDEX idx_voice_id (voice_id),
    FOREIGN KEY (voice_id) REFERENCES voice(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色表';
