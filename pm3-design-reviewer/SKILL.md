---
name: pm3-design-reviewer
description: |
  四维拆解法——设计质量审查员。当用户已完成四维拆解（领域模型+业务流程+页面结构+API设计），
  需要对设计成果进行交叉验证时触发。
  专门用于发现设计中的不一致、遗漏和冗余，确保各维度之间的完整追溯。
  触发词：交叉验证、设计审查、质量检查、维度比对、设计评审、设计验收。
  适用于 PM3 微服务设计质量保障、多维度设计一致性检查。
---

# PM3 设计质量审查 Skill

## 目标

对四维拆解的四个维度产出进行交叉验证，发现设计中的不一致、遗漏和冗余。这是进入编码前的最后一道质量关卡。

## 前置条件

执行本 Skill 前，必须已完成：
- 维度一：领域模型分析（候选实体清单、聚合根分类、限界上下文、实体关系图）
- 维度二：业务流程分析（流程清单、流程图、状态机、流程-数据映射表）
- 维度三：页面结构分析（页面清单、页面数据拆解、操作清单）
- 维度四：API 设计（API 列表、请求/响应契约、追溯映射表）
- 表结构设计（建表 SQL 或表结构文档）

## 审查步骤

### Step 1: V1 领域→表结构验证

遍历领域模型中的每个聚合根和实体，检查表结构是否完整覆盖。

```markdown
## V1 验证清单

对每个聚合根/实体:
  □ 是否有对应的数据库表？
  □ 表的字段是否覆盖了实体的所有属性？
  □ 聚合根之间的关联关系是否在表结构中正确表达？
  □ 值对象是否合理映射（扁平化字段 或 JSON 列）？

输出格式:
  V1 验证报告:
    通过项:
      - 计划版本 → pm_overseas_plan_version: 完全覆盖 ✓
      - 节点实例 → pm_overseas_plan_node_instance: 完全覆盖 ✓

    不通过项:
      - [问题描述]
        期望: [应该有什么]
        实际: [缺了什么]
        建议: [如何修正]
```

### Step 2: V2 流程→API 验证

遍历每个业务流程，检查 CRUD 操作是否都有 API 覆盖。

```markdown
## V2 验证清单

对每个业务流程的每个操作:
  □ 读操作 → 有对应的 GET API？
  □ 写操作 → 有对应的 POST/PUT API？
  □ 条件分支 → 每个分支路径都有 API 覆盖？
  □ 状态变更 → API 能触发正确的状态迁移？

输出格式:
  V2 验证报告:
    流程: F1 编制计划
      □ 从模板查询节点列表 → GET /plan/template/list  ✓
      □ 创建计划版本        → POST /plan/version       ✓
      □ 批量生成节点实例     → POST /version/batch-nodes ✓
      □ 提交审批             → PUT /version/{id}/submit  ✓

    缺失项:
      - F3 调整计划的"回滚到基准版本"操作无对应 API
        建议: 增加 PUT /api/{service}/v3/plan/version/{id}/rollback
```

### Step 3: V3 页面→API 验证

遍历每个页面的每个操作，检查是否有对应的 API。

```markdown
## V3 验证清单

对每个页面的每个操作:
  □ 列表查询 → 有对应的分页查询 API？
  □ 详情查看 → 有对应的详情查询 API？
  □ 新增操作 → 有对应的创建 API？
  □ 编辑操作 → 有对应的更新 API？
  □ 删除操作 → 有对应的删除 API？
  □ 批量操作 → 有对应的批量 API？
  □ 导入导出 → 有对应的导入导出 API？

输出格式:
  V3 验证报告:
    页面: P5 计划版本编制
      □ 查询模板列表        → GET /plan/template/list        ✓
      □ 查询节点库          → GET /plan/node/list            ✓
      □ 从模板导入节点      → POST /version/from-template    ✓
      □ 手动添加节点        → POST /version/batch-nodes      ✓
      □ 编辑节点工期        → PUT /node-instance/{id}        ✓
      □ 设置前置节点        → PUT /node-instance/{id}        ✓
      □ 保存草稿            → POST/PUT /plan/version         ✓
      □ 提交审批            → PUT /version/{id}/submit       ✓

    缺失项:
      - 页面操作"复制节点"无对应 API
        建议: 增加 POST /api/{service}/v3/plan/node-instance/copy
```

### Step 4: V4 API→表结构验证

遍历每个 API 的请求参数和响应参数，检查是否都能在表结构中找到对应字段。

```markdown
## V4 验证清单

对每个 API 的每个入参/出参字段:
  □ 字段是否能在某张表的字段中找到？
  □ 如果是关联查询字段，关联路径是否合理？
  □ 如果是冗余字段，是否已在表结构中定义？
  □ 如果是 JSON 字段，格式约定是否明确？

输出格式:
  V4 验证报告:
    API: POST /plan/version
      □ projectId       → pm_overseas_plan_version.project_id  ✓
      □ planType        → pm_overseas_plan_version.plan_type   ✓
      □ versionType     → pm_overseas_plan_version.version_type ✓
      □ templateId      → pm_overseas_plan_version.template_id  ✓

    API: GET /plan/version/{id}/detail
      □ version         → pm_overseas_plan_version (主表)       ✓
      □ nodes[]         → pm_overseas_plan_node_instance        ✓
      □ relation        → pm_overseas_plan_version_relation     ✓
      □ templateName    → pm_overseas_plan_template.name ✗ 缺失！
        建议: 在 Version 表中冗余 template_name，或查询时 JOIN template 表
```

### Step 5: V5 流程→表结构验证

遍历每个流程的数据流转，检查表结构能否支撑。

```markdown
## V5 验证清单

对每个流程:
  □ 流程中的状态变更 → 能用表的字段表达？
  □ 流程中的关联查询 → 有合适的索引支撑？
  □ 流程中的时序关系 → 能用时间字段表达？
  □ 流程中的条件判断 → 相关字段是否已定义？

输出格式:
  V5 验证报告:
    流程: F6 审批版本
      □ 版本状态变更 (草稿→审批中→通过/驳回)
        → pm_overseas_plan_version.status 字段 ✓
      □ 生效时间记录
        → effective_date 字段 ✓
      □ 流程实例关联
        → process_instance_id 字段 ✓
      □ 按项目查询最新版本
        → 需要联合索引 (project_id, plan_type, effective_date DESC) ✓

    缺失项:
      - 流程 F5 预警扫描需要按"责任人+逾期天数"查询
        当前无对应索引
        建议: 在 pm_overseas_plan_node_instance 上建立索引
        idx_node_instance_responsible_delay (responsible_person_id, is_delayed, delay_days)
```

### Step 6: V6 领域→流程验证

遍历每个聚合根，检查是否被至少一个流程使用。

```markdown
## V6 验证清单

对每个聚合根:
  □ 是否被至少一个流程引用？
  □ 如果是孤立实体 → 是否真的需要？

输出格式:
  V6 验证报告:
    使用中的聚合根:
      - Version → F1 编制计划, F2 调整计划, F6 审批版本 ✓
      - NodeInstance → F1 编制计划, F3 汇报进度 ✓
      - Template → F1 编制计划 ✓

    孤立实体（需确认是否需要）:
      - 预警规则 → 仅 F5 预警扫描使用
        说明: 单流程聚合根，确认是否为独立聚合根或应归入其他聚合
```

### Step 7: V7 API→页面验证

遍历每个 API，检查是否被至少一个页面消费。

```markdown
## V7 验证清单

对每个 API:
  □ 是否被至少一个页面操作调用？
  □ 如果是孤立 API → 是否真的需要？

输出格式:
  V7 验证报告:
    有消费者:
      - GET /plan/version/list → P7 版本列表 ✓
      - POST /plan/version → P5 版本编制, P7 版本列表（操作） ✓
      - PUT /version/{id}/submit → P6 版本详情 ✓

    孤立 API（需确认是否需要）:
      - GET /plan/node/list → 无页面直接调用
        说明: 可能是 P5 编制页面的弹窗查询用，需确认
```

### Step 8: 汇总审查报告

整合所有验证项，输出最终审查报告。

```markdown
# 设计审查报告

## 审查概览

| 验证项 | 结果 | 问题数 |
|--------|------|--------|
| V1 领域→表结构 | □ 通过 / □ 不通过 | X |
| V2 流程→API | □ 通过 / □ 不通过 | X |
| V3 页面→API | □ 通过 / □ 不通过 | X |
| V4 API→表结构 | □ 通过 / □ 不通过 | X |
| V5 流程→表结构 | □ 通过 / □ 不通过 | X |
| V6 领域→流程 | □ 通过 / □ 不通过 | X |
| V7 API→页面 | □ 通过 / □ 不通过 | X |

## 整体结论

- 审查结果: □ 全部通过 / □ 有条件通过 / □ 不通过
- 需修正问题数: X
- 可保留优化建议: Y

## 修正建议优先级

| 优先级 | 问题 | 影响 | 修正工作量 |
|--------|------|------|-----------|
| P0-阻塞 | [必须修复，否则无法编码] | 阻塞开发 | [估时] |
| P1-重要 | [建议修复，影响核心流程] | 功能不完整 | [估时] |
| P2-优化 | [可选优化，提升质量] | 不影响功能 | [估时] |
```

## 表结构评审清单

额外执行表结构 8 条铁律检查：

```markdown
| 编号 | 检查项 | 结果 |
|------|--------|------|
| T1 | 每张表都有 id(VARCHAR32) + {entity}_id(VARCHAR32) | □ |
| T2 | 每张表都有 create_by, create_time, update_by, update_time | □ |
| T3 | 每张表都有 is_del 软删除字段 | □ |
| T4 | 索引设计覆盖所有查询场景 | □ |
| T5 | 冗余字段都有明确使用理由 | □ |
| T6 | JSON 字段有明确格式约定 | □ |
| T7 | 表名符合规范: pm_{module}_{entity} | □ |
| T8 | 字段命名符合规范: 小写下划线，不用 isXxx | □ |
```

## 审查通过标准

| 条件 | 要求 |
|------|------|
| 全部通过 | V1-V7 全部通过 + T1-T8 全部通过 |
| 有条件通过 | V1-V7 有 P2 级问题 + T1-T8 全部通过 |
| 不通过 | V1-V7 有 P0/P1 级问题，或 T1-T8 有未通过项 |

有条件通过时，P2 级问题可在编码阶段修正，但必须在设计文档中标注。

## 使用方式

执行本 Skill 时，提供以下输入：

```markdown
请审查以下设计成果:

### 维度一（领域模型）
[粘贴维度一输出]

### 维度二（业务流程）
[粘贴维度二输出]

### 维度三（页面结构）
[粘贴维度三输出]

### 维度四（API 设计）
[粘贴维度四输出]

### 表结构设计
[粘贴表结构或 init.sql]
```

## 关联技能

- [[pm3-domain-analysis]] - 审查输入源之一
- [[pm3-flow-analysis]] - 审查输入源之一
- [[pm3-frontend-analysis]] - 审查输入源之一
- [[pm3-api-design-analysis]] - 审查输入源之一
