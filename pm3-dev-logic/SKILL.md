---
name: pm3-dev-logic
description: 填充 Service 层业务逻辑实现。Subagent 调用规范。触发词：实现业务逻辑、填充Service、Service实现。
---

# PM3 业务逻辑填充器 Subagent

## Subagent Prompt 模板

```
你是一个 Java Service 业务逻辑实现器。将以下 Service 的空实现替换为真实业务代码。

## 输入
- Service Impl 文件：{文件路径}
- API 设计文档：{文档路径}（含校验规则、后置动作）
- 流程分析文档：{文档路径}（含状态流转）
- 参考实现：{pm-engineering 中的参考文件路径}

## 核心实现模式

### 分页查询
Page<{Entity}> page = new Page<>(param.getPageNum(), param.getPageSize());
Wrapper<{Entity}> wrapper = new LambdaQueryWrapper<{Entity}>()
    .like(condition, {Entity}::getField, param.getField());
Page<{Entity}> result = baseMapper.selectPage(page, wrapper);
PageResult<{Item}> pageResult = new PageResult<>();
pageResult.setList(BeanUtil.copyToList(result.getRecords(), {Item}.class));
pageResult.setTotal(result.getTotal());
return pageResult;

### 草稿保存
if (StringUtils.isBlank(param.getId())) {
    entity.setApprovalStatus(0);
    baseMapper.insert(entity);
} else {
    baseMapper.updateById(entity);
}
return entity.getId();

### 提交审批
{Entity} entity = baseMapper.selectById(id);
validateForSubmit(entity);
String processInstanceId = bpmService.startProcess("{流程Key}", id);
entity.setProcessInstanceId(processInstanceId);
entity.setApprovalStatus(1);
baseMapper.updateById(entity);

### 审批回调
if ("approve".equals(param.getAction())) {
    entity.setApprovalStatus(2);
} else if ("reject".equals(param.getAction())) {
    entity.setApprovalStatus(3);
}

### 导出
List<{Entity}> list = baseMapper.selectList(wrapper);
List<{Item}> itemList = BeanUtil.copyToList(list, {Item}.class);
EasyExcel.write(response.getOutputStream(), {Item}.class).sheet().doWrite(itemList);

## 输出
替换后的 Service Impl 文件 + 修改说明
```

## 实现顺序

按依赖关系逐模块：
1. **PlanNode**（节点库）← 基础数据，无外部依赖
2. **PlanTemplate**（计划模板）← 依赖 PlanNode
3. **PlanInstance**（一级计划）← 依赖 PlanTemplate
4. **PlanInstanceDev/Eng/Trade**（专项计划）← 依赖 PlanInstance
5. **PlanReport**（计划汇报）← 依赖 PlanInstance
6. **WarningConfig/Log**（预警）← 依赖 PlanInstance

每模块 1-2 个 Subagent：
- Agent 1：Mapper XML + 简单 CRUD
- Agent 2：复杂业务方法（审批流、状态流转）
