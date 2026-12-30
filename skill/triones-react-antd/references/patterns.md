# 进阶写法

## 目录
- [选择器](#选择器)
- [独立表单页](#独立表单页)
- [可编辑明细](#可编辑明细)
- [状态操作](#状态操作)
- [详情页](#详情页)
- [权限](#权限)
- [登录与租户](#登录与租户)
- [文件上传与下载](#文件上传与下载)

## 选择器

选择其他实体时用域组件 `XxxSelect`，基于 `FetchSelect` 封装，放在 `domains/<域>/components`。脚手架会生成基础版本。

- `fetchOptions` 必须引用稳定：定义在组件外，或用 `useCallback`。它是内部 effect 的依赖，写成内联函数会在父组件每次渲染时重新请求。
- 远程搜索需传 `showSearch={{filterOption: false}}`；不传 `showSearch` 时不会触发搜索请求。
- 接口返回空数组时会显示 `initialOptions`，不要用它放与搜索无关的内容。
- 编辑回显：选项未加载或当前值不在结果中时会显示 ID。传 `initialOptions={[{id, name}]}`，或用 `labelInValue` 以 `{value, label}` 作为表单值，提交时取 `value`。
- 不使用已废弃的 `fetchRequest`、`dropdownFetch`、`fetchEnable`、`fetchAlways`、`cacheExpire`；对应 `fetchOptions`、`fetchOnOpen`、`fetchEnabled`、`refetchOnOpen`、`cacheTtlSeconds`。
- 依赖其他字段的级联选择：`fetchOptions` 用 `useCallback` 并依赖上级 ID，上级变化时清空下级的值。

枚举选择直接用 `<Select options={XxxOptions}/>`，不必封装。

## 独立表单页

用于主子表或字段较多的单据。路由带可选的 `?id=`：

```tsx
const ReceiptOrderFormPage = () => {
    const [searchParams] = useSearchParams()
    const id = searchParams.get("id") || undefined
    const [form] = Form.useForm<ReceiptOrderInput>()
    const navigate = useNavigate()

    const {data, loading} = useRequest(() => receiptOrderApi.getReceiptOrderAggregateById(id!), {
        ready: !!id,
        refreshDeps: [id],
        onSuccess: (order) => form.setFieldsValue(toFormValues(order)),
        onError: (error) => void message.error(error.message || "加载失败"),
    })
    const readonly = !!data && !canEditReceiptOrder(data.status)

    const {run: save, loading: saving} = useRequest(async (andSubmit: boolean) => {
        const input = toInput(await form.validateFields())
        return andSubmit ? receiptOrderApi.submitReceiptOrder(input) : receiptOrderApi.saveReceiptOrder(input)
    }, {
        manual: true,
        onSuccess: () => {
            void message.success("保存成功")
            navigate(RouteConstants.INVENTORY.RECEIPT_ORDERS.path())
        },
        onError: (error) => {
            // 校验错误已由 antd 显示在字段上
            if ("errorFields" in error) return
            void message.error(error.message || "保存失败，请重试")
        },
    })
    // ...
}
```

- 页面结构：`PageHeader`（标题、返回、保存与提交按钮）→ 可滚动内容区 → `Spin` 包裹 `Form` → `Box` 分组，栅格用 `Row`、`Col`。
- 保存与提交共用同一份入参，对应后端的 `POST orders/save`、`POST orders/submit`。
- 加载中或加载失败时禁用保存，防止用空表单覆盖原数据。
- 接口数据与表单值的转换写成 `toFormValues`、`toInput` 两个纯函数。
- 保存后仍停留在本页时，把新 ID 写回地址：`navigate(url, {replace: true})`，否则再次保存会重复创建。

## 可编辑明细

用 `Form.List` 配合 `Table`，列内放 `Form.Item`：

- `rowKey` 用 `field.key`，不用数组下标，否则删除中间行后输入内容错位。
- `Form.Item` 的 `name` 为 `[field.name, "quantity"]`；读取整行用 `form.getFieldValue(["lines", field.name])`。
- 未渲染成 `Form.Item` 的字段（如行 ID）不会出现在 `onFinish`、`validateFields` 的结果中，用 `<Form.Item name={[field.name, "id"]} hidden><Input/></Form.Item>` 保留。
- 至少一行等整表校验放在 `Form.List` 的 `rules`，并渲染 `Form.ErrorList`。
- 行间计算（金额、合计）用 `Form.useWatch`，结果只作展示，以后端计算为准。

## 状态操作

```ts
// domains/inventory/util/receipt-order.utils.ts
export const canEditReceiptOrder = (status?: ReceiptStatus) => status === ReceiptStatus.DRAFT
```

- 操作列只渲染当前状态允许的按钮；列表、详情、表单页共用同一组 `canXxx`。
- 规则与后端实体保持一致。前端判断只为体验，数据可能已被他人修改，仍需处理后端返回的状态错误并刷新列表。
- 多个动作共用一个 `confirmAction({title, content, okText, danger, task})`，内部统一确认、提示和刷新。

## 详情页

- 轻量详情用 `Drawer`，含版本、明细、流转记录时用独立页面加 `PageHeader`。
- 字段用 `Descriptions`，明细用 `GridTable`；空值显示 `--`。
- 地址缺少 `id`、数据不存在时显示 `Result` 或返回列表，不要渲染空白页。

## 权限

在 `main.tsx` 的 `fetchAuthorization` 返回 `{master, permissions}`：`master` 为真时跳过全部校验，`permissions` 为权限标识数组。接口就绪前保持返回空对象，不要用 `master: true` 占位。

```tsx
// 路由与菜单
MATERIALS: route("masterdata-materials", "物料", "/masterdata/materials", {permission: "masterdata:material"}),

// 按钮
<Authorization value="masterdata:material:delete"><Button danger>删除</Button></Authorization>
```

- 判断逻辑用 `useAuthorization()` 的 `hasAll`、`hasAny`。权限未同步完成时一律返回 `false`。
- 传给 `AuthenticationProvider`、`AuthorizationProvider` 的请求函数定义在模块级，内联函数会导致重复请求。

## 登录与租户

- 登录成功：保存令牌 → 查询当前用户 → `setActor(actor)` → 跳转首页。漏掉 `setActor` 会被立即送回登录页。
- 租户 ID 由后端从令牌解析，前端不传。切换租户后更新令牌并 `window.location.reload()`，清空上一租户的数据。
- 租户端与平台端使用不同的令牌键名，同域部署时不会互相覆盖。

## 文件上传与下载

- 上传用 antd-react-ext 的 `ImageUpload`、`PictureUpload`，或 antd `Upload` 的 `customRequest`，请求仍走 `XxxApi`。
- 前端限制类型和大小仅为提示，后端需再次校验。
- 需要鉴权的下载用 `get<Blob>(url, {responseType: "blob"})`，再以 `URL.createObjectURL` 触发，用完 `revokeObjectURL`。此时失败响应也是 Blob，读不到业务错误文案，需要先转成文本解析。
