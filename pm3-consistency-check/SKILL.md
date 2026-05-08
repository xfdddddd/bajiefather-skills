---
name: pm3-consistency-check
description: |
  PM3 一致性交叉验证 Skill。跨文档验证 API↔表↔权限↔状态的完整性。
  触发词：一致性检查、交叉验证、文档一致性、API 表对照、权限完整性、Phase C。
  适用于五维设计完成后，对全部设计文档做交叉一致性验证。
---

# PM3 一致性交叉验证 Skill

## 目标

对全部五维设计产出做跨文档交叉验证，确保 API 路径与表名、权限矩阵与接口定义、状态编码在各维度之间完全一致。

## 前置条件

必须已完成以下文档：
- `output/04-数据维度分析.md`
- `output/05-API 维度设计.md`
- `output/07-规范差异分析与整改计划.md`（如有整改，使用整改后文档）

## 验证项

### V1: API 路径 ↔ 表名映射

对每个 API 资源：
- [ ] API 资源路径对应数据库表名
- [ ] API 中的业务字段在对应表中可找到
- [ ] API 中的关联字段有对应的关联表

检查方法：
```
API 资源 /opportunityApplication → 表 pm_overseadev_opportunity_application
API 资源 /preprojectApplication  → 表 pm_overseadev_preproject_application
API 参数 applyNo                 → 表字段 apply_no
```

### V2: 附件接口 ↔ pm_attachment 映射

对每个附件上传接口：
- [ ] business_type 值已定义且在各模块间不冲突
- [ ] 附件类型列表与业务需求一致
- [ ] 接口参数与 pm_attachment 表字段对应

### V3: 工作流接口 ↔ Activity 引擎映射

对每个工作流接口：
- [ ] businessKey 统一使用 apply_no（非 id）
- [ ] flow-instance 查询 act_hi_procinst
- [ ] task-list 查询 act_ru_task

### V4: 命名一致性

跨文档检查同一字段的命名：
- [ ] 数据库用 snake_case（apply_no），API 用 camelCase（applyNo）
- [ ] 申请单号字段在所有文档中统一为 apply_no（非 application_no）
- [ ] 项目号字段统一为 project_no

### V5: 权限矩阵完整性

对比 API 定义的权限和权限矩阵：
- [ ] 权限矩阵行数 = API 中定义的权限编码数
- [ ] 每个资源的 view/draft/update/delete/submit 权限行存在
- [ ] 每个资源的 attachment:upload/export/change/resubmit 权限行存在
- [ ] 角色列覆盖所有业务角色

### V6: 状态码一致性

跨流程/数据/API 三文档检查：
- [ ] 审批状态编码统一使用系统字典 APPROVAL_STATUS（0=草稿/1=审批中/2=审批完成/3=审批驳回）
- [ ] 审批结论编码统一使用系统字典 APPROVAL_CONCLUSION（0=未定/1=通过/2=不通过）
- [ ] 评审状态编码统一：未评审/已评审(Y)/已评审(P)/已评审(N)/已评审(NA)

### V7: 聚合根 ↔ 表 ↔ 资源映射

对每个聚合根：
- [ ] 有对应数据库表
- [ ] 有对应 API 资源
- [ ] 三者名称和业务含义一致
- [ ] 无 Phase N 新增但 Phase N-1 未定义的表或 API
- [ ] 聚合根→表→API 资源三者数量一致

### V8: 错误码覆盖完整性

对每个 API 校验场景：
- [ ] 有对应错误码定义
- [ ] 错误码编号在正确区间（400xx/403xx/500xx）
- [ ] 错误码无重复使用

### V9: 字典值一致性

跨数据/API 文档检查：
- [ ] 项目类型字典值一致（WIND/PV/STORAGE）
- [ ] 业务模式字典值一致（BROWNFIELD/SEMI_GREENFIELD/GREENFIELD/EPC）
- [ ] 阶段字典值一致（OPP/PRE/INIT/REVIEW）
- [ ] 风险排查字典值一致（Y/P/N/NA）

## 执行步骤

### Step 1: 建立资源-表-权限映射表

```markdown
| 资源 ID | API 路径 | 对应表 | API 中使用的字段 | 表中对应字段 | 权限数 | 矩阵行数 |
|---------|---------|--------|----------------|-----------|--------|---------|
| R01     | /opportunityApplication | pm_overseadev_opportunity_application | applyNo | apply_no | N | N |
```

### Step 2: 逐项执行 V1-V9 验证

对每个验证项记录：
- 检查结果（✅ / ❌）
- 如不通过，描述具体差异

### Step 3: 汇总问题和整改建议

按严重度汇总：
- 必须修复的问题（命名不一致、缺失映射）
- 可接受的差异（选择器使用语义化路径）

## 输出格式

1. **一致性交叉验证报告**：`output/08-一致性交叉验证报告.md`
   - 资源-表映射表
   - 各验证项结果
   - 发现的问题和整改记录
   - 最终验证结论

## 验证清单

- [ ] V1: 所有 API 有对应表
- [ ] V2: 附件 business_type 定义清晰
- [ ] V3: 工作流 businessKey 统一
- [ ] V4: 字段命名跨文档一致
- [ ] V5: 权限矩阵完整性
- [ ] V6: 状态码三文档一致
- [ ] V7: 聚合根-表-资源映射完整
- [ ] V8: 错误码覆盖所有场景
- [ ] V9: 字典值跨文档一致

## 关联技能

- [[pm3-gap-analysis]] — 前置：差异分析整改后
- [[pm3-overseas-design-workflow]] — 被 Phase 7 调用
- [[pm3-design-reviewer]] — 可选补充审查
