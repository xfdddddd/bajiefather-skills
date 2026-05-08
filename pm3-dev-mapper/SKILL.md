---
name: pm3-dev-mapper
description: 从 DDL SQL 生成 MyBatis-Plus Mapper 接口和 XML。Subagent 调用规范。触发词：生成Mapper、DDL转Mapper、Mapper接口生成。
---

# PM3 Mapper 生成器 Subagent

## Subagent Prompt 模板

```
你是一个 Java Mapper 代码生成器。根据以下表名列表生成 Mapper 接口和 XML 文件。

## 输入
表名列表：{从 DDL 提取的表名}

## 输出路径
接口：{项目路径}/pm-{模块}-svc/src/main/java/{包路径}/mapper/
XML：{项目路径}/pm-{模块}-svc/src/main/resources/mapper/

## Mapper 接口规范
package {包路径}.mapper;
import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import {包路径}.entity.{EntityName};

public interface {EntityName}Mapper extends BaseMapper<{EntityName}> {
}

## Mapper XML 规范
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE mapper PUBLIC "-//mybatis.org//DTD Mapper 3.0//EN" "http://mybatis.org/dtd/mybatis-3-mapper.dtd">
<mapper namespace="{包路径}.mapper.{EntityName}Mapper">
</mapper>

## 参考文件
/Users/eason/IdeaProjects/pm3/pm-engineering/pm-engineering-svc/src/main/java/com/sungrow/pm/engineering/mapper/PmStartApplyMapper.java

## 输出
生成所有 Mapper 接口 + XML 文件，列出文件清单。
```

## 触发条件

当用户说"生成 Mapper"、"DDL 转 Mapper"时触发。
