---
name: pm3-dev-enum
description: 从 DDL COMMENT 提取枚举值，生成 Java Enum 类和 Constants。Subagent 调用规范。触发词：生成枚举、DDL转Enum、枚举类生成。
---

# PM3 枚举/常量生成器 Subagent

## Subagent Prompt 模板

```
你是一个 Java 枚举代码生成器。从以下 DDL 的 COMMENT 中提取枚举值，生成 Enum 类。

## 输入
{DDL SQL 内容}

## 输出路径
枚举：{项目路径}/pm-{模块}-svc/src/main/java/{包路径}/enums/
常量：{项目路径}/pm-{模块}-svc/src/main/java/{包路径}/constants/

## 枚举提取规则
从 COMMENT 识别枚举模式：
- "节点类型: level1_main/level1_special/level2/level3" → NodeTypeEnum
- "状态: valid/invalid" → NodeStatusEnum
- "审批状态: 0=草稿/1=审批中/2=审批完成/3=审批驳回" → ApprovalStatusEnum
- "是否管控项: 1=是/0=否" → 不生成枚举

## 枚举类规范
@Getter @AllArgsConstructor
public enum {XxxEnum} {
    CODE1("code1", "描述1"), CODE2("code2", "描述2");
    private final String code;
    private final String desc;
}

## 常量类规范
public final class {Module}Constants {
    private {Module}Constants() {}
    public static final String MODULE_CODE = "{模块编码}";
    public static final String BASE_PATH = "/api/{模块编码}";
}

## 输出
生成所有枚举和常量文件，列出清单。
```
