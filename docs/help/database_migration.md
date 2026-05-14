# 数据库迁移 (Alembic) 开发指南

本项目采用 **Code-First (代码优先)** 的模式管理数据库。这意味着：**Python 代码中的 SQLAlchemy 模型是数据库结构的唯一真理**。禁止通过 Navicat、Workbench 等工具直接修改数据库表结构。

## 1. 核心开发流程

每当你需要修改数据库（增/删/改表或字段）时，请严格遵循以下步骤：

### 第一步：修改 Python 模型
在对应的模块目录下修改 `models.py`。
- 例如：在 `app/modules/user/models.py` 中为 `User` 类增加一个字段。

### 第二步：生成迁移脚本 (Generate)
在项目根目录运行命令，让 Alembic 自动对比代码与数据库的差异并生成“剧本”：
```bash
# 格式：task migrate-create -- "迁移描述文字"
task migrate-create -- "add phone field to users"
```
- **检查产物**：去 `apps/backend/alembic/versions/` 下查看新生成的 `.py` 文件，确认 `upgrade` 函数中的 SQL 指令符合预期。

### 第三步：执行迁移 (Apply)
将刚才生成的“剧本”真正应用到数据库：
```bash
task migrate
```
- 此时，你的物理数据库表结构才会发生变化。

---

## 2. 常见操作场景手册

在 Code-First 模式下，所有的变动都应该先发生在 `models.py` 中：

### 2.1 增加字段
直接在模型类中添加一行：
```python
new_column = Column(String(100), nullable=True, comment="新字段说明")
```

### 2.2 修改字段长度或属性
修改已有的 `Column` 定义（Alembic 会自动侦测到 `type` 或 `nullable` 的变化）：
```python
# 将 String(50) 改为 String(200)
username = Column(String(200), nullable=False)
```

### 2.3 增加或修改索引
在字段定义中添加 `index=True` 或 `unique=True`：
```python
email = Column(String(255), index=True, unique=True)
```
或者在 `__table_args__` 中定义复合索引：
```python
__table_args__ = (
    Index("ix_user_phone_email", "phone", "email"),
)
```

### 2.4 表关联字段设计

本项目业务表之间不建立数据库物理外键。不要在 SQLAlchemy 模型中使用 `ForeignKey`，也不要依赖数据库级级联删除。

关联字段使用普通列和普通索引表达，例如：
```python
owner_id = Column(BigInteger, nullable=False, index=True, comment="所属用户ID，无外键")
```

要求：
- Service 层在写入前显式校验关联记录存在且状态允许。
- 跨表写入必须在同一个事务中完成。
- 删除优先使用软删除或状态变更。
- 定期数据巡检用于发现孤儿记录。

### 2.5 删除字段或删除表
- **删除字段**：直接在 `models.py` 中删除或注释掉对应的 `Column` 行。
- **删除表**：直接删除整个类定义，或者删除该类继承的 `Base` 声明。
- **注意**：执行 `task migrate-create` 时，请务必检查生成的脚本中是否包含 `op.drop_column` 或 `op.drop_table`。

---

## 3. 常用任务命令 (Taskfile)

| 命令 | 说明 |
|------|------|
| `task migrate` | 将数据库升级到最新版本 (alembic upgrade head) |
| `task migrate-create -- "描述"` | 自动侦测代码变化并生成新的迁移文件 |
| `task migrate-down` | 回退上一个版本的变更 (alembic downgrade -1) |

---

## 3. 避坑指南与最佳实践

### 3.1 报错：Target database is not up to date
- **原因**：你本地的数据库版本低于代码中的迁移脚本版本。通常是因为你拉取了同事的代码，或者你自己刚创建了迁移还没执行。
- **对策**：先运行 `task migrate` 升级数据库，再重新尝试创建新的迁移。

### 3.2 永远不要手动修改数据库
- 如果你手动用 Navicat 删了一个字段，Alembic 的版本记录（`alembic_version` 表）就会失效，导致后续自动生成脚本时出现冲突或遗漏。

### 3.3 迁移脚本必须提交到 Git
- 生成的 `alembic/versions/` 下的文件是项目源码的一部分，**必须提交**。这样其他同事拉取代码后运行 `task migrate` 就能同步你的数据库结构。

### 3.4 如何处理“陌生表”？
- 如果数据库中存在 Alembic 不认识的表（不是由代码生成的），Alembic 默认会忽略它。
- 你可以手动在生成的迁移脚本中使用 `op.drop_table('table_name')` 来清理它们，或者手动在 Navicat 中删除。

---

## 4. 为什么我看不到字段注释？
- 请确保在 `models.py` 的 `Column` 定义中使用了 `comment="中文注释"` 参数。
- 运行迁移后，Alembic 会自动将这些注释同步到 MySQL 的表结构中。
