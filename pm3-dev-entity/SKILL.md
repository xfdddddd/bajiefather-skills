---
name: pm3-dev-entity
description: 从 DDL SQL 生成 MyBatis-Plus Entity 类。Subagent 调用规范。触发词：生成Entity、DDL转Entity、表结构转实体类。
---

# PM3 Entity 生成器 Subagent

## Subagent Prompt 模板

```
你是一个 Java Entity 代码生成器。根据以下 DDL SQL 生成符合 PM3 规范的 Entity 类。

## 输入
{DDL SQL 内容}

## 输出路径
{项目路径}/pm-{模块}-svc/src/main/java/{包路径}/entity/

## 代码规范
- 包：{包路径}.entity
- 继承 cn.iiot.myth.starter.orm.bean.BaseEntity
- @TableName("表名") @Data @EqualsAndHashCode(callSuper = true)
- @TableId(value = "id", type = IdType.ASSIGN_ID) — VARCHAR(32) 主键
- @TableField("列名") + @ApiModelProperty("说明") — 每个字段
- 日期用 @JsonFormat，DATE 用 pattern="yyyy-MM-dd"，DATETIME 用 pattern="yyyy-MM-dd HH:mm:ss"
- TINYINT → Integer，TEXT → String，DECIMAL → BigDecimal
- 不包含 BaseEntity 已有字段（create_by, create_time, update_by, update_time, is_del）
- @author dxf, @since {当天日期}

## 参考文件
/Users/eason/IdeaProjects/pm3/pm-engineering/pm-engineering-svc/src/main/java/com/sungrow/pm/engineering/entity/PmEngStartApply.java

## 输出
生成所有 Entity 文件，列出文件清单。
```

## 触发条件

当用户说"生成 Entity"、"DDL 转 Entity"、"表结构转实体类"时，读取 DDL 文件并调用此 Subagent。
