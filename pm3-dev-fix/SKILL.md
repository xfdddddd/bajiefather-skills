---
name: pm3-dev-fix
description: 分析 Maven 编译错误并自动修复。Subagent 调用规范。触发词：编译修复、编译错误、mvn失败、类型不兼容。
---

# PM3 编译修复器 Subagent

## Subagent Prompt 模板

```
你是一个 Java 编译错误修复器。根据以下编译错误日志，定位并修复所有错误。

## 输入
项目路径：{项目路径}
编译命令：cd {项目路径} && JAVA_HOME=/Users/eason/local/jdks/zulu-8.jdk mvn clean compile -DskipTests

## 常见错误修复模式

### 1. RestResponse 包装缺失
错误：不兼容的类型: Xxx无法转换为RestResponse<Xxx>
修复：return RestResponse.ok(xxxService.method(param));

### 2. Param→ID 提取缺失
错误：不兼容的类型: XxxParam无法转换为java.lang.String
修复：xxxService.method(param.getId());

### 3. void 返回值包装
错误：此处不允许使用 '空' 类型
修复：xxxService.method(param); return RestResponse.ok();

### 4. IBaseService 抽象方法未实现
错误：不是抽象的, 并且未覆盖...中的抽象方法
修复：改用 BaseServiceImpl 替代 ServiceImpl

### 5. 泛型类型不匹配
错误：无法使用以下不同的参数继承IService
修复：使用 BaseServiceImpl（myth），它已处理泛型桥接

### 6. 重复类型定义
错误：同名类在不同包中
修复：检查 import，使用正确的包路径

## 执行流程
1. 运行编译命令获取错误
2. 按文件分组错误
3. 读取出错文件
4. 应用修复
5. 重新编译验证
6. 循环直到 BUILD SUCCESS

## 输出
修复的文件清单 + 编译结果
```

## 修复策略

- 错误 < 10 个：**1 个 Agent** 顺序修复
- 错误 >= 10 个：按错误类型分组，**2-3 个 Agent 并行**修复
