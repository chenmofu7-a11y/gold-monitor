-- 创建用户自选配置表（对齐大厂分库分表/逻辑删除规范）
CREATE TABLE IF NOT EXISTS user_favorites (
  id BIGSERIAL PRIMARY KEY, -- 主键自增
  uid VARCHAR(64) NOT NULL, -- 用户唯一ID（索引，确保数据隔离）
  goods_id VARCHAR(32) NOT NULL, -- 品种/金店ID
  goods_name VARCHAR(64) NOT NULL, -- 品种/金店名称
  sort INT DEFAULT 0, -- 排序权重（数值越小越靠前）
  create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- 创建时间
  update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- 更新时间
  is_deleted SMALLINT DEFAULT 0, -- 逻辑删除（0=未删，1=已删）
  -- 联合索引（大厂性能优化标准）
  UNIQUE (uid, goods_id)
);

-- 新增更新时间自动更新触发器（大厂数据规范）
CREATE OR REPLACE FUNCTION update_modified_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.update_time = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_user_favorites_modtime ON user_favorites;
CREATE TRIGGER update_user_favorites_modtime
BEFORE UPDATE ON user_favorites
FOR EACH ROW
EXECUTE FUNCTION update_modified_column();