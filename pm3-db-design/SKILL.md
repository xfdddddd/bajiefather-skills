---
name: pm3-db-design
description: |
  PM3 数据库设计 Skill。内嵌 PM3 数据库规范：表名/字符集/审计字段/系统表复用/索引限制。
  触发词：数据库设计、表设计、DDL 生成、数据维度、ER 设计、建表语句、PM3 数据库。
  适用于 PM3 微服务新模块的数据库设计，输出表结构文档 + DDL SQL 文件。
---

# PM3 数据库设计 Skill

## 目标

基于领域维度分析产出的聚合根，设计符合 PM3 规范的数据库表结构，生成表结构文档和可执行的 DDL SQL 文件。

## PM3 数据库规范（强制）

### 1. 命名规范

| 元素 | 规范 | 示例 | **禁止** |
|------|------|------|----------|
| 数据库名 | `pm_<模块编码>` | `pm_overseadev` | - |
| 表名 | `pm_<模块编码>_<业务名>` | `pm_overseadev_opportunity_application` | `t_*` 前缀 |
| 主键 | `id` | VARCHAR(32) | - |
| 业务主键索引 | `uk_<缩写>` | `uk_node_code` | - |
| 普通索引 | `idx_<缩写>` | `idx_node_type` | - |
| 字段名 | 小写下划线 | `apply_no`, `approval_status` | 驼峰命名 |

> **注意**：禁止使用 `t_*` 前缀（非 PM3 规范）；表名必须包含模块编码

### 2. 字符集

- **数据库级**：`CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci`
- 统一使用 `utf8mb4_general_ci`（非 `utf8mb4_0900_ai_ci`）

### 3. 审计字段（每张表强制 6 个）

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| create_by | VARCHAR(64) | 无，插入时必须 | 创建人ID |
| create_time | DATETIME | CURRENT_TIMESTAMP | 创建时间 |
| update_by | VARCHAR(64) | 无，更新时必须 | 更新人ID |
| update_time | DATETIME | CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP | 更新时间 |
| is_del | TINYINT(1) | 0 | 软删除：0-正常, 1-已删除 |
| remark | VARCHAR(1000) | '' | 备注 |

### 4. 系统表复用规则（不创建独立表）

以下系统功能**不创建独立表**，在 SQL 文件中以注释形式标注复用关系：

| 功能 | 复用表/引擎 | 关联方式 |
|------|-----------|---------|
| 附件管理 | `pm_attachment`（系统已有） | 通过 `business_type` 区分模块 |
| 审批流程 | Activity 引擎 `act_hi_*`、`act_ru_*` | 通过 `process_instance_id` 关联 |
| 数据字典 | `platform_dict_data`（系统已有） | 通过 `dict_code` + `dict_value` 查询 |
| 项目主数据 | `pm_dev_project_base`（系统已有） | 通过 `project_no` 关联 |

### 5. 索引规则

- 每张表索引数 **≤ 5**（不含主键）
- 必须覆盖所有查询场景
- 联合索引按查询频率排序字段
- DESC 索引需明确标注

### 6. 主键与业务主键

- 主键 `id`：VARCHAR(32)，UUID 或雪花算法
- 业务主键：通过 UNIQUE KEY 实现（如 apply_no、project_no）

## 设计步骤

### Step 1: 聚合根 → 表映射

对每个聚合根创建对应的数据库表：

```
聚合根名称 → pm_<模块编码>_<业务名>
例: OpportunityApplication → pm_overseadev_opportunity_application
```

### Step 2: 字段定义

按以下规则定义字段：

1. **主键**：`id VARCHAR(32) NOT NULL COMMENT '主键ID'`
2. **业务字段**：按 PRD 定义的类型和约束
3. **关联字段**：外键用 VARCHAR(32) 存储 ID，不建物理外键约束
4. **冗余字段**：为减少 JOIN 查询，可冗余关联表的关键名称字段
5. **枚举字段**：TINYINT 或 VARCHAR，COMMENT 中列明枚举值
6. **审计字段**：强制 6 个，放在表定义末尾

### Step 3: 索引设计

为以下场景设计索引：
- 列表查询条件字段
- 排序字段
- 关联查询字段
- 状态过滤字段

### Step 4: 数据字典定义（区分系统字典 vs 模块自建字典）

为所有枚举类型字段定义数据字典，**必须区分字典来源**：

```yaml
系统已有字典:
  - 字典编码: APPROVAL_STATUS
    字典名称: 审批状态
    字典值:
      - value: "0", label: "草稿"
      - value: "1", label: "审批中"
      - value: "2", label: "审批完成"
      - value: "3", label: "审批驳回"

模块自建字典:
  - 字典编码: plan_node_type
    字典名称: 节点类型
    字典值:
      - value: "level1_main", label: "一级节点（主项）"
```

> **注意**：审批状态等系统已有字典必须引用，不得自行定义编码值

### Step 5: 生成表结构文档

输出 Markdown 格式的表结构文档，包含：
- 表清单汇总表
- 表关系 ASCII 图（ER 关系图）
- 每张表的字段清单（字段名、类型、是否空、默认值、注释）
- 每张表的索引 SQL 定义（可执行）
- 关联关系说明

### Step 6: 生成 DDL SQL

输出可执行的 DDL SQL 文件，包含：
- CREATE DATABASE（如不存在）
- DROP TABLE IF EXISTS（便于重建）
- CREATE TABLE（含所有字段、索引、注释）
- 每张表附带可执行的索引定义 SQL
- 系统表复用注释说明

## 验证清单

设计完成后逐项检查：

- [ ] 表名符合 `pm_<模块编码>_<业务名>` 规范（禁止 `t_*` 前缀）
- [ ] 字符集使用 `utf8mb4_general_ci`
- [ ] 每张表有主键 `id VARCHAR(32)`
- [ ] 每张表有业务主键（UNIQUE KEY）
- [ ] 每张表有 6 个审计字段
- [ ] 每张表索引数 ≤ 5
- [ ] 每张表附带可执行 SQL 索引定义
- [ ] 表关系 ASCII 图已输出
- [ ] 附件功能复用 `pm_attachment`，未建独立表
- [ ] 审批记录复用 Activity 引擎，未建独立表
- [ ] 字段命名使用小写下划线
- [ ] COMMENT 完整，枚举字段注明枚举值
- [ ] 数据字典区分系统字典与模块自建字典
- [ ] 审批状态字段使用系统字典 APPROVAL_STATUS

## 输出格式

1. **表结构文档**：`output/04-数据维度分析.md`（Markdown）
2. **DDL SQL**：`output/06-数据库设计.sql`（可执行）

## 关联技能

- [[pm3-domain-analysis-pm3]] — 输入：聚合根清单
- [[pm3-flow-analysis-pm3]] — 参考：状态机定义
- [[pm3-gap-analysis]] — 后续：规范差异检查
- [[pm3-consistency-check]] — 后续：API↔表验证
