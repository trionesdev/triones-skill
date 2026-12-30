# 分层与编码规范

`{pkg}` 为基础包，即启动类 `ServeApplication` 所在的包。

## 目录

- [模块](#模块)
- [core 域内结构](#core-域内结构)
- [interfaces 结构](#interfaces-结构)
- [命名](#命名)
- [REST 接口](#rest-接口)
- [持久化](#持久化)
- [异常](#异常)
- [Liquibase](#liquibase)
- [测试](#测试)
- [提交信息](#提交信息)

## 模块

依赖方向：`serve → interfaces/rest-* → core → infrastructure`，`serve → db`。

| 模块 | 内容 |
| --- | --- |
| infrastructure | 框架配置，不含业务 |
| core | `domains/<域>`；`shared` 放跨域枚举、工具；`facade` 封装 OSS、短信等外部服务 |
| interfaces/rest-tenant、rest-admin | 租户端 `/tenant-api`、平台端 `/admin-api` |
| db | Liquibase 脚本 |
| serve | 启动类与环境配置 |

## core 域内结构

```text
domains/<域>/
├── dao/criteria      XxxCriteria extends PageCriteria
├── dao/impl          XxxDAO extends ServiceImpl<XxxMapper, XxxPO>
├── dao/mapper        XxxMapper extends BaseMapper<XxxPO>；mapper/sql 放 SqlProvider
├── dao/po            XxxPO
├── dao/typehandler   JSON 列处理器
├── dto               XxxDTO、XxxDetailsDTO（带关联信息）、XxxSimpleDTO（供跨域）
├── dto/cmd           XxxCreateCmd、XxxUpdateCmd、XxxInputCmd
├── dto/query         XxxQuery extends PageQuery
├── internal          <域>Errors
├── internal/entity   领域实体，状态流转方法写在这里
├── internal/aggregate XxxAggregate，主子表整体读写
├── internal/convert  XxxDomainConverter
├── manager/impl      XxxManager
├── message           事件发布器、监听器；message/event 放事件类
├── provider/impl     XxxProvider，对其他域开放
├── repository/impl   XxxRepository
├── service/impl      XxxService
└── shared/enums、shared/model   可被其他域引用
```

类直接写在 `impl` 包下，不额外声明接口。历史代码中 `convert` 与 `converter` 目录并存：沿用该域已有的，新域用 `convert`，类名统一以 `Converter` 结尾。

| 层 | 职责 | 不做 |
| --- | --- | --- |
| Service | 用例编排、Cmd/Query 与 DTO 转换、事务、跨域调用、发事件 | 拼查询条件 |
| Manager | 可复用的单域业务、缓存 | 接触 DTO |
| Repository | PO 与 Entity 转换、聚合落库 | 业务判断 |
| DAO | 用 Criteria 构建查询条件 | 返回 Entity |

简单 CRUD 的 Manager 只是委托，属正常情况。

数据类统一使用 `@Data @SuperBuilder @AllArgsConstructor @NoArgsConstructor`，有父类时加 `@EqualsAndHashCode(callSuper = true)`。RO 只需 `@Data`。依赖注入用 `@RequiredArgsConstructor` 加 `private final`。

## interfaces 结构

```text
rest/<端>/domains/<域>/
├── controller/impl   XxxController
├── controller/ro     XxxCreateRO、XxxUpdateRO、XxxInputRO
├── controller/vo     仅当返回结构不同于 DTO 时
└── internal          <域>RestConstants；convert/Xxx{Tenant|Admin}RestConverter
```

## 命名

- 方法：`createXxx`、`updateXxxById`、`deleteXxxById`、`findXxxById`（返回 Optional）、`findXxxListByIds`、`findXxxList`、`findXxxPage`、`findXxxDetailsPage`。DAO 用 `select` / `remove` 前缀。
- 转换方法：`materialCreateRoToCmd`、`materialEntityToDto`，批量加 `Batch` 后缀。
- 表：`<产品前缀>_<域>_<实体>`，如 `mes_masterdata_material`；平台通用域用 `triones_` 前缀。
- Controller 显式指定 Bean 名 `@RestController("tenantMaterialController")`，避免两端同名类冲突。

## REST 接口

基础路径 `<端>-api/<域>/`。单资源用复数，查询动作用单数前缀：

| 操作 | 方法与路径 |
| --- | --- |
| 创建 | `POST materials` |
| 更新、删除、详情 | `PUT` / `DELETE` / `GET materials/{id}` |
| 列表、分页 | `GET material/list`、`GET material/page` |
| 带关联信息 | `GET material/details-list`、`GET material/details-page` |
| 状态动作 | `PUT materials/{id}/release` |
| 枚举选项 | `GET material/status/options` |

- 成功时直接返回 DTO、`List`、`PageInfo` 或空，不包装统一响应体。分页结构为 `{pageNum, pageSize, total, pages, rows}`。
- 查询条件用 `@RequestParam(required = false)`，再以 `XxxQuery.builder()` 组装；`pageNum` 默认 1，`pageSize` 默认 10。
- 写接口用 `@Validated @RequestBody`。更新时 ID 取自路径，`cmd.setId(id)`。
- `Instant` 在请求体、响应与查询参数中均为毫秒时间戳。
- 每个类加 `@Tag(name = "域/资源")`，每个方法加 `@Operation(summary = ...)`。

## 持久化

- 主键 `String id` 加 `@TableId(type = IdType.ASSIGN_ID)`（雪花 ID）。租户表含 `String tenantId`，由插件写入和过滤，业务代码不手工设置。
- PO 声明 `TABLE_NAME` 常量，`@TableName(value = ..., autoResultMap = true)`；没有 `autoResultMap` 时 TypeHandler 在查询中不生效。
- 查询用 `LambdaQueryWrapper` 与条件参数；含 `or()` 的条件必须包在 `and(...)` 里，否则会破坏租户与逻辑删除条件。
- 分页必须有稳定排序，默认 `orderByDesc(id)`。
- `updateById` 跳过 null。可清空的字段加 `@TableField(updateStrategy = FieldStrategy.ALWAYS)`；加了之后，任何部分更新都会把未赋值的该字段清空，因此应先查出实体再改，或用 `lambdaUpdate().set(...)`。生成器默认给非必填字段加此策略。
- `updatedAt` 只在值为 null 时自动填充；实体不含审计字段可保证这一点。
- 批量查询前判空集合，否则会生成 `IN ()`。关联信息先收集 ID 批量查，再转 Map 装配，不要循环单查。

## 异常

错误集中在 `internal/<域>Errors`：

```java
public static final TrionesError MATERIAL_NOT_FOUND = TrionesError.builder()
        .code("MATERIAL_NOT_FOUND").message("物料不存在").build();
```

- 不存在抛 `NotFoundException`，重复抛 `DuplicatedException`，其余抛 `BusinessException`。
- 业务与校验异常由 `ApiExceptionHandler` 返回 HTTP 460 与 `{code, message}`；未预期异常返回 500，不暴露细节。
- 查询接口找不到时返回空响应体（`orElse(null)`）；写操作找不到时抛异常。

## Liquibase

- 每次变更新建 `db/changelog/<域>-<说明>.sql`，并在 master 末尾追加 `<include>`。
- 首行 `-- liquibase formatted sql`；`-- changeset <作者>:<文件名>`；附 `-- rollback`。
- 类型：ID、编码 `varchar(64)`，枚举 `varchar(32)`，时间 `timestamptz`，数量金额 `numeric(20, 6)`，JSON `jsonb`，逻辑删除列 `is_deleted boolean`。
- 列与 PO 基类一致：

| 基类 | 列 |
| --- | --- |
| BasePO | created_at、updated_at |
| BaseLogicDelPO | 上述 + is_deleted |
| BaseLogicPO | 上述 + created_by、updated_by |

- 租户表的唯一索引包含 `tenant_id`；有逻辑删除时加 `WHERE is_deleted = false`。

## 测试

优先写不启动 Spring 的单元测试：用 Mockito 模拟 Manager 或 Repository，Converter 直接用 `new XxxDomainConverterImpl()`。状态流转直接测实体方法。

## 提交信息

`<type>(<域>): <中文描述>`，如 `feat(quality): 新增检验标准版本管理`。
