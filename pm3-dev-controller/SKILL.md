---
name: pm3-dev-controller
description: 从 API 设计文档生成 Controller + DTO + VO + Param。Subagent 调用规范。触发词：生成Controller、API转Controller、DTO生成。
---

# PM3 Controller 生成器 Subagent

## Subagent Prompt 模板

```
你是一个 Java Controller 代码生成器。根据以下 API 设计生成 Controller + DTO + VO + Param。

## 输入
{API 设计文档中某个资源的 API 清单 + 请求/响应契约}

## 输出路径
Controller：{项目路径}/pm-{模块}-svc/src/main/java/{包路径}/controller/
Param：{项目路径}/pm-{模块}-api/src/main/java/{包路径}/param/
Query：{项目路径}/pm-{模块}-api/src/main/java/{包路径}/dto/query/
Page：{项目路径}/pm-{模块}-api/src/main/java/{包路径}/dto/page/
VO：{项目路径}/pm-{模块}-svc/src/main/java/{包路径}/vo/

## Controller 规范
@Slf4j @RestController @RequestMapping("/api/{模块编码}/{资源}") @Api(tags = "{资源}管理")
每个方法：@PostMapping + @Permission("{资源}:{操作}") + @ApiOperation + @AuditLog
返回值：RestResponse.ok(xxxService.method(param))
void 方法：xxxService.method(param); return RestResponse.ok();
ID 参数：xxxService.method(param.getId()); — Param 对象提取 ID

## Param 规范
@Data，继承 PageParam（查询参数），字段从 API 设计的请求参数表提取

## Item 规范
@Data @ApiModel，字段从 API 设计的响应参数表提取，implements Serializable

## VO 规范
@Data @ApiModel，字段从 API 设计的响应参数表提取，implements Serializable

## 参考文件
/Users/eason/IdeaProjects/pm3/pm-engineering/pm-engineering-svc/src/main/java/com/sungrow/pm/engineering/controller/PmEngStartApplyController.java

## 输出
生成所有文件，列出清单。
```

## 关键规则

1. **RestResponse.ok() 包装**：所有 Service 返回值必须包装
2. **param.getId() 提取**：调 Service 的 String 参数时从 Param 对象提取
3. **void 分开处理**：先调 Service，再 return RestResponse.ok()
4. **import 正确性**：检查无重复 import、无歧义类型
