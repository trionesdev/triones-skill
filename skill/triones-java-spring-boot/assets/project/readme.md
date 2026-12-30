# __TITLE__

Spring Boot 3.5 / JDK 17+ / PostgreSQL / MyBatis-Plus / Liquibase

| 模块 | 职责 |
| --- | --- |
| infrastructure | 框架配置：MyBatis-Plus、Jackson、异常处理、OpenAPI |
| core | 业务领域，按 `core/domains/<域>` 划分 |
| interfaces/rest-tenant | 租户端接口，前缀 `/tenant-api` |
| interfaces/rest-admin | 平台管理端接口，前缀 `/admin-api` |
| db | Liquibase 变更脚本 |
| serve | 启动入口与环境配置 |

## 启动

1. 新建 PostgreSQL 数据库。
2. 修改 `serve/src/main/resources/application-local.properties` 的数据源（该文件不入库，参考 `application-example.properties`）。
3. 复制 `db/src/main/resources/liquibase-example.properties` 为 `liquibase.properties` 并填写，然后执行 `mvn -pl db liquibase:update`。
4. `mvn -DskipTests package`，再执行 `java -jar serve/target/backend-serve.jar`。

接口文档：`http://localhost:8080/scalar`
