# Triones Skills

Triones 技术体系的 Claude Code skill 集合：让 Claude 按统一的工程规范写代码，并能一键生成工程和实体代码。

| Skill | 适用工程 | 能力 |
| --- | --- | --- |
| [triones-java-spring-boot](skill/triones-java-spring-boot/SKILL.md) | Spring Boot 3、MyBatis-Plus、PostgreSQL、Liquibase、多租户 | 后端规范；生成多模块工程；生成实体从数据库脚本到接口的整套代码 |
| [triones-react-antd](skill/triones-react-antd/SKILL.md) | React 19、Ant Design 6、TypeScript、Vite | 前端规范；生成管理后台工程；生成实体的接口层、列表页和表单 |

两者的接口路径、字段声明和数据格式一致，可以配合使用，也可以单独安装。

## 安装

```shell
claude plugin marketplace add trionesdev/triones-skill
claude plugin install triones-java-spring-boot@triones-skill
claude plugin install triones-react-antd@triones-skill
```

更新到最新版本：

```shell
claude plugin marketplace update triones-skill
claude plugin update triones-java-spring-boot@triones-skill
claude plugin update triones-react-antd@triones-skill
```

安装或更新后，新开一个会话生效。

## 使用

在 Triones 工程中直接描述需求，Claude 会自动启用对应的 skill：

- 「新建一个后端工程，groupId 是 com.acme.demo」
- 「在 masterdata 域新增物料，包含编码、名称、状态」
- 「给物料加一个列表页和编辑表单」
- 「按规范评审这次改动」

也可以输入 `/`，从列表中选择 skill 手动启用。

## 直接运行脚手架

脚手架也可以脱离 Claude 使用，只需要 Python 3.9+。以下命令在本仓库根目录执行。

新建前后端工程：

```shell
python skill/triones-java-spring-boot/scripts/scaffold.py init --out ../demo-backend --group-id com.acme.demo --artifact-id demo-backend --title 演示系统
python skill/triones-react-antd/scripts/scaffold.py init --out ../demo-web --name demo-web --title 演示系统
```

为两边生成同一个实体，`--field` 写法相同：

```shell
python skill/triones-java-spring-boot/scripts/scaffold.py entity --project ../demo-backend --domain masterdata --domain-label 基础数据 --entity Material --label 物料 --table t_masterdata_material --field "code:String:编码:required,query,keyword" --field "status:MaterialStatus(DRAFT=草稿,ENABLED=启用):状态:required,query"
python skill/triones-react-antd/scripts/scaffold.py entity --project ../demo-web --domain masterdata --domain-label 基础数据 --entity Material --label 物料 --field "code:String:编码:required,query,keyword" --field "status:MaterialStatus(DRAFT=草稿,ENABLED=启用):状态:required,query"
```

- 字段格式为 `名称:类型[:中文名[:标记]]`，完整说明见各脚本的 `--help`。
- 加 `--dry-run` 只列出文件，不写入。遇到同名文件会中止，不覆盖。
- 后端模板不含用户、租户和登录接口，前端登录页要等后端实现这些接口后才能使用。

## 目录结构

```text
.claude-plugin/marketplace.json   插件清单
skill/<skill 名>/
  SKILL.md                        入口：触发条件、硬性规则、脚手架用法
  references/                     细则与进阶写法，按需读取
  scripts/scaffold.py             脚手架
  assets/                         工程模板与实体模板
```

## 维护

- skill 按 `triones-<语言或框架>-<用途>` 命名，目录名、`SKILL.md` 的 `name` 与插件名保持一致。
- 新增 skill 后，在 `marketplace.json` 的 `plugins` 中登记。
- 修改字段格式、接口路径或数据格式时，前后端两个 skill 要同步修改。
- 修改模板或脚手架后，用脚手架生成一个临时工程，确认能编译并通过检查：后端 `mvn test`，前端 `pnpm typecheck`、`pnpm lint`、`pnpm build`。
- 提交前校验清单：`claude plugin validate .`
