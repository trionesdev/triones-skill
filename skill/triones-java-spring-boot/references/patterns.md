# 进阶模式

## 目录

- [状态流转](#状态流转)
- [主子表聚合](#主子表聚合)
- [跨域调用](#跨域调用)
- [领域事件](#领域事件)
- [JSON 列](#json-列)
- [自定义 SQL](#自定义-sql)
- [并发与缓存](#并发与缓存)
- [操作审计](#操作审计)
- [登录与角色](#登录与角色)
- [外部服务](#外部服务)

## 状态流转

规则写在实体里，Service 只负责取数、调用、保存：

```java
public void submit() {
    if (this.status != VersionStatus.DRAFT) {
        throw new BusinessException(QualityErrors.VERSION_STATUS_INVALID);
    }
    this.status = VersionStatus.IN_REVIEW;
}
```

```java
@Transactional
public void submitVersion(String id) {
    var version = manager.findVersionByIdForUpdate(id)
            .orElseThrow(() -> new NotFoundException(QualityErrors.VERSION_NOT_FOUND));
    version.submit();
    manager.updateVersionById(version);
}
```

`ForUpdate` 在 DAO 中以 `lambdaQuery().eq(...).last("FOR UPDATE").oneOpt()` 实现，必须处于事务内。

## 主子表聚合

聚合继承主实体并持有明细：`class OrderAggregate extends Order { List<OrderLine> lines; }`。

- Repository 负责整体保存：写主表、回填 ID、删旧明细、置空明细 ID 后 `saveBatch`。
- 明细被其他表引用时不能删除重建，应按 ID 比对增删改。
- 跨多张表写入时，Service 方法加 `@Transactional`。
- 保存与提交共用 `XxxInputCmd`，接口为 `POST orders/save`、`POST orders/submit`，返回 `XxxAggregateDetailsDTO`。

## 跨域调用

被调用域提供 `provider/impl/XxxProvider`，委托自己的 Service，只返回 SimpleDTO：

```java
public WarehouseSimpleDTO getWarehouseSimpleById(String id) {
    return warehouseService.findWarehouseSimpleById(id).orElse(null);
}
```

单个查询可能返回 null，调用方需处理；列表场景用 `getXxxListByIds` 批量接口。两个域互相依赖时改用事件。

## 领域事件

`message/event/XxxSubmittedEvent` 是普通数据类；由 `<域>SpringEventPublisher` 发布，由接收域的 `<域>SpringEventListener` 用 `@EventListener` 接收，转换成 Cmd 后调用本域 Service。

默认同步执行，且与发布方处于同一事务：监听器抛异常会回滚发布方，适合库存联动等强一致场景。短信、推送等外部副作用用 `@TransactionalEventListener(phase = AFTER_COMMIT)`；在其中写库需要新事务 `REQUIRES_NEW`。

## JSON 列

- `List<String>`：`@TableField(typeHandler = StringCollectionTypeHandler.class)`。
- 对象列表：继承 `CollectionTypeHandler<T>` 并实现 `specificType()`。
- 单个对象或多态对象：继承 MyBatis-Plus 的 `AbstractJsonTypeHandler<T>`；多态用 `@JsonTypeInfo(property = "type", include = EXISTING_PROPERTY, visible = true)` 加 `@JsonSubTypes`。

列类型为 `jsonb` 时，JDBC URL 必须带 `stringtype=unspecified`，否则写入时报类型不匹配。

## 自定义 SQL

简单条件用 Wrapper。复杂语句在 Mapper 上用 `@Select` 或 `@SelectProvider`，参数用 `#{}` 绑定，集合用 `<foreach>`：

```java
@Select("""
        <script>
        SELECT * FROM (
          SELECT *, ROW_NUMBER() OVER (PARTITION BY bom_id ORDER BY created_at DESC) AS rn
          FROM mes_masterdata_bom_version
          WHERE bom_id IN <foreach collection="bomIds" item="id" open="(" separator="," close=")">#{id}</foreach>
        ) t WHERE t.rn = 1
        </script>
        """)
List<BomVersionPO> selectBomsLatestVersion(@Param("bomIds") Collection<String> bomIds);
```

自定义 SQL 不会自动加逻辑删除条件，需手写 `is_deleted = false`。

数量累加用 `SET qty = qty + #{delta}`，不要先读后写。

## 并发与缓存

- `@Lock(key = "#identifier")`（`com.trionesdev.spring.lock.Lock`）默认是进程内锁；多实例部署需配置 `triones.lock.type=redis` 并引入 Redisson。
- 缓存用 `@Cacheable`、`@CacheEvict`，写在 Manager 上。租户数据的 key 必须含租户 ID，无租户时不缓存。
- 两者都基于代理，同类内部调用不生效。

## 操作审计

Service 方法加 `@OperationAudit(type, category, domain, subject, action, subjectId = "#id", description, handler)`，handler 继承 `OperationAuditHandler`，实现 `beforeContent`、`afterContent`、`handle`。模板未内置审计日志域。

## 登录与角色

注入 `TokenIssuer` 签发令牌：

```java
return tokenIssuer.issue(user.getId(), JwtClaims.builder()
        .role(ActorRoleEnum.TENANT_MEMBER.name())
        .tenantId(member.getTenantId()).userId(user.getId()).memberId(member.getId())
        .build());
```

- 当前操作人从 `ActorContext` 获取，不从请求参数接收 userId、tenantId。
- HS256 密钥必须恰好 32 字节。
- 框架默认只校验是否登录。模板用 `SecurityRoleConfiguration` 把角色映射为 `ROLE_xxx`，再以 `triones.security.rules` 限制 `/admin-api/**` 仅 `ADMIN_USER` 可用；增加新端时同步加规则。
- 登录接口的路径加入 `triones.security.ignored-matchers`，按具体路径放行，不用 `/**`。
- 登录时没有租户上下文，租户过滤会查不到数据。用户、租户等登录所需的表应建为平台级表并登记到忽略清单。
- `ADMIN_USER` 跳过租户过滤，平台端写租户表时需显式设置 `tenantId`。

## 外部服务

OSS、短信封装在 `core/facade/cloud/<服务>/impl/XxxFacade`，用 `ObjectProvider<OssTemplate>` 注入以便未启用时仍能启动。依赖在 `com.trionesdev.csi` 的 `spring-boot-starter-csi-*`，需另行引入其 BOM。
