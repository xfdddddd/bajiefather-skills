---
name: pm3-overseas-design-workflow
description: |
  PM3 五维设计编排 Workflow。按功能→领域→流程→数据→API→差异分析→一致性验证顺序执行 PRD 分析。
  触发词：五维分析、维度驱动设计、PRD 全维度分析、workflow 执行、海外开发设计。
  适用于 PM3 微服务新模块的完整设计流程，每个阶段完成后暂停等待用户确认。
---

# PM3 五维设计编排 Workflow

## 目标

将 PRD 文档按五个维度 + 两个质量阶段逐步分析，每个阶段产出自动作为下一阶段输入。阶段采用**门禁模式**，上一阶段通过验证清单后才能进入下一阶段。

## 执行模式

- **全量模式**：从 Phase 0 执行到 Phase 7（默认）
- **增量模式**：`--from-phase 3` 从指定阶段开始，复用已有产出
- **单阶段模式**：`--only-phase 4` 仅执行单个阶段

## 阶段定义

### Phase 0: 需求输入确认

**输入**：PRD 文档路径
**产出**：分析范围确认

步骤：
1. 读取 PRD 文档
2. 确认模块名称和编码（如：海外开发管理 / overseadev）
3. 确认 output/ 目录结构
4. 确认 `dimension-driven-design-methodology.md` 位置作为规范参考

**门禁**：PRD 可读且包含功能章节

---

### Phase 1: 功能维度分析

**输入**：PRD 文档
**参考**：`pm3-function-analysis-pm3` skill
**产出**：`output/01-功能维度分析.md`

步骤：
1. 从 PRD 提取功能模块清单
2. 按 INVEST 原则拆解用户故事
3. 为每个功能编写验收标准（AC）
4. 生成功能矩阵（功能ID / 名称 / 优先级 / 关联PRD章节）
5. 识别功能依赖关系

**验证清单**：
- [ ] 每个 PRD 章节都有对应功能条目
- [ ] 每个功能都有可测试的验收标准（Given-When-Then 格式）
- [ ] 优先级标注清晰（P0/P1/P2）
- [ ] 模块编码已确定并贯穿后续维度
- [ ] 角色-功能权限矩阵覆盖全部角色

**门禁**：验证清单全部通过

**跨阶段检查**：功能模块 → PRD 章节 1:1 映射

---

### Phase 2: 领域维度分析

**输入**：PRD + Phase 1 产出
**参考**：`pm3-domain-analysis-pm3` skill
**产出**：`output/02-领域维度分析.md`

步骤：
1. 从功能故事识别聚合根
2. 划分限界上下文（标注系统表复用为外部上下文）
3. 定义领域事件和事件流
4. 设计聚合边界和不变性规则
5. 建立聚合根 → 后续 DB 表名的映射关系

**验证清单**：
- [ ] 每个聚合根有明确边界和职责
- [ ] 领域事件覆盖所有状态变更
- [ ] 系统表（pm_attachment、act_hi_* 等）识别为外部上下文
- [ ] 聚合根命名与 DB 表名映射清晰
- [ ] 核心域/支撑域/通用域分类已标注
- [ ] 领域服务定义已输出

**门禁**：验证清单全部通过

**跨阶段检查**：聚合根 → Phase 1 功能模块映射一致；外部上下文与 Phase 1 跨模块依赖一致

---

### Phase 3: 流程维度分析

**输入**：PRD + Phase 1 + Phase 2 产出
**参考**：`pm3-flow-analysis-pm3` skill
**产出**：`output/03-流程维度分析.md`

步骤：
1. 提取参与角色和职责
2. 绘制状态机（审批状态使用系统字典 APPROVAL_STATUS：0-草稿/1-审批中/2-审批完成/3-审批驳回；审批结论使用系统字典 APPROVAL_CONCLUSION：0-未定/1-通过/2-不通过）
3. 构建 API 时序图
4. 识别异常分支和处理策略
5. 标注 Activity 引擎集成点
6. 定义草稿/提交双流程模式

**验证清单**：
- [ ] 状态机完整（所有状态可达、有出口）
- [ ] API 时序覆盖所有业务场景
- [ ] 异常分支有处理策略
- [ ] 审批状态编码统一使用系统字典 APPROVAL_STATUS（0=草稿/1=审批中/2=审批完成/3=审批驳回）
- [ ] Activity 引擎集成点已标注
- [ ] 状态机使用 ASCII 可视化图输出
- [ ] 核心流程输出 BPMN 级别泳道图
- [ ] 输出用户旅程图（准备→发起→提交→审批→结果 5 阶段）

**门禁**：验证清单全部通过

**跨阶段检查**：状态机 → Phase 2 聚合根不变性规则一致；Activity 集成点与 Phase 2 外部上下文一致

---

### Phase 4: 数据维度分析

**输入**：Phase 2 聚合根 + Phase 3 流程 + PRD 字段
**参考**：`pm3-db-design` skill
**产出**：`output/04-数据维度分析.md` + `output/06-数据库设计.sql`

步骤：
1. 为每个聚合根设计数据库表
2. 定义字段类型、约束、默认值
3. 设计索引（≤ 5 个/表，覆盖查询场景）
4. 定义数据字典
5. 生成 DDL SQL 文件
6. 标注系统表复用（不创建独立表）

**验证清单**：
- [ ] 所有 PRD 字段有存储位置
- [ ] 每个表有主键 VARCHAR(32) + 业务主键 uk_
- [ ] 每个表有 6 个审计字段（create_by/create_time/update_by/update_time/is_del/remark）
- [ ] 索引覆盖所有查询场景且 ≤ 5
- [ ] 表名符合 pm_<模块>_<业务名> 规范（禁止 t_* 前缀）
- [ ] 字符集使用 utf8mb4_general_ci
- [ ] 附件复用 pm_attachment，不建独立表
- [ ] 审批记录复用 act_hi_*，不建独立表
- [ ] 审批状态字段使用 TINYINT，引用系统字典 APPROVAL_STATUS
- [ ] 每个表附带可执行 SQL 索引定义
- [ ] 区分系统字典与模块自建字典

**门禁**：验证清单全部通过

**跨阶段检查**：表结构 → Phase 2 聚合根 1:1 映射；无新增 Phase 2 未定义的表

---

### Phase 5: API 维度设计

**输入**：Phase 2 + Phase 3 + Phase 4 产出
**参考**：`pm3-api-contract` skill
**产出**：`output/05-API 维度设计.md`

步骤：
1. 从聚合根推导标准 CRUD API（/manage/list, /detail/{id}, /add, /manage/update, /delete）
2. 从业务流程推导业务 API
3. 定义 draft/submit 分离接口
4. 定义 init-data 表单初始化接口
5. 设计权限矩阵（模块.资源:操作 格式）
6. 定义错误码体系
7. 集成工作流接口（flow-instance, task-list）

**验证清单**：
- [ ] 每个资源有完整 CRUD 路径
- [ ] HTTP 方法全部 POST（禁止 RESTful 风格 GET/PUT/DELETE）
- [ ] draft/submit 分离
- [ ] 权限矩阵覆盖所有操作（含 attachment:upload, export, change, resubmit）
- [ ] 错误码编号区间：400xx校验 / 403xx权限 / 500xx系统
- [ ] 工作流接口已定义
- [ ] 核心 API 输出请求/响应契约
- [ ] 审批状态字段与 Phase 4 一致（APPROVAL_STATUS）

**门禁**：验证清单全部通过

**跨阶段检查**：API 资源 → Phase 4 表映射一致；权限矩阵 → Phase 1 角色矩阵一致

---

### Phase 6: 规范差异分析

**输入**：Phase 4 + Phase 5 产出
**参考**：`pm3-gap-analysis` skill
**产出**：`output/07-规范差异分析与整改计划.md`

步骤：
1. 读取数据维度和 API 维度产出
2. 对照 PM3 数据库规范和 API 规范逐条检查
3. 按 P0（阻塞）/ P1（重要）/ P2（优化）分级
4. 输出差异分析文档
5. 按 Phase A（DB）→ Phase B（API）→ Phase C（一致性）顺序制定整改计划

**验证清单**：
- [ ] 所有设计项已与 PM3 规范对比
- [ ] 差异项按 P0/P1/P2 分级
- [ ] 整改计划有明确执行顺序

**门禁**：验证清单全部通过

---

### Phase 7: 一致性交叉验证

**输入**：全部 5 个维度产出 + 差异分析 + 整改后文档
**参考**：`pm3-consistency-check` skill
**产出**：`output/08-一致性交叉验证报告.md`

步骤：
1. API 路径 ↔ 表名映射验证
2. 附件接口 ↔ pm_attachment business_type 验证
3. 工作流接口 ↔ Activity 引擎映射验证
4. 权限矩阵完整性验证
5. 状态码跨维度一致性验证
6. 聚合根 ↔ 表 ↔ 资源一致性验证
7. 错误码覆盖完整性验证
8. 输出一致性报告，标注发现的问题和修复情况

**验证清单**：
- [ ] 所有 API 有对应表
- [ ] 权限矩阵行数 = API 定义的权限数
- [ ] 状态编码在流程/数据/API 三文档中一致
- [ ] 错误码覆盖所有校验场景

**门禁**：发现问题已全部修复

---

## 系统字典约定

### 审批状态（系统已有字典）

**字典编码**：`APPROVAL_STATUS`
- `0` = 草稿
- `1` = 审批中
- `2` = 审批完成
- `3` = 审批驳回

### 审批结论（系统已有字典）

**字典编码**：`APPROVAL_CONCLUSION`
- `0` = 未定
- `1` = 通过
- `2` = 不通过

### 节点类型（模块自建字典）

**字典编码**：`plan_node_type`
- `level1_main` = 一级节点（主项）
- `level1_special` = 一级节点（专项）
- `level2` = 二级节点
- `level3` = 三级节点

### 版本类型（模块自建字典）

**字典编码**：`plan_version_type`
- `init` = 立项版
- `review` = 复审版
- `start` = 开工版
- `dynamic` = 动态版

### 计划类型（模块自建字典）

**字典编码**：`plan_plan_type`
- `overseas-level1` = 海外一级计划
- `overseas-dev` = 海外开发计划
- `overseas-eng` = 海外工程计划
- `overseas-trade` = 海外交易计划

> **注意**：
> 1. 系统已有字典（APPROVAL_STATUS、APPROVAL_CONCLUSION）必须直接引用，不得自行定义数值
> 2. 模块自建字典需在 Phase 4 数据维度中注册到 `platform_dict_data` 系统表
> 3. 所有文档中涉及上述字典值时，必须使用编码值，不得使用中文描述替代

---

## 跨阶段一致性检查

每个 Phase 的门禁必须包含对上一阶段产出的一致性验证：

| Phase | 一致性检查项 |
|-------|-------------|
| Phase 1 | 功能模块 → PRD 章节 1:1 映射 |
| Phase 2 | 聚合根 → Phase 1 功能模块 映射一致；外部上下文与 Phase 1 跨模块依赖一致 |
| Phase 3 | 状态机 → Phase 2 聚合根不变性规则一致；Activity 集成点与 Phase 2 外部上下文一致 |
| Phase 4 | 表结构 → Phase 2 聚合根 1:1 映射；审批状态字段使用系统字典 APPROVAL_STATUS |
| Phase 5 | API 资源 → Phase 4 表 映射一致；权限矩阵 → Phase 1 角色矩阵一致；审批状态编码与 Phase 4 一致 |
| Phase 6 | 差异分析 → Phase 4/Phase 5 产出逐项检查 |
| Phase 7 | 聚合根↔表↔API 资源三者一致性；审批状态编码在流程/数据/API 三文档中一致 |

---

## 多版本择优融合（可选阶段）

当使用多个模型并行产出版本时，可执行此阶段进行对比择优融合：

**触发条件**：`--multi-version-compare` 参数

**执行步骤**：
1. 对同一阶段的多个版本文档进行对比评估
2. 按以下维度打分（满分 10 分）：
   - D1: PM3 规范遵循度（20% 权重）
   - D2: 业务覆盖完整度（15% 权重）
   - D3: 产出质量（权限矩阵/错误码/契约等，15% 权重）
   - D4: 跨阶段一致性（10% 权重）
   - D5: 可读性与结构（5% 权重）
3. 识别每个版本独有亮点（建议融合项）
4. 选择最高分版本作为基础版本
5. 将其他版本独有亮点融合到基础版本
6. 生成最终融合版本，替换基础版本

**输出产物**：
- `output/00-XX版本对比评估报告.md`
- 更新后的 Phase 产出文档

---

## 表命名规范

| 元素 | 规范 | 示例 | 禁止 |
|------|------|------|------|
| 表名 | `pm_<模块编码>_<业务名>` | `pm_plan_node` | `t_plan_node` / `pm_overseaplan_node_library` |
| 主键 | `id` VARCHAR(32) | - | - |
| 业务主键索引 | `uk_<缩写>` | `uk_node_code` | - |
| 普通索引 | `idx_<缩写>` | `idx_node_type` | - |
| 字段名 | 小写下划线 | `node_name` | `nodeName` / `NodeName` |

> **注意**：禁止使用 `t_*` 前缀（非 PM3 规范）；模块编码使用连字符或下划线风格统一

---

## 阶段状态持久化

在 `output/.workflow-state.json` 中记录当前进度：

```json
{
  "project": "模块名称",
  "projectCode": "模块编码",
  "currentPhase": 0,
  "completedPhases": [],
  "outputDir": "output",
  "startedAt": "时间戳",
  "phases": {
    "1": { "status": "pending", "outputFile": "output/01-功能维度分析.md" }
  }
}
```

## 关联技能

- [[pm3-function-analysis-pm3]] — Phase 1 调用
- [[pm3-domain-analysis-pm3]] — Phase 2 调用
- [[pm3-flow-analysis-pm3]] — Phase 3 调用
- [[pm3-db-design]] — Phase 4 调用
- [[pm3-api-contract]] — Phase 5 调用
- [[pm3-gap-analysis]] — Phase 6 调用
- [[pm3-consistency-check]] — Phase 7 调用
- [[pm3-design-reviewer]] — 各阶段可选审查
