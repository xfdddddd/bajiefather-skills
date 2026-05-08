---
name: pm3-api-design-analysis
description: |
  四维拆解法——维度四：API 设计整合层。当用户已完成领域模型、业务流程、页面结构分析，
  需要将其整合为完整 API 接口设计时触发。
  专门用于从前三维的产出推导 API 接口，包括 CRUD 基础接口、业务流程 API、页面专用 API。
  触发词：API 设计、接口整合、REST API、接口契约、请求响应定义、API 列表。
  适用于 PM3 后端 API 架构设计、接口文档生成、API 追溯映射。
---

# PM3 API 设计整合 Skill（维度四）

## 目标

将维度一（领域模型）、维度二（业务流程）、维度三（页面结构）的产出整合为完整的 API 接口设计。维度四不是从零设计 API，而是从已有分析推导 API。

## 前置条件

执行本 Skill 前，必须已完成：
- 维度一：领域模型分析（聚合根清单、实体关系图）
- 维度二：业务流程分析（流程清单、流程-数据映射表）
- 维度三：页面结构分析（页面清单、页面操作清单）

## 解析步骤

### Step 1: 从聚合根推导基础 CRUD API

对每个聚合根生成标准 CRUD 接口：

```yaml
CRUD 接口生成规则:
  对每个聚合根 {Entity}:
    - 方法: GET
      路径: /api/{service-name}/v3/{resource}/list
      说明: 分页查询列表
      入参: {Entity}QueryParam (基于实体属性)
      出参: RestResponse<PageResult<{Entity}DTO>>

    - 方法: GET
      路径: /api/{service-name}/v3/{resource}/{id}
      说明: 根据 ID 查询详情
      出参: RestResponse<{Entity}VO>

    - 方法: GET
      路径: /api/{service-name}/v3/{resource}/{id}/detail
      说明: 查询详情（含子实体，用于详情页）
      出参: RestResponse<{Entity}DetailVO>

    - 方法: POST
      路径: /api/{service-name}/v3/{resource}
      说明: 新增
      入参: {Entity}AddParam
      出参: RestResponse<{Entity}VO>

    - 方法: PUT
      路径: /api/{service-name}/v3/{resource}/{id}
      说明: 修改
      入参: {Entity}EditParam
      出参: RestResponse<Boolean>

    - 方法: DELETE
      路径: /api/{service-name}/v3/{resource}/{id}
      说明: 删除
      出参: RestResponse<Boolean>

  输出格式:
    聚合根列表:
      - 聚合根: 计划版本
        CRUD:
          - GET    /api/pm-overseas/v3/plan/version/list        → 分页查询
          - GET    /api/pm-overseas/v3/plan/version/{id}        → 查询详情
          - GET    /api/pm-overseas/v3/plan/version/{id}/detail → 详情（含节点）
          - POST   /api/pm-overseas/v3/plan/version             → 创建版本
          - PUT    /api/pm-overseas/v3/plan/version/{id}        → 修改版本
          - DELETE /api/pm-overseas/v3/plan/version/{id}        → 删除版本
```

### Step 2: 从业务流程推导业务 API

遍历流程-数据映射表，识别超出 CRUD 的接口：

```yaml
业务 API 推导规则:
  对每个业务流程:
    - 如果流程包含"从X生成Y"操作:
      → 生成 POST /api/{service}/v3/{resource}/from-{source}
      例: POST /api/pm-overseas/v3/plan/version/from-template

    - 如果流程包含"状态变更"操作:
      → 生成 PUT /api/{service}/v3/{resource}/{id}/{action}
      例: PUT /api/pm-overseas/v3/plan/version/{id}/submit
      例: PUT /api/pm-overseas/v3/plan/report/{id}/confirm

    - 如果流程包含"关联/绑定"操作:
      → 生成 POST /api/{service}/v3/{resource}/bind
      例: POST /api/pm-overseas/v3/plan/version/relation

    - 如果流程是系统自动触发:
      → 标记为内部接口，不暴露给外部
      例: 定时预警扫描（由定时任务触发）

  输出格式:
    业务 API 列表:
      - POST /api/pm-overseas/v3/plan/version/from-template
        来源: F1 编制计划（从模板生成）
        入参: { version_no, version_type, template_id, ... }
        出参: { version_id }
        逻辑: 复制模板节点 → 生成节点实例列表

      - PUT /api/pm-overseas/v3/plan/report/{id}/confirm
        来源: F4 确认汇报
        入参: { confirm_status, confirm_opinion }
        出参: { success }
        逻辑: 更新汇报状态 → 更新节点实例汇报状态
```

### Step 3: 从页面操作推导页面专用 API

遍历页面操作清单，识别需要批量操作或组合查询的接口：

```yaml
页面专用 API 推导规则:
  对每个页面操作:
    - 如果操作是批量修改（多行数据同时操作）:
      → 生成 PUT /api/{service}/v3/{resource}/batch
      例: PUT /api/pm-overseas/v3/plan/node-instance/batch-update

    - 如果操作是批量添加:
      → 生成 POST /api/{service}/v3/{resource}/batch
      例: POST /api/pm-overseas/v3/plan/version/batch-nodes

    - 如果页面需要一次性加载多个关联数据:
      → 生成 GET /api/{service}/v3/{resource}/{id}/full-detail
      例: GET /api/pm-overseas/v3/plan/version/{id}/full-detail
      出参: { version, nodes[], relation{}, template{} }

    - 如果操作是导入/导出:
      → 生成 POST /api/{service}/v3/{resource}/import 或 GET .../export
      例: GET /api/pm-overseas/v3/plan/version/export

    - 如果页面需要搜索/过滤（超出 QueryParam 范围）:
      → 生成 POST /api/{service}/v3/{resource}/advanced-search
      入参: 复杂搜索条件对象
      出参: RestResponse<PageResult<{Entity}DTO>>

  输出格式:
    页面专用 API 列表:
      - POST /api/pm-overseas/v3/plan/version/batch-nodes
        来源: P5 编制页面（模板导入 + 手动添加组合）
        入参: { version_id, [{node_id, sort_order, predecessor_nodes}]}
        出参: { success }
```

### Step 4: 定义请求/响应契约

对每个 API（CRUD + 业务 + 页面专用），定义完整的入参和出参：

```yaml
API 契约定义模板:
  API: POST /api/pm-overseas/v3/plan/version
  来源: Step1-CRUD-新增

  请求参数 (AddParam):
    - 字段: projectId
      类型: String
      必填: true
      校验: @NotBlank
      说明: 项目 ID

    - 字段: planType
      类型: Integer
      必填: true
      校验: @NotNull, @Min(1), @Max(4)
      说明: 计划类型（1-一级，2-开发，3-工程，4-交易）

    - 字段: versionType
      类型: Integer
      必填: true
      校验: @NotNull, @Min(1), @Max(4)
      说明: 版本类型（1-立项，2-复审，3-开工，4-动态）

    - 字段: templateId
      类型: String
      必填: conditional
      校验: 从模板创建时必填
      说明: 模板 ID

    - 字段: remark
      类型: String
      必填: false
      校验: @Size(max=1000)
      说明: 备注

  响应参数 (VO):
    - 字段: versionId
      类型: String
      说明: 创建成功的版本 ID

    - 字段: versionNo
      类型: String
      说明: 系统生成的版本号

    - 字段: createTime
      类型: Date
      说明: 创建时间

  错误码:
    - 400: 参数校验失败
    - 404: 项目不存在
    - 409: 版本号已存在
    - 500: 服务器内部错误
```

### Step 5: 生成 API 追溯映射表

将所有 API 与源头（实体/流程/页面）建立追溯关系：

```markdown
## API 追溯映射表

| API | 方法 | 来源维度 | 来源项 | 涉及的聚合根 | 涉及的页面 |
|-----|------|---------|--------|------------|-----------|
| /plan/version/list | GET | Step1-CRUD | 计划版本聚合根 | Version | P7 版本列表 |
| /plan/version/from-template | POST | Step2-流程 | F1 编制计划 | Version, Template | P5 版本编制 |
| /plan/version/batch-nodes | POST | Step3-页面 | P5 批量操作 | Version, NodeInstance | P5 版本编制 |
| /plan/report/{id}/confirm | PUT | Step2-流程 | F4 确认汇报 | ReportRecord | P9 汇报审核 |
```

## 输出格式

解析完成后，输出以下文件：

1. **API 接口清单**（按模块分组，每个接口含 HTTP 方法、路径、入参、出参、错误码）
2. **API 追溯映射表**（每个 API 对应哪个实体/流程/页面操作）
3. **DTO/Param 定义**（每个 API 的请求参数和响应参数完整定义）

## PM3 命名规范

路径格式: `/api/{service-name}/v3/{resource}`

| 组件 | 规则 | 示例 |
|------|------|------|
| service-name | 与微服务名一致 | pm-overseas |
| resource | 小写、复数、用连字符 | plan-version, node-instance |
| DTO | {Entity}DTO（跨服务 Feign 调用）| PlanVersionDTO |
| VO | {Entity}VO/{AddVO}/{EditVO}/{QueryVO}（前后端交互）| PlanVersionAddVO |
| Param | {Entity}AddParam/{EditParam}/{QueryParam}（Service 层）| PlanVersionAddParam |

## 设计检查清单

- [ ] 每个聚合根都有完整的 CRUD API
- [ ] 每个业务流程都有对应的 API 支撑
- [ ] 每个页面操作都有对应的 API
- [ ] 每个 API 的请求/响应参数已完整定义
- [ ] API 路径符合 PM3 命名规范
- [ ] 没有孤立 API（每个 API 至少被一个流程或页面消费）
- [ ] 批量操作接口与单条操作接口分开设计

## 关联技能

- [[pm3-domain-analysis]] - 输入：领域模型分析结果
- [[pm3-flow-analysis]] - 输入：业务流程分析结果
- [[pm3-frontend-analysis]] - 输入：页面结构分析结果
- [[pm3-design-reviewer]] - 输出：API 设计提交给审查员交叉验证
