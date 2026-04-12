-- 测试用户（密码: test123456，bcrypt 加密）
INSERT INTO users (username, password, avatar) VALUES
('testuser', '$2a$10$ExqdU0iR1dQEXixRFLvAMuHTgThXaEJhuD/OU3hUQ0GEnNldUdVB2', '')
ON DUPLICATE KEY UPDATE username = username;
