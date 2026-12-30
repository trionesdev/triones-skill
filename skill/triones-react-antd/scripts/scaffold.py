#!/usr/bin/env python3
"""Triones React + Ant Design 脚手架（仅依赖标准库，Python 3.9+）。

  scaffold.py init   --out DIR --name NAME [--title T] [--side tenant|admin] [--port P] [--backend-url URL]
  scaffold.py entity --project DIR --domain D --entity E --label L --field SPEC ...

字段 SPEC 与 triones-java-spring-boot 的脚手架一致：name:type[:中文名[:flags]]
  type   String Text Integer Long BigDecimal Boolean Instant LocalDate
         或枚举 EnumName(A=标签,B=标签)；引用域内已有枚举写 EnumName()
  flags  逗号分隔：required 必填 / query 作为筛选条件 / keyword 参与关键字查询（仅 String、Text）
"""
import argparse
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
IDENT = re.compile(r"[a-z][A-Za-z0-9]*")
PASCAL = re.compile(r"[A-Z][A-Za-z0-9]*")
TS_TYPES = {"String": "string", "Text": "string", "Integer": "number", "BigDecimal": "number", "Boolean": "boolean",
            "Long": "string | number",  # 后端对超出 JS 安全整数的 Long 输出字符串
            "Instant": "number", "LocalDate": "string"}
FLAGS = {"required", "query", "keyword"}
RESERVED = {"id", "tenantId", "createdAt", "createdBy", "updatedAt", "updatedBy", "deleted", "keyword", "pageNum", "pageSize"}
WIDTHS = {"String": 160, "Text": 240, "Integer": 100, "Long": 140, "BigDecimal": 120, "Boolean": 90, "Instant": 170, "LocalDate": 120}
BOOL_OPTIONS = '[{label: "是", value: true}, {label: "否", value: false}]'


def die(message):
    sys.exit(f"错误：{message}")


def split_words(name, sep):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", sep, name).lower()


def pluralize(word):
    if re.search(r"[^aeiou]y$", word):
        return word[:-1] + "ies"
    return word + ("es" if re.search(r"(s|x|z|ch|sh)$", word) else "s")


def pascal(kebab):
    return "".join(w[:1].upper() + w[1:] for w in kebab.split("-"))


def check_text(value, what):
    # 文案会进入 JSX 属性、TS 字符串和 HTML
    if not value or re.search(r"[<>{}\"'\\`&\n]", value):
        die(f"{what}为空或含有特殊字符：{value}")
    return value


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    # 修改已有文件时保留其换行符，避免整份文件出现在 diff 中
    crlf = path.is_file() and b"\r\n" in path.read_bytes()
    with open(path, "w", encoding="utf-8", newline="\r\n" if crlf else "\n") as f:
        f.write(text)


def read(path):
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------- init
def cmd_init(a):
    if not re.fullmatch(r"[a-z][a-z0-9-]*", a.name):
        die("name 只能含小写字母、数字、连字符")
    if not re.fullmatch(r"https?://[A-Za-z0-9.:-]+/?", a.backend_url):
        die(f"后端地址应为 http(s)://主机[:端口]：{a.backend_url}")
    tenant = a.side == "tenant"
    tokens = {
        "__NAME__": a.name,
        "__TITLE__": check_text(a.title or a.name, "标题"),
        "__PORT__": str(a.port),
        "__BACKEND_URL__": a.backend_url.rstrip("/"),
        "__API_PREFIX__": f"/{a.side}-api",
        "__TOKEN_KEY__": "TenantAccessToken" if tenant else "AdminAccessToken",
        "__SIGN_IN_PATH__": "/tenant/auth/sign-in/member-account" if tenant else "/admin/auth/sign-in/account",
        "__PROFILE_PATH__": "/tenant/actor/profile" if tenant else "/admin/auth/actor/profile",
        "__TENANT_SERIAL_FIELD__\n": '''                <Form.Item name="tenantSerial" label="企业码" rules={[{required: true, message: '请输入企业码'}]}>
                    <Input autoComplete="organization"/>
                </Form.Item>
''' if tenant else "",
    }
    out = Path(a.out).resolve()
    if out.exists() and any(out.iterdir()):
        die(f"目录非空：{out}")
    source = ASSETS / "project"
    # 跳过把模板当工程打开时留下的产物
    skip = {"node_modules", "dist", ".idea", ".vscode"}
    for src in sorted(p for p in source.rglob("*") if p.is_file()):
        rel = src.relative_to(source)
        if skip & set(rel.parts) or src.suffix == ".tsbuildinfo" or src.name == "pnpm-lock.yaml":
            continue
        text = read(src)
        for key, value in tokens.items():
            text = text.replace(key, value)
        write(out / (".gitignore" if src.name == "gitignore.tmpl" else rel), text)
    print(f"已生成工程：{out}")
    print("下一步：pnpm install && pnpm dev")


# ---------------------------------------------------------------- entity
class Field:
    def __init__(self, spec):
        parts = [p.strip() for p in spec.split(":")]
        if not 2 <= len(parts) <= 4:
            die(f"字段格式应为 name:type[:中文名[:flags]]：{spec}")
        self.name, self.kind = parts[0], parts[1]
        self.label = check_text(parts[2] if len(parts) > 2 and parts[2] else self.name, "字段中文名")
        self.flags = {f.strip() for f in parts[3].split(",") if f.strip()} if len(parts) > 3 else set()
        if not IDENT.fullmatch(self.name):
            die(f"字段名须为 camelCase：{self.name}")
        if self.name in RESERVED:
            die(f"字段 {self.name} 由模板提供，不要声明")
        if self.flags - FLAGS:
            die(f"未知 flags：{', '.join(sorted(self.flags - FLAGS))}")
        self.enum_items = None
        m = re.fullmatch(r"([A-Z][A-Za-z0-9]*)\((.*)\)", self.kind)
        if m:
            self.kind, self.ts, self.enum_items = "Enum", m.group(1), []
            for item in (i.strip() for i in m.group(2).split(",") if i.strip()):
                if not re.fullmatch(r"[A-Z][A-Z0-9_]*=.+", item):
                    die(f"枚举项格式应为 NAME=标签：{item}")
                key, label = item.split("=", 1)
                self.enum_items.append((key, check_text(label, "枚举标签")))
        elif self.kind in TS_TYPES:
            self.ts = TS_TYPES[self.kind]
        else:
            die(f"不支持的类型：{self.kind}")
        if "keyword" in self.flags and self.kind not in ("String", "Text"):
            die(f"keyword 仅支持 String / Text：{self.name}")

    required = property(lambda self: "required" in self.flags)
    query = property(lambda self: "query" in self.flags)
    is_text = property(lambda self: self.kind in ("String", "Text"))
    is_date = property(lambda self: self.kind in ("Instant", "LocalDate"))

    @property
    def max_length(self):
        # 与后端脚手架的列宽一致
        if self.kind == "Text":
            return None
        return 64 if re.search(r"(^code|Code|Id|^no|No)$", self.name) else 255

    def control(self, search=False):
        """返回 (antd 组件名, JSX)"""
        pick, enter = (f'placeholder="{"全部" if search else "请选择" + self.label}"', f'placeholder="请输入{self.label}"')
        clear = "" if self.required and not search else " allowClear"
        if self.kind == "Enum":
            return "Select", f"<Select{clear} options={{{self.ts}Options}} {pick}/>"
        if self.kind == "Boolean":
            return ("Select", f"<Select allowClear options={{{BOOL_OPTIONS}}} {pick}/>") if search else ("Switch", "<Switch/>")
        if self.kind == "Instant":
            return "DatePicker", '<DatePicker showTime style={{width: "100%"}}/>'
        if self.kind == "LocalDate":
            return "DatePicker", '<DatePicker style={{width: "100%"}}/>'
        if self.kind == "Integer":
            return "InputNumber", f'<InputNumber precision={{0}} style={{{{width: "100%"}}}} {enter}/>'
        if self.kind == "BigDecimal":
            return "InputNumber", f'<InputNumber style={{{{width: "100%"}}}} {enter}/>'
        if self.kind == "Long":
            return "InputNumber", f'<InputNumber stringMode precision={{0}} style={{{{width: "100%"}}}} {enter}/>'
        if self.kind == "Text" and not search:
            return "Input", f"<Input.TextArea autoSize={{{{minRows: 3, maxRows: 6}}}} {enter}/>"
        limit = "" if search or not self.max_length else f" maxLength={{{self.max_length}}}"
        return "Input", f"<Input{clear}{limit} {enter}/>"

    @property
    def adapters(self):
        """表单值始终保持接口格式，仅在控件边界与 dayjs 互转"""
        if self.kind == "Boolean":
            return {"valuePropName": '"checked"'}
        if self.is_date:
            to = 'value.format("YYYY-MM-DD")' if self.kind == "LocalDate" else "value.valueOf()"
            return {"getValueProps": f"(value?: {self.ts}) => ({{value: value ? dayjs(value) : undefined}})",
                    "normalize": f"(value: Dayjs | null) => value ? {to} : undefined"}
        return {}

    def form_item(self):
        rules = ""
        if self.required and self.kind != "Boolean":
            verb = "请选择" if self.kind == "Enum" or self.is_date else "请输入"
            white = ", whitespace: true" if self.is_text else ""
            rules = f' rules={{[{{required: true{white}, message: "{verb}{self.label}"}}]}}'
        extra = "".join(f' {k}={v}' if v.startswith('"') else f"\n                       {k}={{{v}}}" for k, v in self.adapters.items())
        return (f'            <Form.Item name="{self.name}" label="{self.label}"{rules}{extra}>\n'
                f"                {self.control()[1]}\n            </Form.Item>")

    def search_item(self):
        extra = "" if self.kind == "Boolean" else "".join(f", {k}: {v}" for k, v in self.adapters.items())
        return f'{{label: "{self.label}", name: "{self.name}", children: {self.control(True)[1]}{extra}}}'

    def column(self):
        head = f'title: "{self.label}", dataIndex: "{self.name}", width: {WIDTHS.get(self.kind, 110)}'
        value = f"value?: {self.ts}"
        if self.kind == "Enum":
            render = f"({value}) => <OptionTag option={{{self.ts}Options.find(option => option.value === value)}} defaultLabel={{value}}/>"
        elif self.kind == "Boolean":
            render = f'({value}) => value ? "是" : "否"'
        elif self.kind == "Instant":
            render = f'({value}) => value ? dayjs(value).format("YYYY-MM-DD HH:mm:ss") : "--"'
        elif self.is_text or self.kind == "LocalDate":
            head += ", ellipsis: true"
            render = f'({value}) => value || "--"'
        else:
            head += ', align: "right"'
            render = f'({value}) => value ?? "--"'
        return f"        {{{head}, render: {render}}},"


def render(name, ctx):
    """{{key}} 独占一行且值为空时删除整行。"""
    out = []
    for line in read(ASSETS / "entity" / f"{name}.tmpl").split("\n"):
        m = re.fullmatch(r"\s*\{\{(\w+)\}\}", line)
        if m and m.group(1) in ctx and ctx[m.group(1)] == "":
            continue
        # 只替换已知键，避免误伤 JSX 的双花括号
        out.append(re.sub(r"\{\{(\w+)\}\}", lambda x: ctx.get(x.group(1), x.group(0)), line))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip("\n") + "\n"


def add_export(text, line):
    target = re.search(r"""from\s*["']([^"']+)["']""", line).group(1)
    bare = re.sub(r"(/index)?\.tsx?$", "", target)
    for found in re.findall(r"""^export\s.*?from\s*["']([^"']+)["']""", text, re.M):
        if re.sub(r"(/index)?\.tsx?$", "", found) == bare:
            return text
    return (text.rstrip("\n") + "\n" if text.strip() else "") + line + "\n"


def add_import(text, line):
    """插到最后一条 import 之后（支持多行 import）"""
    end = 0
    for m in re.finditer(r"""^import\s[^;'"]*?["'][^"']+["'];?[^\S\n]*\n""", text, re.M):
        end = m.end()
    return text[:end] + line + "\n" + text[end:]


def before_marker(text, marker, block):
    m = re.search(rf"^([ \t]*)// {re.escape(marker)}$", text, re.M)
    if not m:
        return None
    block = "\n".join(m.group(1) + line if line else line for line in block.split("\n"))
    return text[:m.start()] + block + "\n" + text[m.start():]


def wire(src, ctx):
    """登记路由和菜单；返回 ({路径: 新内容}, 需要手工处理的说明)"""
    constants, routes, menus = src / "router/route.constants.ts", src / "router/routes.tsx", src / "hooks/useNavMenus.tsx"
    group, key = ctx["DOMAIN"], ctx["ENTITIES"]
    const_line = f'{key}: route("{ctx["domain"]}-{ctx["plural"]}", "{ctx["label"]}", "/{ctx["domain"]}/{ctx["plural"]}"),'
    page = ctx["Entities"] + "Page"
    page_import = f'import {page} from "@app/{ctx["domain"]}/{ctx["plural"]}/page.tsx"'
    route_line = f"{{...RouteConstants.{group}.{key}, element: <{page}/>}},"
    manual = "\n".join(["未找到脚手架标记，路由和菜单需按工程现有写法手工登记：",
                        f"  路由常量  {group}.{key}  标题 {ctx['label']}  路径 /{ctx['domain']}/{ctx['plural']}",
                        f"  页面导入  {page_import}", f"  路由表    {route_line}", f"  菜单      RouteConstants.{group}.{key}"])
    if not all(p.is_file() for p in (constants, routes, menus)):
        return {}, manual
    c, r, m = read(constants), read(routes), read(menus)
    if f"scaffold:route-constants:{group}" in c:
        c = before_marker(c, f"scaffold:route-constants:{group}", const_line)
    else:
        c = before_marker(c, "scaffold:route-constants", f"{group}: {{\n    {const_line}\n    // scaffold:route-constants:{group}\n}},")
    r = before_marker(r, "scaffold:route-imports", page_import)
    r = r and before_marker(r, "scaffold:routes", route_line)
    if f"scaffold:menus:{ctx['domain']}" in m:
        m = before_marker(m, f"scaffold:menus:{ctx['domain']}", f"RouteConstants.{group}.{key},")
    else:
        m = before_marker(m, "scaffold:menus", f'{{\n    key: "{ctx["domain"]}", label: "{ctx["domainLabel"]}", children: [\n'
                                               f"        RouteConstants.{group}.{key},\n        // scaffold:menus:{ctx['domain']}\n    ],\n}},")
    if not (c and r and m):
        return {}, manual
    return {constants: c, routes: r, menus: m}, None


def cmd_entity(a):
    project = Path(a.project).resolve()
    src = project / "src"
    for need in ("commons/http/base.api.ts", "commons/commons.types.ts", "components/option-tag/index.tsx"):
        if not (src / need).is_file():
            die(f"{project} 不是 Triones 前端工程，缺少 src/{need}")
    if not re.fullmatch(r"[a-z][a-z0-9]*", a.domain):
        die("domain 只能含小写字母和数字")
    if not PASCAL.fullmatch(a.entity):
        die("entity 须为 PascalCase")
    fields = [Field(s) for s in a.field]
    names = [f.name for f in fields]
    if len(set(names)) != len(names):
        die("字段名重复")
    label, domain_label = check_text(a.label, "label"), check_text(a.domain_label or a.domain, "domain-label")
    kebab = split_words(a.entity, "-")
    plural = a.plural or pluralize(kebab)
    if not re.fullmatch(r"[a-z][a-z0-9-]*", plural):
        die("plural 须为 kebab-case")
    entity = a.entity[0].lower() + a.entity[1:]
    base = src / "domains" / a.domain

    # 域内聚合文件：已存在则追加
    def current(rel):
        return read(base / rel) if (base / rel).is_file() else ""

    enums_text, options_text, declared = current("enums.ts"), current("options.ts"), {}
    for f in (f for f in fields if f.kind == "Enum"):
        exists = re.search(rf"^export enum {f.ts}\b", enums_text, re.M)
        if f.ts in declared:
            if f.enum_items and f.enum_items != declared[f.ts]:
                die(f"枚举 {f.ts} 重复定义")
            continue
        if f.enum_items:
            if exists:
                die(f"枚举 {f.ts} 已存在，引用请写 {f.ts}()")
            body = "\n".join(f'    {k} = "{k}",' for k, _ in f.enum_items)
            enums_text = enums_text.rstrip("\n") + f"\n\nexport enum {f.ts} {{\n{body}\n}}\n"
            opts = "\n".join(f'    {{label: "{v}", value: {f.ts}.{k}, color: "default"}},' for k, v in f.enum_items)
            options_text = add_import(options_text, f'import {{{f.ts}}} from "./enums.ts"').rstrip("\n")
            options_text += f"\n\nexport const {f.ts}Options = [\n{opts}\n]\n"
        elif not exists or not re.search(rf"^export const {f.ts}Options\b", options_text, re.M):
            die(f"域 {a.domain} 中未找到枚举 {f.ts} 或 {f.ts}Options，新建请写 {f.ts}(A=标签,...)")
        declared[f.ts] = f.enum_items
    enum_names = sorted(declared)
    queries, keywords = [f for f in fields if f.query], [f for f in fields if "keyword" in f.flags]
    searching = bool(queries or keywords)
    display = next((f for f in fields if f.name == "name"), None) or next((f for f in fields if f.kind == "String"), None)

    def object_type(items):
        return "{\n" + "\n".join(f"    {i}" for i in items) + "\n}" if items else "object"

    search_items = ([f'{{label: "关键词", name: "keyword", children: <Input allowClear placeholder="{"/".join(f.label for f in keywords)}"/>}}']
                    if keywords else []) + [f.search_item() for f in queries]
    normal = (["keyword: values.keyword?.trim() || undefined"] if keywords else []) + [
        f"{f.name}: values.{f.name}?.trim() || undefined" if f.is_text else f"{f.name}: values.{f.name}" for f in queries]
    trims = [f"{f.name}: values.{f.name}.trim()," if f.required else f"{f.name}: values.{f.name}?.trim()," for f in fields if f.is_text]
    # antd Switch 未操作时值为 undefined
    trims += [f"{f.name}: !!values.{f.name}," for f in fields if f.kind == "Boolean"]
    date_fields, query_dates = [f for f in fields if f.is_date], [f for f in queries if f.is_date]
    form_antd = sorted({"Form"} | {f.control()[0] for f in fields})
    page_antd = sorted({"Alert", "Button", "Flex", "Modal", "Space", "message"} | ({"Input"} if keywords else set())
                       | {f.control(True)[0] for f in queries}, key=str.lower)
    domain_import = f'import {{{", ".join(n + "Options" for n in enum_names)}}} from "@domains/{a.domain}"' if enum_names else ""
    dayjs_page = any(f.kind == "Instant" for f in fields) or query_dates
    drawer = a.form == "drawer"
    ctx = {
        "domain": a.domain, "DOMAIN": a.domain.upper(), "domainLabel": domain_label, "Entity": a.entity, "entity": entity,
        "Entities": pascal(plural), "ENTITIES": plural.replace("-", "_").upper(), "kebab": kebab, "plural": plural, "label": label,
        "apiEnumImport": f'import type {{{", ".join(enum_names)}}} from "../enums.ts"' if enum_names else "",
        "enumTypeImport": f'import type {{{", ".join(enum_names)}}} from "../enums.ts"\n' if enum_names else "",
        "dtoFields": "\n".join(f"    /** {f.label} */\n    {f.name}?: {f.ts}" for f in fields),
        "queryType": object_type((["keyword?: string"] if keywords else []) + [f"{f.name}?: {f.ts}" for f in queries]),
        "inputType": object_type([f"{f.name}{'' if f.required else '?'}: {f.ts}" for f in fields]),
        "selectArg": "keyword?: string" if keywords else "", "selectParams": "{keyword}" if keywords else "",
        "selectSearch": "showSearch={{filterOption: false}} " if keywords else "", "selectLabel": display.name if display else "id",
        "FormComponent": "DrawerForm" if drawer else "ModalForm",
        "formClose": "onClose={onClose}\n            onCancel={onClose}" if drawer else "onCancel={onClose}",
        "formAntd": ", ".join(form_antd), "dayjsImport": 'import dayjs, {type Dayjs} from "dayjs"' if date_fields else "",
        "optionsImport": domain_import,
        "submitValues": "        const input = {\n            ...values,\n" + "\n".join(f"            {t}" for t in trims) + "\n        }"
                        if trims else "        const input = values",
        "formItems": "\n".join(f.form_item() for f in fields),
        "searchToolbarImport": "SearchToolbar, " if searching else "", "pageAntd": ", ".join(page_antd),
        "pageDayjsImport": ('import dayjs, {type Dayjs} from "dayjs"' if query_dates else 'import dayjs from "dayjs"') if dayjs_page else "",
        "optionTagImport": 'import {OptionTag} from "@components/option-tag"' if enum_names else "", "pageOptionsImport": domain_import,
        "pageTypes": ", ".join([f"{a.entity}DTO"] + enum_names),
        "searchHandler": f"    const search = (values: {a.entity}QueryParams = {{}}) => {{\n        setQuery(current => ({{\n            pageNum: 1,\n"
                         "            pageSize: current.pageSize,\n" + "\n".join(f"            {n}," for n in normal) + "\n        }))\n    }\n"
                         if searching else "",
        "searchToolbar": "            <SearchToolbar\n                items={[\n" + "\n".join(f"                    {i}," for i in search_items)
                         + "\n                ]}\n                onSearch={search}\n                onReset={() => search()}\n            />" if searching else "",
        "deleteContent": f'record.{display.name} ? `确定删除“${{record.{display.name}}}”吗？` : "确定删除该{label}吗？"' if display else f'"确定删除该{label}吗？"',
        "columns": "\n".join(f.column() for f in fields),
        "scrollX": str(128 + sum(WIDTHS.get(f.kind, 110) for f in fields)),
    }

    created = {
        base / f"dto/{kebab}.dto.ts": render("dto.ts", ctx),
        base / f"api/{kebab}.api.ts": render("api.ts", ctx),
        base / f"components/{kebab}-select/index.tsx": render("select.tsx", ctx),
        src / "app" / a.domain / plural / "page.tsx": render("page.tsx", ctx),
        src / "app" / a.domain / plural / f"{a.entity}Form.tsx": render("Form.tsx", ctx),
    }
    conflicts = [p for p in created if p.exists()]
    if conflicts:
        die("以下文件已存在，未做任何修改：\n  " + "\n  ".join(str(p.relative_to(project)) for p in conflicts))

    updated = {}
    comp = "components/index.ts" if (base / "components/index.ts").is_file() or not (base / "components/index.tsx").is_file() else "components/index.tsx"
    updated[base / "dto/index.ts"] = add_export(current("dto/index.ts"), f'export * from "./{kebab}.dto.ts"')
    updated[base / comp] = add_export(current(comp), f'export {{{a.entity}Select}} from "./{kebab}-select"')
    api_index = current("api/index.ts")
    if re.search(rf"\b{entity}Api\b", api_index):
        die(f"域 {a.domain} 的 api/index.ts 已有 {entity}Api，未做任何修改")
    api_index = add_import(api_index, f'import {{{a.entity}Api}} from "./{kebab}.api.ts"').rstrip("\n")
    updated[base / "api/index.ts"] = api_index + ("\n" if "export const" in api_index else "\n\n") + f"export const {entity}Api = new {a.entity}Api()\n"
    if enum_names:
        updated[base / "enums.ts"], updated[base / "options.ts"] = enums_text.lstrip("\n"), options_text.lstrip("\n")
    index = current("index.ts")
    for line in ['export * from "./dto"'] + (['export * from "./enums.ts"', 'export * from "./options.ts"'] if enum_names else []):
        index = add_export(index, line)
    if not current("index.ts"):
        index = add_export(add_export(index, 'export * from "./api"'), 'export * from "./components"')
    updated[base / "index.ts"] = index
    wired, manual = wire(src, ctx)
    updated.update(wired)
    updated = {p: t for p, t in updated.items() if not p.is_file() or read(p) != t}

    for files in (created, updated):
        for path, text in files.items():
            print(f"{'修改' if path.is_file() else '新建'} {path.relative_to(project).as_posix()}")
            if not a.dry_run:
                write(path, text)
    if manual:
        print(manual)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="生成新工程")
    p.add_argument("--out", required=True)
    p.add_argument("--name", required=True, help="package.json 名称")
    p.add_argument("--title", help="系统标题，默认同 name")
    p.add_argument("--side", choices=["tenant", "admin"], default="tenant", help="对接的后端端侧，决定 /tenant-api 或 /admin-api")
    p.add_argument("--port", type=int, default=3000)
    p.add_argument("--backend-url", default="http://localhost:8080", help="开发代理的后端地址")
    p.set_defaults(func=cmd_init)
    p = sub.add_parser("entity", help="为已有工程生成实体的接口层、选择器、列表页和表单")
    p.add_argument("--project", default=".")
    p.add_argument("--domain", required=True)
    p.add_argument("--domain-label", help="菜单分组名，仅在新建分组时使用")
    p.add_argument("--entity", required=True)
    p.add_argument("--label", required=True)
    p.add_argument("--field", action="append", required=True, metavar="SPEC", help="可重复，格式见上文")
    p.add_argument("--plural", help="URL 复数形式，须与后端一致；默认按英文规则推断")
    p.add_argument("--form", choices=["drawer", "modal"], default="drawer", help="表单容器，字段少于 5 个可用 modal")
    p.add_argument("--dry-run", action="store_true", help="只列出文件，不写入")
    p.set_defaults(func=cmd_entity)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
