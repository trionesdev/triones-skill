import type {ReactNode} from "react"
import {AppstoreOutlined, DashboardOutlined} from "@ant-design/icons"
import {useAuthorization} from "@trionesdev/auth-react"
import type {RouteType} from "@trionesdev/react-router-auth"
import type {MenuProps} from "antd"
import {useNavigate} from "react-router"
import {RouteConstants} from "../router/route.constants.ts"

type MenuRoute = RouteType & { icon?: ReactNode }
type MenuItem = NonNullable<MenuProps['items']>[number]
type MenuGroup = { key: string, label: string, icon?: ReactNode, children: MenuRoute[] }

const menus: (MenuRoute | MenuGroup)[] = [
    {...RouteConstants.DASHBOARD, icon: <DashboardOutlined/>},
    // scaffold:menus
]

/** 由路由常量生成菜单；路由声明了 permission 时按权限隐藏，没有可见子项的分组一并隐藏 */
export const useNavMenus = (): MenuItem[] => {
    const navigate = useNavigate()
    const {hasAll} = useAuthorization()

    const toItem = (route: MenuRoute) => ({
        key: route.id!,
        label: route.label,
        icon: route.icon,
        onClick: () => navigate(route.path!()),
    })
    const visible = (route: MenuRoute) => !route.permission || hasAll(route.permission)

    return menus.flatMap((menu): MenuItem[] => {
        if (!('children' in menu)) {
            return visible(menu) ? [toItem(menu)] : []
        }
        const children = menu.children.filter(visible).map(toItem)
        return children.length ? [{key: menu.key, label: menu.label, icon: menu.icon ?? <AppstoreOutlined/>, children}] : []
    })
}
