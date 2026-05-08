---
name: pm3-dev-skeleton
description: PM3 代码骨架生成流水线。从 PRD 产物（DDL + API 设计）一步生成可编译的微服务代码骨架。触发词：生成代码骨架、PRD转代码、骨架生成、代码骨架pipeline。
---

# PM3 代码骨架生成流水线

编排 6 个阶段的 Subagent，从 PRD 产物生成可编译的微服务代码骨架。

## 使用方法

用户提供：
1. DDL SQL 文件路径
2. API 设计文档路径
3. 目标项目路径（如 `/Users/eason/IdeaProjects/pm3/pm-xxx`）
4. 模块编码（如 `pm-overseas-plan`）
5. 包路径（如 `com.sungrow.pm.overseas.plan`）

## 执行流程

### 阶段一：项目骨架初始化
**方式**：顺序执行（基础设施必须先行）

生成内容：
- 父 POM + API 模块 POM + SVC 模块 POM
- Application.java 启动类
- bootstrap.yml（local/dev/sit/uat/prod profiles）
- Dockerfile + K8s deployment.yaml + service.yaml

**关键对齐**：
- GroupId: `cn.iiot.myth`
- 父 POM: `myth-starter-parent:1.0.0.RELEASE`
- Java: 1.8
- API 模块 POM 模板参考：`/Users/eason/IdeaProjects/pm3/pm-engineering/pm-engineering-api/pom.xml`
- SVC 模块 POM 模板参考：`/Users/eason/IdeaProjects/pm3/pm-engineering/pm-engineering-svc/pom.xml`

### 阶段二：数据层代码生成
**方式**：**3 个 Subagent 并行**

| Agent | 职责 | Skill |
|-------|------|-------|
| Agent-Entity | DDL → Entity 类 | `/pm3-dev-entity` |
| Agent-Mapper | DDL → Mapper 接口 + XML | `/pm3-dev-mapper` |
| Agent-Enums | DDL COMMENT → 枚举/常量 | `/pm3-dev-enum` |

**等待全部完成后进入下一阶段。**

### 阶段三：API 层代码生成
**方式**：**3-4 个 Subagent 并行**（按资源分组）

每个 Agent 负责 1-2 个资源，生成 Controller + DTO + VO + Param。

使用 `/pm3-dev-controller` Skill 的规范。

**等待全部完成后进入下一阶段。**

### 阶段四：Service 层骨架生成
**方式**：**3-4 个 Subagent 并行**（与阶段三对应）

每个 Agent 负责 1-2 个资源的 Service 接口 + 空实现。

使用 `/pm3-dev-service` Skill 的规范。

**等待全部完成后进入下一阶段。**

### 阶段五：编译验证
**方式**：单 Agent + 修复循环

```bash
cd {项目目录}
JAVA_HOME=/Users/eason/local/jdks/zulu-8.jdk mvn clean compile -DskipTests
```

如有编译错误，使用 `/pm3-dev-fix` Skill 修复，循环直到 BUILD SUCCESS。

### 阶段六：业务逻辑填充（可选）
**方式**：按依赖顺序逐模块，每模块 1-2 个 Subagent

使用 `/pm3-dev-logic` Skill。

## Subagent 调度模板

每个 Subagent 的 prompt 必须包含：
1. **任务描述**：要生成什么
2. **输入数据**：DDL / API 设计内容
3. **代码规范**：从参考文件提取的模式
4. **输出路径**：文件写入位置
5. **参考文件**：pm-engineering 中的示例文件路径

## 关键经验

| 问题 | 解决方案 |
|------|----------|
| ServiceImpl 泛型冲突 | 使用 `BaseServiceImpl`（myth），不是 `ServiceImpl`（MyBatis-Plus） |
| Controller 返回值未包装 | 用 `RestResponse.ok()` 包装 Service 返回值 |
| Param 对象传给 String 参数 | 提取 `param.getId()` |
| void 方法不能包装 | 分开调用和返回 |
| IBaseService 缺少抽象方法 | `BaseServiceImpl` 已提供 `page()` 和 `removeByIds()` |
