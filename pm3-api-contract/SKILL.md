---
name: pm3-api-contract
description: |
  PM3 API 契约设计 Skill。内嵌 PM3 API 规范：全部 POST/camelCase 资源名/draft-提交分离/权限矩阵。
  触发词：API 设计、接口设计、API 契约、接口文档、PM3 API、REST API、权限矩阵、错误码设计。
  适用于 PM3 微服务新模块的 API 接口设计，整合 CRUD/业务/页面专用接口。
---

# PM3 API 契约设计 Skill

## 目标

基于领域模型、业务流程、页面结构和数据表设计，推导并定义符合 PM3 规范的完整 API 接口契约。

## PM3 API 规范（强制）

### 1. 路径格式

基础路径：`/api/{service-name}/{resource}`

| 操作 | 路径格式 | 示例 |
|------|---------|------|
| 列表查询 | `/{resource}/manage/list` | `/opportunityApplication/manage/list` |
| 详情查询 | `/{resource}/detail/{id}` | `/opportunityApplication/detail/{id}` |
| 新增（草稿） | `/{resource}/draft` | `/opportunityApplication/draft` |
| 更新 | `/{resource}/manage/update` | `/opportunityApplication/manage/update` |
| 删除 | `/{resource}/delete` | `/opportunityApplication/delete` |
| 提交审批 | `/{resource}/submit/{id}` | `/opportunityApplication/submit/{id}` |
| 表单初始化 | `/{resource}/init-data` | `/opportunityApplication/init-data` |
| 导出 | `/{resource}/export` | `/opportunityApplication/export` |

### 2. HTTP 方法

**全部使用 POST**（禁止使用 RESTful 语义化方法 GET/PUT/DELETE）。
- 查询接口：POST（参数在请求体中）
- 变更接口：POST
- 导出接口：POST（非 GET）

> **注意**：禁止使用 GET/PUT/DELETE 等 RESTful 风格，这是 PM3 强制规范

### 3. 资源命名

- 使用 **camelCase 单数**（非 kebab-case 复数）
- 示例：`opportunityApplication`、`preprojectApplication`、`initiationApplication`

### 4. 草稿/提交分离

- **/draft**：保存草稿，不触发审批流程，校验较弱
- **/submit/{id}**：提交审批，触发审批流程，严格校验

### 5. 表单初始化接口

- **/init-data**：返回表单默认值和下拉选项数据
- 用于创建页面初始化

### 6. 权限编码规范

格式：`{模块编码}.{资源}:{操作}`

示例：
```
overseadev.opportunity:view
overseadev.opportunity:draft
overseadev.opportunity:update
overseadev.opportunity:delete
overseadev.opportunity:submit
overseadev.opportunity:attachment:upload
overseadev.opportunity:export
overseadev.opportunity:change
overseadev.opportunity:resubmit
```

### 7. 工作流接口

每个审批资源需集成以下工作流接口：
- `/{resource}/flow-instance` — 查询审批流程实例
- `/{resource}/task-list` — 查询待办任务列表

### 8. 错误码编号区间

| 类别 | 编号区间 | 示例 |
|------|---------|------|
| 校验错误 | 40001~40099 | 40001 MISSING_FIELD |
| 权限/状态 | 40301~40399 | 40301 APPLICATION_IN_APPROVAL |
| 系统错误 | 50001~50099 | 50001 BPM_SERVICE_UNAVAILABLE |

## 设计步骤

### Step 1: 从聚合根推导标准 CRUD API

对每个聚合根生成以下接口：

```yaml
资源: OpportunityApplication
CRUD 接口:
  - POST /api/pm-overseas/v3/opportunityApplication/manage/list
    说明: 分页查询列表
    权限: overseadev.opportunity:view

  - POST /api/pm-overseas/v3/opportunityApplication/detail/{id}
    说明: 查询详情（含子实体）
    权限: overseadev.opportunity:view

  - POST /api/pm-overseas/v3/opportunityApplication/draft
    说明: 保存草稿
    权限: overseadev.opportunity:draft

  - POST /api/pm-overseas/v3/opportunityApplication/manage/update
    说明: 更新
    权限: overseadev.opportunity:update

  - POST /api/pm-overseas/v3/opportunityApplication/delete
    说明: 删除
    权限: overseadev.opportunity:delete

  - POST /api/pm-overseas/v3/opportunityApplication/submit/{id}
    说明: 提交审批
    权限: overseadev.opportunity:submit

  - POST /api/pm-overseas/v3/opportunityApplication/init-data
    说明: 表单初始化数据
    权限: overseadev.opportunity:view

  - POST /api/pm-overseas/v3/opportunityApplication/export
    说明: 导出
    权限: overseadev.opportunity:export
```

### Step 2: 从业务流程推导业务 API

识别超出 CRUD 的接口：

- **评审接口**：评审记录批量提交、评审回复
- **MDM 同步接口**：主数据推送、同步日志查询
- **版本管理接口**：版本查询、版本对比
- **选择器接口**：数据选择、搜索

### Step 3: 定义请求/响应契约

对每个 API 定义：

```yaml
API: POST /api/pm-overseas/v3/opportunityApplication/manage/list
请求参数:
  - 字段: pageNum
    类型: Integer
    必填: true
    说明: 页码
  - 字段: pageSize
    类型: Integer
    必填: true
    说明: 每页条数
  - 字段: projectName
    类型: String
    必填: false
    说明: 项目名称（模糊搜索）
  - 字段: approvalStatus
    类型: Integer
    必填: false
    说明: 审批状态

响应参数:
  - 字段: total
    类型: Long
    说明: 总记录数
  - 字段: list
    类型: Array
    说明: 数据列表
```

### Step 4: 设计权限矩阵

格式：行 = 权限编码，列 = 角色

```markdown
| 资源 | 权限编码 | 开发人员 | 分公司负责人 | 评审部门 | 管理层 | 系统 |
|------|---------|---------|------------|---------|--------|------|
| 机会申请 | overseadev.opportunity:view | ✓ | ✓ | | ✓ | |
| 机会申请 | overseadev.opportunity:draft | ✓ | | | | |
| ... | ... | ... | ... | ... | ... | ... |
```

**注意**：每个资源的权限行必须覆盖所有操作，包括：
- view / draft / update / delete / submit
- attachment:upload / export / change / resubmit

### Step 5: 定义错误码体系

按业务场景定义错误码：

```yaml
校验错误:
  40001 MISSING_FIELD: 必填字段为空
  40002 INVALID_DATE: 日期校验失败
  40003 INVALID_DEVELOPMENT_TYPE: 开发类型不合法
  ...

权限/状态:
  40301 APPLICATION_IN_APPROVAL: 单据审批中不允许操作
  ...

系统错误:
  50001 BPM_SERVICE_UNAVAILABLE: 审批流引擎不可用
  50002 CALLBACK_DATA_MISMATCH: 审批回调数据不一致
  ...
```

### Step 6: 定义工作流集成接口

```yaml
工作流接口:
  - POST /api/pm-overseas/v3/opportunityApplication/flow-instance
    说明: 查询审批流程实例信息
    入参: apply_no
    返回: 流程实例状态、当前节点

  - POST /api/pm-overseas/v3/opportunityApplication/task-list
    说明: 查询审批任务列表
    入参: processInstanceId
    返回: 任务清单、处理人
```

## 验证清单

设计完成后逐项检查：

- [ ] 所有资源路径使用 camelCase 单数
- [ ] **所有接口使用 POST 方法（禁止 RESTful 风格 GET/PUT/DELETE）**
- [ ] 每个资源有 /manage/list 和 /detail/{id}
- [ ] 每个资源有 /draft + /submit/{id} 分离
- [ ] 每个资源有 /init-data 初始化接口
- [ ] 导出接口使用 POST（非 GET）
- [ ] **必须输出 API 清单汇总表**
- [ ] **核心 API 必须输出请求/响应契约**
- [ ] 权限编码格式：`{模块}.{资源}:{操作}`
- [ ] **权限矩阵覆盖所有角色×操作（含 attachment:upload、export、change、resubmit、close）**
- [ ] 工作流接口已定义（flow-instance、task-list）
- [ ] 错误码编号区间正确（400xx/403xx/500xx）
- [ ] 每个 API 有对应数据库表
- [ ] 没有孤立 API（每个 API 至少被一个流程或页面消费）

## 输出格式

1. **API 清单汇总表**（必须）：

| API | 路径 | 说明 | 权限 |
|-----|------|------|------|
| 列表查询 | POST /api/pm-{module}/v3/{resource}/manage/list | 分页查询 | {resource}:list |

2. **核心 API 请求/响应契约**（必须）：

对每个核心 API 定义：
- 请求参数表（字段、类型、必填、说明）
- 响应参数表（字段、类型、说明）
- 业务规则

3. **权限矩阵**（必须覆盖所有角色×操作）：

| 资源 | 权限编码 | 角色 A | 角色 B | 角色 C |
|------|---------|:---:|:---:|:---:|
| nodeLibrary | module.nodeLibrary:view | ✓ | ✓ | ✓ |

> 权限矩阵必须覆盖所有操作，含 attachment:upload、export、change、resubmit、close

4. **API 维度设计文档**：`output/05-API 维度设计.md`
   - API 清单汇总表
   - 核心 API 契约
   - 权限矩阵
   - 错误码体系
   - 工作流接口定义

## 关联技能

- [[pm3-db-design]] — 输入：表结构定义
- [[pm3-domain-analysis-pm3]] — 输入：聚合根清单
- [[pm3-flow-analysis-pm3]] — 输入：业务流程
- [[pm3-gap-analysis]] — 后续：规范差异检查
- [[pm3-consistency-check]] — 后续：权限/API 一致性验证
- [[pm3-frontend-analysis]] — 输入：页面操作需求
