#!/usr/bin/env python3
"""Triones Spring Boot 脚手架（仅依赖标准库，Python 3.9+）。

  scaffold.py init   --out DIR --group-id G --artifact-id A [--package P] [--title T]
  scaffold.py entity --project DIR --domain D --entity E --label L --table T --field SPEC ...

字段 SPEC：name:type[:中文名[:flags]]
  type   String Text Integer Long BigDecimal Boolean Instant LocalDate
         或枚举 EnumName(A=标签,B=标签)；引用已存在的枚举写 EnumName()
  flags  逗号分隔：required 必填 / query 精确筛选 / keyword 参与关键字模糊查询（仅 String、Text）
"""
import argparse
import re
import secrets
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
IDENT = re.compile(r"[a-z][A-Za-z0-9]*")
PASCAL = re.compile(r"[A-Z][A-Za-z0-9]*")
PKG = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*")
SQL_TYPES = {"String": "varchar(255)", "Text": "text", "Integer": "integer", "Long": "bigint",
             "BigDecimal": "numeric(20, 6)", "Boolean": "boolean", "Instant": "timestamptz", "LocalDate": "date"}
JAVA_IMPORTS = {"BigDecimal": "java.math.BigDecimal", "Instant": "java.time.Instant", "LocalDate": "java.time.LocalDate"}
FLAGS = {"required", "query", "keyword"}
# 由模板或 BasePO 提供
RESERVED = {"id", "tenantId", "createdAt", "createdBy", "updatedAt", "updatedBy", "deleted", "keyword", "pageNum", "pageSize"}


def die(message):
    sys.exit(f"错误：{message}")


def split_words(name, sep):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", sep, name).lower()


def pluralize(word):
    if re.search(r"[^aeiou]y$", word):
        return word[:-1] + "ies"
    return word + ("es" if re.search(r"(s|x|z|ch|sh)$", word) else "s")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- init
def cmd_init(a):
    package = a.package or a.group_id
    if not PKG.fullmatch(package):
        die(f"包名不合法：{package}")
    if not PKG.fullmatch(a.group_id):
        die(f"groupId 不合法：{a.group_id}")
    if not re.fullmatch(r"[a-z][a-z0-9-]*", a.artifact_id):
        die("artifactId 只能含小写字母、数字、连字符")
    title = a.title or a.artifact_id
    if re.search(r'[<>&"\\]', title):
        die('title 不能含 < > & " \\')
    out = Path(a.out).resolve()
    if out.exists() and any(p.name != ".git" for p in out.iterdir()):
        die(f"目标目录非空：{out}")

    tokens = {"__PACKAGE_PATH__": package.replace(".", "/"), "__PACKAGE__": package,
              "__GROUP_ID__": a.group_id, "__ARTIFACT_ID__": a.artifact_id, "__TITLE__": title}

    def render(text):
        for k, v in tokens.items():
            text = text.replace(k, v)
        return text

    source = ASSETS / "project"
    # 跳过 IDE 把模板当工程打开时留下的产物
    skip = {"target", ".idea", ".vscode"}
    for src in sorted(p for p in source.rglob("*") if p.is_file() and not skip & set(p.relative_to(source).parts)):
        rel = render(src.relative_to(source).as_posix())
        if rel.endswith("ignore.tmpl"):
            rel = "." + rel[: -len(".tmpl")]
        write(out / rel, render(src.read_text(encoding="utf-8")))

    resources = out / "serve/src/main/resources"
    example = (resources / "application-example.properties").read_text(encoding="utf-8")
    write(resources / "application-local.properties",
          example.replace("jwt.secret=", "jwt.secret=" + secrets.token_urlsafe(24)))  # 恰为 32 字节
    print(f"已生成工程：{out}")
    print("下一步：填写 serve/src/main/resources/application-local.properties 的数据源")


# ---------------------------------------------------------------- entity
class Field:
    def __init__(self, spec, enum_pkg):
        parts = [p.strip() for p in spec.split(":")]
        if not 2 <= len(parts) <= 4:
            die(f"字段格式应为 name:type[:中文名[:flags]]：{spec}")
        self.name, kind = parts[0], parts[1]
        self.label = parts[2] if len(parts) > 2 and parts[2] else self.name
        self.flags = {f.strip() for f in parts[3].split(",") if f.strip()} if len(parts) > 3 else set()
        if not IDENT.fullmatch(self.name):
            die(f"字段名须为 camelCase：{self.name}")
        if self.name in RESERVED:
            die(f"字段 {self.name} 由模板提供，不要声明")
        if self.flags - FLAGS:
            die(f"未知 flags：{', '.join(sorted(self.flags - FLAGS))}")
        if '"' in self.label or "'" in self.label or "*/" in self.label:
            die(f"字段中文名含非法字符：{self.label}")
        self.column = split_words(self.name, "_")
        self.enum_items = None
        self.import_ = None
        m = re.fullmatch(r"([A-Z][A-Za-z0-9]*)\((.*)\)", kind)
        if m:
            self.type, self.sql = m.group(1), "varchar(32)"
            self.enum_items = [i.strip() for i in m.group(2).split(",") if i.strip()]
            for item in self.enum_items:
                if not re.fullmatch(r'[A-Z][A-Z0-9_]*=[^"\\]+', item):
                    die(f"枚举项格式应为 NAME=标签：{item}")
            self.import_ = f"{enum_pkg}.{self.type}"
        elif kind in SQL_TYPES:
            self.type = "String" if kind == "Text" else kind
            self.sql = "varchar(64)" if kind == "String" and re.search(r"(^code|Code|Id|^no|No)$", self.name) else SQL_TYPES[kind]
            self.import_ = JAVA_IMPORTS.get(kind)
        else:
            die(f"不支持的类型：{kind}")
        if "keyword" in self.flags and self.type != "String":
            die(f"keyword 仅支持 String / Text：{self.name}")

    @property
    def required(self):
        return "required" in self.flags

    @property
    def is_enum(self):
        return self.enum_items is not None

    @property
    def getter(self):
        return "get" + self.name[0].upper() + self.name[1:]


def import_lines(fields, java):
    names = sorted({f.import_ for f in fields if f.import_ and f.import_.startswith("java.") == java})
    return "\n".join(f"import {n};" for n in names)


def declare(field, *annotations):
    lines = [f"    /**\n     * {field.label}\n     */"] if field.label != field.name else []
    lines += [f"    {x}" for x in annotations if x]
    return "\n".join(lines + [f"    private {field.type} {field.name};"])


def conditions(fields, entity):
    lines = []
    for f in (f for f in fields if "query" in f.flags):
        test = f"StringUtils.isNotBlank(criteria.{f.getter}())" if f.type == "String" else f"Objects.nonNull(criteria.{f.getter}())"
        lines.append(f"            queryWrapper.eq({test}, {entity}PO::{f.getter}, criteria.{f.getter}());")
    keys = [f for f in fields if "keyword" in f.flags]
    if keys:
        likes = "\n                    .or()".join(f".like({entity}PO::{f.getter}, criteria.getKeyword())" for f in keys)
        lines.append(f"            queryWrapper.and(StringUtils.isNotBlank(criteria.getKeyword()), wrapper -> wrapper\n"
                     f"                    {likes});")
    return "\n".join(lines)


def render(name, ctx):
    """{{key}} 独占一行且值为空时删除整行；末尾折叠多余空行。"""
    text = (ASSETS / "entity" / f"{name}.tmpl").read_text(encoding="utf-8")
    out = []
    for line in text.split("\n"):
        m = re.fullmatch(r"\{\{([\w.]+)\}\}", line)
        if m and ctx[m.group(1)] == "":
            continue
        out.append(re.sub(r"\{\{([\w.]+)\}\}", lambda x: ctx[x.group(1)], line))
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out))
    return re.sub(r"\n+(\n\})", r"\1", text).rstrip("\n") + "\n"


def detect_package(project):
    apps = [p for p in (project / "serve/src/main/java").rglob("*Application.java")
            if "@SpringBootApplication" in p.read_text(encoding="utf-8")]
    if len(apps) != 1:
        die(f"无法在 {project / 'serve'} 下定位唯一的启动类，请用 --package 指定基础包")
    return re.search(r"^package\s+([\w.]+);", apps[0].read_text(encoding="utf-8"), re.M).group(1)


def cmd_entity(a):
    project = Path(a.project).resolve()
    if not (project / "pom.xml").is_file():
        die(f"不是工程根目录：{project}")
    if not PASCAL.fullmatch(a.entity):
        die("--entity 须为 PascalCase")
    if not re.fullmatch(r"[a-z][a-z0-9]*", a.domain):
        die("--domain 须为全小写单词")
    if not re.fullmatch(r"[a-z][a-z0-9_]*", a.table):
        die("--table 须为 snake_case")
    package = a.package or detect_package(project)
    pkg_path = package.replace(".", "/")
    enum_pkg = f"{package}.core.domains.{a.domain}.shared.enums"
    fields = [Field(s, enum_pkg) for s in a.field]
    names = [f.name for f in fields]
    if len(set(names)) != len(names):
        die("字段名重复")

    core = project / f"core/src/main/java/{pkg_path}/core/domains/{a.domain}"
    rest = project / f"interfaces/rest-{a.side}/src/main/java/{pkg_path}/rest/{a.side}/domains/{a.domain}"
    test = project / f"core/src/test/java/{pkg_path}/core/domains/{a.domain}"

    # 源工程 convert / converter 两种目录并存：沿用该域已有的
    def convert_dir(base):
        return "converter" if (base / "internal/converter").is_dir() else "convert"

    entity, var = a.entity, a.entity[0].lower() + a.entity[1:]
    kebab = split_words(entity, "-")
    query = [f for f in fields if "query" in f.flags]
    has_keyword = any("keyword" in f.flags for f in fields)
    enums = [f for f in fields if f.is_enum]

    # 已有枚举可能没有 options()，此时不生成选项接口
    def has_options(f):
        path = core / f"shared/enums/{f.type}.java"
        return not path.exists() or "options()" in path.read_text(encoding="utf-8")

    option_enums = [f for f in enums if has_options(f)]
    query_fields = [declare(f) for f in query] + (["    private String keyword;"] if has_keyword else [])
    if not query_fields:
        die("至少一个字段需要 query 或 keyword，否则列表接口没有筛选条件")
    params = [(f.type, f.name) for f in query] + ([("String", "keyword")] if has_keyword else [])
    param_lines = [f"            @RequestParam(required = false) {t} {n}" for t, n in params]
    paging = ['            @RequestParam(defaultValue = "1") Integer pageNum',
              '            @RequestParam(defaultValue = "10") Integer pageSize']

    def required_annotation(f):
        if not f.required:
            return None
        return f'@Not{"Blank" if f.type == "String" else "Null"}(message = "{f.label}不能为空")'

    optional = [f for f in fields if not f.required]
    constraints = sorted({"NotBlank" if f.type == "String" else "NotNull" for f in fields if f.required})
    changeset = f"{a.domain}-{kebab}" if not kebab.startswith(a.domain) else kebab

    columns = [("id", "varchar(64) PRIMARY KEY")]
    if a.tenant:
        columns.append(("tenant_id", "varchar(64) NOT NULL"))
    columns += [(f.column, f.sql + (" NOT NULL" if f.required else "")) for f in fields]
    columns.append(("created_at", "timestamptz"))
    if a.base == "BaseLogicPO":
        columns.append(("created_by", "varchar(64)"))
    columns.append(("updated_at", "timestamptz"))
    if a.base == "BaseLogicPO":
        columns.append(("updated_by", "varchar(64)"))
    if a.base != "BasePO":
        columns.append(("is_deleted", "boolean NOT NULL DEFAULT false"))

    ctx = {
        "package": package, "domain": a.domain, "Domain": a.domain[0].upper() + a.domain[1:], "DOMAIN": a.domain.upper(),
        "domainLabel": a.domain_label or a.domain, "label": a.label, "Entity": entity, "entity": var,
        "kebab": kebab, "plural": a.plural or pluralize(kebab), "table": a.table, "BasePO": a.base,
        "side": a.side, "Side": a.side.capitalize(), "convertDir": convert_dir(core), "restConvertDir": convert_dir(rest),
        "tenantField": "    private String tenantId;" if a.tenant else "",
        "fields.plain": "\n".join(declare(f) for f in fields),
        "fields.query": "\n".join(query_fields),
        "fields.po": "\n".join(declare(f, None if f.required else "@TableField(updateStrategy = FieldStrategy.ALWAYS)") for f in fields),
        "fields.ro": "\n".join(declare(f, required_annotation(f)) for f in fields),
        "poImports": "import com.baomidou.mybatisplus.annotation.FieldStrategy;\nimport com.baomidou.mybatisplus.annotation.TableField;" if optional else "",
        "validationImports": "\n".join(f"import jakarta.validation.constraints.{c};" for c in constraints),
        "daoImports": "import org.apache.commons.lang3.StringUtils;" if "String" in [t for t, _ in params] else "",
        "conditions": conditions(fields, entity),
        "enumImports": import_lines(option_enums + [f for f in query if f.is_enum], False),
        "optionImport": "import com.trionesdev.commons.model.EnumOption;" if option_enums else "",
        "optionEndpoints": "\n".join(
            f'    @Operation(summary = "{f.label}枚举")\n    @GetMapping("{kebab}/{split_words(f.name, "-")}/options")\n'
            f"    public List<EnumOption> {f.name}Options() {{\n        return {f.type}.options();\n    }}\n" for f in option_enums),
        "listParams": ",\n".join(param_lines), "pageParams": ",\n".join(paging + param_lines),
        "queryBuilder": "\n".join(f"                .{n}({n})" for _, n in params),
        "author": project.name if not a.author else a.author, "changeset": changeset,
        "columns": ",\n".join(f"    {n} {t}" for n, t in columns),
        "index": f"CREATE INDEX IF NOT EXISTS idx_{a.table}_tenant ON {a.table} (tenant_id, id DESC);" if a.tenant else "",
    }
    ctx["controllerImports"] = import_lines(query, True)
    for key, group in (("plain", fields), ("query", query)):
        ctx[f"imports.{key}"] = import_lines(group, False)
        java = import_lines(group, True)
        ctx[f"jimports.{key}"] = java and "\n" + java

    files = {
        core / f"dao/criteria/{entity}Criteria.java": "Criteria.java",
        core / f"dao/po/{entity}PO.java": "PO.java",
        core / f"dao/mapper/{entity}Mapper.java": "Mapper.java",
        core / f"dao/impl/{entity}DAO.java": "DAO.java",
        core / f"dto/{entity}DTO.java": "DTO.java",
        core / f"dto/cmd/{entity}CreateCmd.java": "CreateCmd.java",
        core / f"dto/cmd/{entity}UpdateCmd.java": "UpdateCmd.java",
        core / f"dto/query/{entity}Query.java": "Query.java",
        core / f"internal/entity/{entity}.java": "Entity.java",
        core / f"internal/{ctx['convertDir']}/{entity}DomainConverter.java": "DomainConverter.java",
        core / f"repository/impl/{entity}Repository.java": "Repository.java",
        core / f"manager/impl/{entity}Manager.java": "Manager.java",
        core / f"service/impl/{entity}Service.java": "Service.java",
        test / f"service/{entity}ServiceTest.java": "ServiceTest.java",
        rest / f"controller/ro/{entity}CreateRO.java": "RestWriteRO.Create.java",
        rest / f"controller/ro/{entity}UpdateRO.java": "RestWriteRO.Update.java",
        rest / f"controller/impl/{entity}Controller.java": "Controller.java",
        rest / f"internal/{ctx['restConvertDir']}/{entity}{ctx['Side']}RestConverter.java": "RestConverter.java",
        project / f"db/src/main/resources/db/changelog/{changeset}.sql": "changelog.sql",
    }
    clash = [p for p in files if p.exists()]
    if clash:
        die("以下文件已存在，未做任何修改：\n  " + "\n  ".join(str(p.relative_to(project)) for p in clash))
    outputs = {p: render(t, ctx) for p, t in files.items()}

    # 域级共享文件：已存在则沿用
    constants = rest / f"internal/{ctx['Domain']}RestConstants.java"
    if constants.exists():
        if f"{ctx['DOMAIN']}_PATH" not in constants.read_text(encoding="utf-8"):
            die(f"{constants} 中没有 {ctx['DOMAIN']}_PATH 常量，请先补充")
    else:
        outputs[constants] = render("RestConstants.java", ctx)
    for f in enums:
        path = core / f"shared/enums/{f.type}.java"
        if path.exists():
            continue
        if not f.enum_items:
            die(f"枚举 {f.type} 不存在，需写出枚举项，如 {f.type}(A=标签)")
        items = [i.split("=", 1) for i in f.enum_items]
        outputs[path] = render("Enum.java", {**ctx, "Enum": f.type, "constants": ",\n".join(f'    {n}("{l}")' for n, l in items) + ";"})

    master = project / "db/src/main/resources/db/db.changelog-master.xml"
    master_text = master.read_text(encoding="utf-8")
    if "</databaseChangeLog>" not in master_text:
        die(f"无法解析 {master}")
    include = f'    <include file="./changelog/{changeset}.sql" relativeToChangelogFile="true"/>\n'

    for path in sorted(outputs):
        print(("[dry-run] " if a.dry_run else "新增 ") + path.relative_to(project).as_posix())
        if not a.dry_run:
            write(path, outputs[path])
    if not a.dry_run:
        write(master, master_text.replace("</databaseChangeLog>", include + "</databaseChangeLog>"))
        print(f"修改 {master.relative_to(project).as_posix()}")
    if not a.tenant:
        print(f"注意：{a.table} 没有 tenant_id，须登记到 TenantLineHandler 的忽略表清单")
    elif a.side == "admin":
        print("注意：ADMIN_USER 不自动写入 tenant_id，创建时须显式设置，或改用 --no-tenant 建平台级表")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="生成新工程")
    p.add_argument("--out", required=True)
    p.add_argument("--group-id", required=True)
    p.add_argument("--artifact-id", required=True)
    p.add_argument("--package", help="基础包，默认同 groupId")
    p.add_argument("--title")
    p.set_defaults(func=cmd_init)
    p = sub.add_parser("entity", help="为实体生成全套 CRUD")
    p.add_argument("--project", required=True)
    p.add_argument("--package", help="基础包，默认从启动类推断")
    p.add_argument("--domain", required=True)
    p.add_argument("--domain-label", help="域中文名，用于接口文档分组")
    p.add_argument("--entity", required=True)
    p.add_argument("--label", required=True, help="实体中文名")
    p.add_argument("--table", required=True)
    p.add_argument("--field", action="append", required=True, metavar="SPEC")
    p.add_argument("--side", choices=["tenant", "admin"], default="tenant")
    p.add_argument("--base", choices=["BasePO", "BaseLogicPO", "BaseLogicDelPO"], default="BasePO")
    p.add_argument("--no-tenant", dest="tenant", action="store_false", help="平台级表，不含 tenant_id")
    p.add_argument("--plural", help="URL 复数形式，默认按英文规则推断")
    p.add_argument("--author", help="changeset 作者，默认取工程目录名")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_entity)
    a = parser.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
