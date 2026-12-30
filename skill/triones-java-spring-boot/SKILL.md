---
name: triones-java-spring-boot
description: Triones Spring Boot 3 后端工程规范与脚手架（多模块 Maven、DDD 分层、MyBatis-Plus、PostgreSQL、Liquibase、多租户、JWT）。在 Triones 体系的 Spring Boot 工程中编写、修改、重构或评审 Controller/Service/Manager/Repository/DAO 代码、REST 接口、Liquibase 脚本时使用；新增业务域、实体、CRUD 接口或新建后端工程时也使用。Use when writing, changing, or reviewing code in a Triones-style Spring Boot backend, adding domains, entities, or REST APIs, or scaffolding a new project.
---

# Triones Spring Boot 工程规范

适用于 Triones 体系后端的日常开发与评审，并附带生成工程和实体代码的脚手架。

识别标志：根目录有 `infrastructure / core / interfaces / db / serve` 模块，依赖 `com.trionesdev.*`。其他结构的 Spring Boot 工程不要套用本规范。

## 按任务查阅

| 任务 | 做法 |
| --- | --- |
| 编写、修改、评审代码 | 遵守下文硬性规则，细则读 [references/conventions.md](references/conventions.md) |
| 主子表、状态流转、跨域调用、事件、JSON 列、锁、登录 | 读 [references/patterns.md](references/patterns.md) 对应小节 |
| 新增实体及 CRUD | 用脚手架生成，再补业务规则，见「新增实体」 |
| 新建工程 | 用脚手架生成，见「新建工程」 |

## 硬性规则

1. 调用方向固定：Controller → Service → Manager → Repository → DAO → Mapper，不跨层、不反向。
2. 跨域只能调用对方的 `provider`，或通过事件通知；不要注入其他域的 Service、Manager、Repository、DAO。
3. 对象不越层：RO 只在 interfaces，PO 不出 repository，Entity 不出 core。转换一律用 MapStruct Converter。
4. 表结构只通过新增 Liquibase changeset 变更；已提交的 changeset 不改。
5. SQL 参数必须绑定，不拼接外部输入。
6. 密钥与连接串不进 Git，只提交 `*-example.properties`。
7. 命名、目录等风格与目标域现有写法不一致时，以现有写法为准，不顺手重构；第 4–6 条不适用此例外。

## 分层约定

模块依赖：`serve → interfaces/rest-* → core → infrastructure`，`serve → db`。业务代码按域放在 `core/domains/<域>`。

| 层 | 职责 | 输入与输出 |
| --- | --- | --- |
| Controller | 参数校验、RO 转 Cmd/Query | RO → DTO |
| Service | 用例编排、事务、跨域调用、发事件 | Cmd/Query → DTO |
| Manager | 可复用的单域业务、缓存 | Entity、Criteria |
| Repository | PO 与 Entity 转换、聚合落库 | Entity、Criteria |
| DAO | 构建查询条件 | PO、Criteria |

## 完成前检查

- `mvn -pl <模块> -am test` 通过。测试不得连接共享数据库。
- 新 SQL 已加入 `db.changelog-master.xml`，且在 `</databaseChangeLog>` 之前的最后。
- PO 字段、表列、DTO、RO 四者一致；接口有 `@Operation`，必填项有校验注解。
- 需要匿名访问的路径已加入 `triones.security.ignored-matchers`。

## 脚手架

脚本只依赖 Python 3.9+ 标准库。下文 `<skill>` 指本文件所在目录。生成的代码已符合本规范。

### 新增实体

先看目标域现有代码与表名前缀，再执行。先加 `--dry-run` 查看文件清单。

```bash
python <skill>/scripts/scaffold.py entity --project . \
  --domain masterdata --domain-label 基础数据 \
  --entity Material --label 物料 --table mes_masterdata_material \
  --field "code:String:编码:required,query,keyword" \
  --field "name:String:名称:required,keyword" \
  --field "status:MaterialStatus(DRAFT=草稿,ENABLED=启用):状态:required,query" \
  --field "description:Text:描述"
```

- 字段格式 `name:type[:中文名[:flags]]`；引用已有枚举写 `MaterialStatus()`。完整说明见 `--help`。
- `--side admin` 生成平台端接口，默认 `tenant`。
- `--base` 选基类：`BasePO` 仅时间字段；`BaseLogicDelPO` 加逻辑删除；`BaseLogicPO` 再加创建人、更新人。
- `--no-tenant` 用于平台级表，之后必须把表名登记到 `TenantLineHandler` 实现的忽略清单。
- 遇到同名文件时脚本会整体中止，不覆盖。

生成物是起点。随后按需补充：唯一性校验与唯一索引、状态流转、引用校验、错误码、关联信息的 DetailsDTO。

### 新建工程

groupId、artifactId、输出目录不明确时先问用户。

```bash
python <skill>/scripts/scaffold.py init --out ./demo-backend \
  --group-id com.acme.demo --artifact-id demo-backend --title 演示系统
```

生成后：

1. 让用户在 `application-local.properties` 填数据源；不要替用户编造或提交真实凭据。
2. `mvn -DskipTests package` 确认能编译。Triones 依赖来自根 `pom.xml` 中的 `ms-repository`。
3. 告知用户：模板不含用户、租户、登录、权限等业务域，登录接口需自行实现（见 patterns.md「登录与角色」）。
