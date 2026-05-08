---
name: pm3-dimension-workflow
description: |
  PM3 五维设计编排 Skill（分块加载版）。按功能→领域→流程→数据→API→差异分析→一致性验证顺序执行 PRD 分析。
  核心改进：通过 prd_chunker.py 将大 PRD 拆分为分块，每阶段仅加载 phase-context.json 定义的相关分块，避免上下文溢出。
  每个阶段完成后暂停等待用户确认，支持全量/增量/单阶段三种执行模式。
  触发词：五维分析、维度驱动设计、PRD 全维度分析、workflow 执行、开始分析、分块分析。
  适用于 PM3 微服务架构下从 PRD 到完整技术设计的全流程转化。
compatibility:
  tools: [Read, Write, Bash, Agent, AskUserQuestion]
  requires: [prd_chunker.py, workflow_runner.py, phase-context.json]
  optional_deps: []
---

# PM3 五维设计编排（分块加载版）

## 概述

本 Skill 实现**分块加载 + 渐进式分析**的五维设计编排。核心改进：

1. **PRD 自动分块**：首次运行时自动调用 `prd_chunker.py` 拆分 PRD
2. **按需加载**：每个 Phase 仅读取 `phase-context.json` 定义的相关分块
3. **阶段门禁**：上一阶段完成后，才能进入下一阶段
4. **状态追踪**：`.workflow-state.json` 记录每个阶段的执行状态

## 核心原则

1. **绝不加载整份 PRD**：每个 Phase 仅读取 `phase-context.json` 中 `chunks` 数组定义的分块文件
2. **严格顺序**：Phase 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8，不可跳跃
3. **产出复用**：已完成的阶段产出直接复用，不重复执行
4. **分块完整性**：加载的分块内容必须连续覆盖，不可缺失

## 工作流架构

```
PRD 文档 ──[prd_chunker.py]──▶ output/chunks/ (N 个分块文件)
                                    │
                                    ▼
                          phase-context.json (Phase→分块映射)
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────┐
│  Phase 0: 需求确认    ← 加载 4-5 个分块    (~1-2K tokens)       │
│  Phase 1: 功能分析    ← 加载 15-25 个分块  (~25-53K tokens)     │
│  Phase 2: 领域分析    ← 加载 10-20 个分块  (~25-40K tokens)     │
│  Phase 3: 流程分析    ← 加载 10-19 个分块  (~25-47K tokens)     │
│  Phase 4: 数据分析    ← 加载 15-23 个分块  (~30-51K tokens)     │
│  Phase 5: API 设计    ← 加载 15-26 个分块  (~25-52K tokens)     │
│  Phase 6: 数据库设计  ← 0 个分块，依赖 Phase 4 产出              │
│  Phase 7: 规范差异    ← 0 个分块，依赖 Phase 1-5 产出            │
│  Phase 8: 一致性验证  ← 0 个分块，依赖 Phase 1-6 产出            │
└────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                          output/01~08-*.md (9 个产出文件)
```

## 执行协议

### 触发方式

用户通过以下任一方式触发：
- `/pm3-dimension-workflow`（默认全量模式）
- `/pm3-dimension-workflow --from-phase N`（从第 N 阶段开始）
- `/pm3-dimension-workflow --only-phase N`（仅执行第 N 阶段）
- 自然语言触发词：「五维分析」「维度驱动设计」「PRD 全维度分析」「workflow 执行」「开始分析」「分块分析」

### 阶段交互协议

```
[Phase 开始]
  ↓
1. 确认 PRD 已分块（若未分块，自动执行 prd_chunker.py）
2. 读取 phase-context.json，确定本 Phase 需要哪些分块
3. 逐个读取分块文件（output/chunks/xxx.md）
4. 基于分块内容 + 前置 Phase 产出，执行分析
5. 输出到 output/ 目录对应文件
6. 执行验证清单
7. [暂停] 展示阶段摘要
   ├── 通过 → 用户回复「继续」→ 进入下一阶段
   ├── 修改 → 用户指出问题 → 修正后重新验证 → 继续
   ├── 跳过 → 跳过本阶段 → 进入下一阶段
   └── 中止 → 终止整个 Workflow
[Phase 结束]
```

---

## Phase 定义

### Phase 0: 需求输入确认

**输入**：PRD 文档路径
**读取的分块**：`phase-context.json` → `phases.0.chunks`（通常 4-5 个分块）

**执行步骤**：
1. 确认项目目录下存在以下文件：
   - PRD 源文件
   - `prd_chunker.py`、`workflow_runner.py`、`phase-context.json`
2. 若 `output/chunks/` 目录不存在，执行：
   ```
   Bash: python3 prd_chunker.py <PRD文件名> ./output
   ```
3. 读取 `output/section-index.json`，确认分块数量和结构
4. 确认模块名称和模块编码（从 PRD 标题推导）
5. 确认 `output/` 目录存在
6. 初始化 `.workflow-state.json`：
   ```json
   {
     "project": "{模块名称}",
     "projectCode": "{模块编码}",
     "currentPhase": 0,
     "completedPhases": [],
     "outputDir": "output",
     "startedAt": "{时间戳}"
   }
   ```
7. 向用户展示分析范围确认信息

**门禁条件**：PRD 已分块且包含功能章节
**产出**：`output/.workflow-state.json`（初始化）

---

### Phase 1: 功能维度分析

**输入**：PRD 分块（`phase-context.json` → `phases.1.chunks`）
**读取策略**：逐个读取分块文件，每个分块作为一个 Read 工具调用

**执行步骤**：
1. 读取 `phase-context.json` 中 `phases.1.chunks` 数组，得到分块文件列表
2. **逐个读取分块文件**：
   ```
   Read(output/chunks/08-功能清单.md)
   Read(output/chunks/09-角色定义.md)
   Read(output/chunks/11-全局说明.md)
   ...（按 phase-context.json 中 chunks 数组的顺序）
   ```
3. 基于分块内容，提取所有功能模块和子功能
4. 按功能维度模板生成 YAML 功能矩阵
5. 每个功能编写用户故事（作为[角色]，我需要[功能]，以便[价值]）
6. 为每个功能编写可验证的验收标准
7. 标注优先级（P0/P1/P2）和关联 PRD 章节（分块编号）

**验证清单**：
- [ ] 每个 PRD 分块中的功能章节都有对应的功能条目
- [ ] 每个功能都有明确的验收标准（可测试）
- [ ] 优先级标注清晰（P0 为核心，P1 为重要，P2 为扩展）

**门禁条件**：验证清单全部通过
**产出**：`output/01-功能维度分析.md`

---

### Phase 2: 领域维度分析

**输入**：PRD 分块（`phase-context.json` → `phases.2.chunks`）+ Phase 1 产出
**读取策略**：先读 Phase 1 产出，再逐个读取分块文件

**执行步骤**：
1. 读取 `output/01-功能维度分析.md`
2. 读取 `phase-context.json` 中 `phases.2.chunks` 数组
3. **逐个读取分块文件**
4. 从功能维度推导业务对象
5. 识别限界上下文
6. 定义聚合根（名称、职责、实体组成、领域事件、不变式）
7. 定义防腐层（上游依赖、下游被依赖）

**验证清单**：
- [ ] 每个聚合根都有明确的边界和职责
- [ ] 实体关系符合「聚合内强一致，聚合间最终一致」原则
- [ ] 领域事件覆盖了所有状态变更场景
- [ ] 防腐层定义了清晰的上下游契约

**门禁条件**：验证清单全部通过
**产出**：`output/02-领域维度分析.md`

---

### Phase 3: 流程维度分析

**输入**：PRD 分块（`phase-context.json` → `phases.3.chunks`）+ Phase 1/2 产出
**读取策略**：先读前置产出，再逐个读取分块文件（重点关注包含"流程"/"审批"的分块）

**执行步骤**：
1. 读取 `output/01-功能维度分析.md` + `output/02-领域维度分析.md`
2. 读取 `phase-context.json` 中 `phases.3.chunks` 数组
3. **逐个读取分块文件**
4. 从业务流程和状态变更描述提取流程
5. 定义状态机（初始状态、状态列表、状态流转）
6. 定义 API 时序（调用方→被调用方→API→入参→出参）
7. 定义异常分支（场景→处理方式→返回码）

**验证清单**：
- [ ] 所有状态都可达（从初始状态能通过某条路径到达）
- [ ] 所有状态都有出口（除非是真正的终止状态）
- [ ] 每个状态流转都有明确的触发条件
- [ ] API 时序覆盖了完整的业务场景

**门禁条件**：验证清单全部通过
**产出**：`output/03-流程维度分析.md`

---

### Phase 4: 数据维度分析

**输入**：Phase 2/3 产出 + PRD 分块（`phase-context.json` → `phases.4.chunks`）
**读取策略**：先读前置产出，再逐个读取分块文件（重点关注包含"字段"/"列表"/"查询条件"的分块）

**执行步骤**：
1. 读取 `output/02-领域维度分析.md` + `output/03-流程维度分析.md`
2. 读取 `phase-context.json` 中 `phases.4.chunks` 数组
3. **逐个读取分块文件**
4. 为每个聚合根推导表结构
5. 定义字段映射（PRD 字段 → 技术字段，类型、长度、可空、默认值、业务规则）
6. 设计表（表名、表说明、主键策略、字段列表、索引设计、外键约束）
7. 定义字典（字典编码、字典名称、字典项）
8. 生成 DDL SQL 脚本

**验证清单**：
- [ ] 每个字段都有明确的业务来源（PRD 分块中的字段或技术需求）
- [ ] 每个表都有主键、业务主键、软删除字段、审计字段
- [ ] 索引覆盖了所有查询场景（列表查询、详情查询、关联查询）
- [ ] 字典值与 PRD 分块内容保持一致
- [ ] 字段类型选择合理（VARCHAR 长度、数值精度、日期类型）

**门禁条件**：验证清单全部通过
**产出**：`output/04-数据维度分析.md` + `output/06-数据库设计.sql`

---

### Phase 5: API 维度设计

**输入**：Phase 2/3/4 产出 + PRD 分块（`phase-context.json` → `phases.5.chunks`）
**读取策略**：分批加载。第一批读取全局类分块（架构/角色/全局说明），第二批读取功能性需求分块

**执行步骤**：
1. 读取 `output/02-领域维度分析.md` + `output/03-流程维度分析.md` + `output/04-数据维度分析.md`
2. 读取 `phase-context.json` 中 `phases.5.chunks` 数组
3. **分批读取分块文件**：
   - 第一批：全局类分块（包含"架构"/"角色"/"全局说明"/"功能清单"的分块）
   - 第二批：功能性需求分块（包含具体功能逻辑的分块）
4. 从聚合根推导基础 CRUD API
5. 从流程维度推导业务 API
6. 从 PRD 页面操作推导页面专用 API
7. 定义权限矩阵（角色→权限列表）
8. 定义入参出参 Schema（含校验规则）

**验证清单**：
- [ ] 每个 PRD 页面操作都有对应的 API
- [ ] 每个 API 都有明确的权限编码
- [ ] 入参校验规则覆盖了所有必填项和格式限制
- [ ] 出参字段满足了 PRD 页面展示需求
- [ ] 敏感操作（增删改）都记录了审计日志

**门禁条件**：验证清单全部通过
**产出**：`output/05-API 维度设计.md`

---

### Phase 6: 数据库设计

**输入**：Phase 4 产出（`output/04-数据维度分析.md`）
**读取的分块**：无（不读取 PRD 分块）

**执行步骤**：
1. 读取 `output/04-数据维度分析.md`
2. 优化表设计，确保符合 PM3 数据库规范
3. 完善 DDL SQL 文件，确保包含：
   - 字符集（utf8mb4）
   - 审计字段（created_at, updated_at, deleted_at, created_by, updated_by）
   - 索引设计
4. 输出最终 DDL SQL 文件

**门禁条件**：DDL SQL 语法正确
**产出**：`output/06-数据库设计.sql`（若 Phase 4 未生成则在此生成）

---

### Phase 7: 规范差异分析与整改计划

**输入**：Phase 1-5 全部产出
**读取的分块**：无（不读取 PRD 分块）

**执行步骤**：
1. 读取 `output/01~05-*.md` 全部 5 个维度分析文件
2. 对比 PM3 规范（内嵌知识库），按 P0/P1/P2 分级
3. 生成整改计划

**门禁条件**：无（审查阶段）
**产出**：`output/07-规范差异分析与整改计划.md`

---

### Phase 8: 一致性交叉验证

**输入**：Phase 1-6 全部产出
**读取的分块**：无（不读取 PRD 分块）

**执行步骤**：
1. 读取 `output/` 下全部 7 个分析文件
2. 执行跨维度一致性检查：
   - 功能维度 ↔ API 维度：功能点与接口一一对应
   - 领域维度 ↔ 数据维度：聚合根与表一一对应
   - 流程维度 ↔ 数据维度：状态值与 status 字段枚举一致
   - API 维度 ↔ 功能维度：权限编码与角色对应
3. 输出不一致项和修复建议
4. 更新 `.workflow-state.json` 标记 Workflow 完成

**检查项**：
- [ ] 功能维度与 API 维度的功能点一致
- [ ] 领域维度的聚合根与数据维度的表对应
- [ ] 流程维度的状态与数据维度的 status 字段一致
- [ ] API 维度的权限与功能维度的角色一致

**门禁条件**：无（审查阶段，即使发现不一致也完成报告）
**产出**：`output/08-一致性交叉验证报告.md`

---

## 分块加载操作指南

### 核心操作：如何读取分块

**每个 Phase 开始时，严格按以下步骤加载分块内容：**

```
# Step 1: 读取 phase-context.json，获取本阶段需要的分块列表
Read(phase-context.json) → 提取 phases.{N}.chunks 数组

# Step 2: 逐个读取分块文件（每个分块一个 Read 调用）
Read(output/chunks/{分块文件名1}.md)
Read(output/chunks/{分块文件名2}.md)
Read(output/chunks/{分块文件名3}.md)
...

# Step 3: 将所有分块内容合并为上下文，执行分析
```

**禁止操作**：
- ❌ 禁止读取整份 PRD 源文件
- ❌ 禁止跳过 phase-context.json 直接猜测需要哪些分块
- ❌ 禁止在单个 Read 调用中读取超过 500 行的分块文件

### 分块加载示例

以 Phase 2（领域维度分析）为例：

```
1. 读取 phase-context.json
   → phases.2.chunks = ["07-业务整体架构.md", "08-功能清单.md", ...]

2. 逐个读取分块：
   Read(output/chunks/07-业务整体架构.md)
   Read(output/chunks/08-功能清单.md)
   Read(output/chunks/09-角色定义.md)
   Read(output/chunks/11-全局说明.md)
   ...

3. 合并所有分块内容，执行领域分析
```

---

## 工作流状态管理

`.workflow-state.json` 完整结构：

```json
{
  "project": "海外业务计划管理",
  "projectCode": "overseas-plan",
  "prdPath": "海外业务计划管理.md",
  "currentPhase": 3,
  "completedPhases": [0, 1, 2],
  "outputDir": "output",
  "startedAt": "2026-04-27T10:00:00+08:00",
  "phaseContextFile": "phase-context.json",
  "chunksDir": "output/chunks",
  "phases": {
    "1": {
      "status": "completed",
      "outputFile": "output/01-功能维度分析.md",
      "validationPassed": true,
      "completedAt": "2026-04-27T10:15:00+08:00",
      "chunksLoaded": 25,
      "estimatedTokens": 53084
    }
  }
}
```

## 执行模式

### 全量模式（默认）

```
/pm3-dimension-workflow
```

从 Phase 0 执行到 Phase 8，无跳过。

### 增量模式

```
/pm3-dimension-workflow --from-phase 3
```

检查 `.workflow-state.json`，从 Phase 3 开始，复用 Phase 0~2 的已有产出。

### 单阶段模式

```
/pm3-dimension-workflow --only-phase 4
```

仅执行 Phase 4，假设其他阶段已完成。

## 输出文件规范

所有产出统一输出到 `output/` 目录：

| 文件 | 对应阶段 | 内容 |
|------|---------|------|
| `01-功能维度分析.md` | Phase 1 | 功能矩阵、用户故事、验收标准 |
| `02-领域维度分析.md` | Phase 2 | 限界上下文、聚合根、领域事件、防腐层 |
| `03-流程维度分析.md` | Phase 3 | 状态机、API 时序、异常分支 |
| `04-数据维度分析.md` | Phase 4 | 表设计、字段映射、索引、字典 |
| `05-API 维度设计.md` | Phase 5 | CRUD API、业务 API、权限矩阵 |
| `06-数据库设计.sql` | Phase 6 | DDL 脚本 |
| `07-规范差异分析与整改计划.md` | Phase 7 | 跨规范差异检查 |
| `08-一致性交叉验证报告.md` | Phase 8 | 跨维度一致性检查结果 |
| `.workflow-state.json` | 全部 | Workflow 执行状态 |

---

## 与现有 Skill 的关系

本 Workflow 是**编排型 Skill**，管理分块加载和阶段执行：

| 组件 | 在 Workflow 中的角色 |
|------|-------------------|
| `prd_chunker.py` | Phase 0 自动执行，将 PRD 拆分为分块文件 |
| `phase-context.json` | 定义每个 Phase 需要加载哪些分块（配置源） |
| `workflow_runner.py` | 可选的命令行辅助工具，用于查看状态和加载上下文 |
| `pm3-function-analysis` | Phase 1 可参考其解析步骤 |
| `pm3-domain-analysis` | Phase 2 可参考其解析步骤 |
| `pm3-flow-analysis` | Phase 3 可参考其解析步骤 |
| `pm3-api-design-analysis` | Phase 5 可参考其解析步骤 |

当需要完整的设计转化时，触发本 Workflow。
