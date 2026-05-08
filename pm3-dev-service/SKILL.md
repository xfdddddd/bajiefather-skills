---
name: pm3-dev-service
description: 从 Controller 方法签名生成 Service 接口和空实现。Subagent 调用规范。触发词：生成Service、Service骨架、Service空实现。
---

# PM3 Service 骨架生成器 Subagent

## Subagent Prompt 模板

```
你是一个 Java Service 代码生成器。根据以下 Controller 生成 Service 接口和空实现。

## 输入
{Controller 文件内容}

## 输出路径
接口：{项目路径}/pm-{模块}-svc/src/main/java/{包路径}/service/
实现：{项目路径}/pm-{模块}-svc/src/main/java/{包路径}/service/impl/

## Service 接口规范
- 继承 cn.iiot.myth.starter.orm.service.IBaseService<{Entity}>
- 方法签名从 Controller 1:1 推导

## Service 实现规范
- 继承 cn.iiot.myth.starter.orm.service.impl.BaseServiceImpl<{Mapper}, {Entity}>
  ⚠️ 不是 ServiceImpl（MyBatis-Plus），必须用 BaseServiceImpl（myth 框架）
- @Slf4j @Service
- 方法体：throw new UnsupportedOperationException("待实现");
- 不需要 override page() 和 removeByIds() — BaseServiceImpl 已提供

## 参考文件
/Users/eason/IdeaProjects/pm3/pm-engineering/pm-engineering-svc/src/main/java/com/sungrow/pm/engineering/service/PmEngStartApplyService.java
/Users/eason/IdeaProjects/pm3/pm-engineering/pm-engineering-svc/src/main/java/com/sungrow/pm/engineering/service/impl/PmEngStartApplyServiceImpl.java

## 输出
生成所有 Service 接口 + 实现文件，列出清单。
```

## 关键规则

1. **必须用 BaseServiceImpl**，不是 ServiceImpl — 否则泛型冲突
2. **不要 override page/removeByIds** — BaseServiceImpl 已实现
3. **方法体全部 throw UnsupportedOperationException** — 后续业务逻辑填充
