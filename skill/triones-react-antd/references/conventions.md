# 编码规范

## 目录
- [命名](#命名)
- [API 层](#api-层)
- [DTO、枚举与选项](#dto枚举与选项)
- [列表页](#列表页)
- [表单](#表单)
- [数据格式](#数据格式)
- [路由与菜单](#路由与菜单)
- [反馈与错误](#反馈与错误)
- [样式](#样式)
- [工程配置](#工程配置)

## 命名

| 对象 | 规则 | 示例 |
| --- | --- | --- |
| 域目录 | 小写，与后端域一致 | `masterdata` |
| 页面目录 | kebab-case，列表用复数 | `materials`、`receipt-order-form` |
| 页面组件 | `XxxPage`，默认导出 | `MaterialsPage` |
| 其他组件 | PascalCase 文件，具名导出 | `MaterialForm.tsx` |
| API | 类 `XxxApi`，文件 `xxx.api.ts`，实例 `xxxApi` | `materialApi` |
| DTO | `XxxDTO`、`XxxSimpleDTO`、`XxxDetailsDTO`，文件 `xxx.dto.ts` | |
| 入参 | `XxxInput`、`XxxQueryParams`，写在对应 api 文件 | |
| 枚举与选项 | `XxxStatus` 与 `XxxStatusOptions` | |

导入使用别名 `@app`、`@commons`、`@components`、`@domains`；域内部用相对路径，不从自己的 `@domains/<域>` 导入，避免循环依赖。纯类型用 `import type`。

## API 层

```ts
export class MaterialApi extends BaseApi {
    private baseUri = "/masterdata"

    getMaterialPage(params: PageParams & MaterialQueryParams) {
        return this.get<PageInfo<MaterialDTO>>(`${this.baseUri}/material/page`, {params})
    }
}
```

| 操作 | 方法名 | 路径 |
| --- | --- | --- |
| 创建 | `createXxx` | `POST materials` |
| 更新、删除、详情 | `updateXxxById`、`deleteXxxById`、`getXxxById` | `PUT` / `DELETE` / `GET materials/{id}` |
| 列表、分页 | `getXxxList`、`getXxxPage` | `GET material/list`、`GET material/page` |
| 状态动作 | `submitXxx`、`releaseXxx` | `PUT materials/{id}/release` |

- 新代码查询用 `get`；目标域已统一用 `query` 时沿用。
- 实例在 `api/index.ts` 中创建并导出，全局复用。
- 拦截器已返回响应体，不要再取 `.data`。
- 详情不存在时后端返回空响应体而不是 404，取到后先判空。

## DTO、枚举与选项

```ts
export const MaterialStatusOptions = [
    {label: "草稿", value: MaterialStatus.DRAFT, color: "default"},
    {label: "启用", value: MaterialStatus.ENABLED, color: "success"},
]
```

- DTO 用 `interface`，字段可选；`XxxInput` 中必填字段不可选，由类型约束提交内容。
- 颜色：草稿和作废 `default`，进行中 `processing`，成功 `success`，警示 `warning`，禁用或失败 `error`。
- 展示枚举用 `<OptionTag option={XxxOptions.find(...)} defaultLabel={value}/>`，未知值仍能显示原值。

## 列表页

结构为：外层 `Flex vertical`（占满高度、`PANEL_PADDING` 内边距）→ `SearchToolbar` → 错误 `Alert` → `Box fit` 内的 `GridTable fit`。以脚手架生成的 `page.tsx` 为准。

- 分页和筛选放在同一个 `query` 状态，由 `useRequest` 的 `refreshDeps: [query]` 触发。不要再写一个 `useEffect` 调用查询，否则会请求两次。
- 查询和重置都把 `pageNum` 置 1；增删改后用 `refresh()`，保留当前条件和页码。
- 必须把 `pageNum`、`pageSize` 传给接口，并绑定 `pagination` 的 `total` 与 `onChange`。
- 列都设 `width`，`scroll.x` 为列宽之和，操作列 `fixed: "right"`；长文本加 `ellipsis`，空值显示 `--`。
- 数字 `0` 和 `false` 是有效值，判空用 `??`，不用 `||`。

## 表单

| 场景 | 容器 |
| --- | --- |
| 少量字段 | `ModalForm` |
| 一般实体 | `DrawerForm` |
| 含明细行或字段很多 | 独立页面，见 patterns.md |

- 由父组件条件挂载：`{editing && <XxxForm id={editing.id} .../>}`。卸载即清空，不会残留上一条数据，也会丢弃未返回的旧请求。
- 编辑时按 ID 重新查询，不直接使用列表行；加载期间用 `loading`，数据到达后再以 `initialValues` 挂载表单。
- `onSubmit` 返回 Promise，错误交给 `onSubmitError`。在 `onSubmit` 里自行 `.then().catch()` 而不返回，组件无法显示提交中，会重复提交。
- 字符串必填加 `whitespace: true`，提交前 `trim()`；`maxLength` 与数据库列宽一致。
- `Switch` 未操作时值为 `undefined`，提交时转成布尔值。
- 有些字段不在表单中展示但会被更新接口覆盖时，把原值一并提交。

## 数据格式

| 后端类型 | 前端类型 | 说明 |
| --- | --- | --- |
| `Instant` | `number` | 毫秒时间戳，查询参数相同 |
| `LocalDate` | `string` | `YYYY-MM-DD` |
| `Long` | `string \| number` | 超出安全整数范围时为字符串，不要用 `Number()` 转换 |
| `BigDecimal` | `number` | 金额、数量的累计以后端结果为准 |
| 分页 | `PageInfo<T>` | `{pageNum, pageSize, total, pages, rows}` |

表单值始终保持接口格式，只在 `DatePicker` 上与 dayjs 互转：

```tsx
<Form.Item name="producedAt" label="生产时间"
           getValueProps={(value?: number) => ({value: value ? dayjs(value) : undefined})}
           normalize={(value: Dayjs | null) => value ? value.valueOf() : undefined}>
    <DatePicker showTime/>
</Form.Item>
```

日期型（`LocalDate`）用 `value.format("YYYY-MM-DD")`，不要用 `toISOString()`，时区会使日期差一天。

## 路由与菜单

- 路径只在 `RouteConstants` 定义，跳转用 `RouteConstants.X.Y.path()`，不手写字符串。
- 使用 hash 路由。详情和编辑页的 ID 放查询串：`` `${path()}?id=${id}` ``，用 `useSearchParams` 读取。
- 默认需要登录，匿名页面设 `anonymous: true`。需要权限的页面设 `permission`，菜单自动按它隐藏。
- `createHashRouter(routes)` 只能在模块级调用一次。它会就地改写路由对象，在组件内调用会反复重建路由并重复包装鉴权。
- 不用路由的 `lazy` 字段：`permission` 只对 `element`、`Component` 生效。需要拆包时用 `React.lazy` 配合 `Suspense`。

## 反馈与错误

- 请求失败时 `error.message` 可直接展示：业务错误（HTTP 460）为后端文案，其他为统一文案。401 由请求基类清除令牌并跳转登录页。
- 列表加载失败用页内 `Alert` 加重试按钮；写操作失败用 `message.error`；登录等表单级错误显示在表单内。
- 成功提示用 `message.success`。删除、提交等不可逆操作用 `Modal.useModal()` 的 `modal.confirm`，并渲染 `contextHolder`；`onOk` 为 async，使按钮保持加载中。
- 不要空 `catch`，也不要只 `console.error`。

## 样式

- 优先用 antd 与 antd-react-ext 组件属性；少量布局用内联 `style`，成块样式用同目录的 `xxx.module.less`。
- 不全局覆盖 `.ant-*`。主题差异通过 `ConfigProvider` 的 `theme` 调整。
- 图标按钮必须有 `aria-label`。

## 工程配置

- 包管理用 pnpm，提交 `pnpm-lock.yaml`。`@trionesdev/*` 为预发布版本，固定版本号，升级后需回归。
- TypeScript 保持 6.x：`typescript-eslint` 目前不支持 TypeScript 7，会直接报错退出。升级前先确认其支持情况。
- 新增依赖前先看 `ahooks`、`lodash-es`、`antd-react-ext` 是否已有；`lodash-es` 按名导入。
- 本地后端地址写在 `.env.local` 的 `SERVER_PROXY_TARGET`，不提交。
