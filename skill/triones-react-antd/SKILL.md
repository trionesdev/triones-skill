---
name: triones-react-antd
description: Triones React 前端工程规范与脚手架（React 19、Ant Design 6、TypeScript、Vite、@trionesdev/antd-react-ext、ahooks、react-router）。在 Triones 体系的前端工程中编写、修改、重构或评审页面、列表、表单、选择器、API 封装、DTO、枚举选项、路由、菜单、权限时使用；新增业务域、实体 CRUD 页面或新建前端工程时也使用。Use when writing, changing, or reviewing code in a Triones-style React + antd frontend, adding pages, forms, API clients, or domains, or scaffolding a new frontend project.
---

# Triones React + Ant Design 工程规范

适用于 Triones 体系管理后台前端的日常开发与评审，并附带生成工程和实体页面的脚手架。后端规范见 `triones-java-spring-boot`，两边的接口路径和字段声明格式一致。

识别标志：`src` 下有 `app / commons / components / domains / router`，依赖 `@trionesdev/antd-react-ext`。其他结构的 React 工程不要套用本规范。

## 按任务查阅

| 任务 | 做法 |
| --- | --- |
| 编写、修改、评审代码 | 遵守下文硬性规则，细则读 [references/conventions.md](references/conventions.md) |
| 独立表单页、可编辑明细、状态操作、详情页、选择器、权限、上传 | 读 [references/patterns.md](references/patterns.md) 对应小节 |
| 新增实体页面 | 用脚手架生成，再补业务规则，见「新增实体」 |
| 新建工程 | 用脚手架生成，见「新建工程」 |

## 硬性规则

1. 依赖方向固定：`app → domains → commons`，`app → components → commons`。`domains` 不引用 `app`；跨域只从对方的 `@domains/<域>` 或 `@domains/<域>/api` 导入。
2. 请求只写在 `domains/<域>/api` 的 `XxxApi` 类中；页面和组件不直接用 axios、fetch 或拼接口地址。
3. 接口入参、返回值必须有类型，不用 `any`。DTO、枚举与后端同名同值。
4. 枚举文案和颜色只在 `options.ts` 定义一次；状态能否操作写成 `util` 里的 `canXxx(status)`，不在页面里散写判断。
5. 每个请求都要处理加载中和失败；写操作期间禁止重复提交，`onSubmit`、`onOk` 必须返回 Promise。
6. 更新接口是整体覆盖：`PUT` 要提交全部可编辑字段，漏传的非必填字段会被清空。
7. 前端权限只控制显示，不能当作安全边界；密钥不写进前端代码或 `VITE_` 变量。
8. 命名、引号、分号等风格与目标文件现有写法不一致时，以现有写法为准，不顺手重构；第 2、5、6、7 条不适用此例外。

## 目录约定

| 目录 | 放什么 |
| --- | --- |
| `app/<域>/<页面>/page.tsx` | 页面，默认导出；只被该页使用的组件放在同目录 |
| `domains/<域>/` | `api`、`dto`、`enums.ts`、`options.ts`、`util`、`components`（域选择器等跨页面复用组件） |
| `components/` | 与业务域无关的通用组件 |
| `commons/` | 请求基类、公共类型、常量、工具 |
| `router/` | `route.constants.ts` 定义路径和标题，`routes.tsx` 绑定页面 |
| `hooks/` | 全局 hook，如菜单 |

## 完成前检查

- 类型检查、lint、构建通过（新工程为 `pnpm typecheck`、`pnpm lint`、`pnpm build`）。已有工程本身就有报错时，对比改动前后，不新增错误，并说明原有错误。
- 在浏览器中走一遍改动的流程，包括接口报错和空数据；无法运行时明确说明未验证。
- 新页面已登记路由常量、路由表和菜单；接口路径、字段、枚举值与后端核对过。
- 翻页、筛选、重置、删除末页最后一条后，列表仍正确。

## 脚手架

脚本只依赖 Python 3.9+ 标准库。下文 `<skill>` 指本文件所在目录。

### 新增实体

先看目标域现有代码，再加 `--dry-run` 查看文件清单，然后执行：

```bash
python <skill>/scripts/scaffold.py entity --project . \
  --domain masterdata --domain-label 基础数据 \
  --entity Material --label 物料 \
  --field "code:String:编码:required,query,keyword" \
  --field "name:String:名称:required,keyword" \
  --field "status:MaterialStatus(DRAFT=草稿,ENABLED=启用):状态:required,query" \
  --field "description:Text:描述"
```

- 字段格式与后端脚手架相同，前后端可用同一组 `--field`。引用已有枚举写 `MaterialStatus()`。完整说明见 `--help`。
- 生成 DTO、API、选择器、列表页和表单，并更新域内的聚合导出。遇到同名文件时整体中止，不覆盖。
- 本脚手架创建的工程会自动登记路由和菜单；其他工程会打印需手工登记的内容，按该工程现有写法添加。
- `--form modal` 用弹窗，默认抽屉。`--plural` 须与后端路径一致。

生成物是起点。随后按需补充：状态颜色、隐藏次要列和筛选项、字段联动、关联选择器、状态操作。时间字段的 `query` 是精确匹配，需要区间时前后端一起改。

### 新建工程

工程名、输出目录、对接租户端还是平台端不明确时先问用户。

```bash
python <skill>/scripts/scaffold.py init --out ./demo-web --name demo-web --title 演示系统 \
  --side tenant --backend-url http://localhost:8080
```

生成后：

1. `pnpm install`，再执行 `pnpm typecheck && pnpm lint && pnpm build`；提交 `pnpm-lock.yaml`。
2. 核对 `domains/auth/api/auth.api.ts` 的登录和当前用户接口。后端模板不含登录接口，需先在后端实现。
3. 需要权限控制时，在 `main.tsx` 的 `fetchAuthorization` 接入权限接口（见 patterns.md「权限」）。
