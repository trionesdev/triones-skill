import type {RouteType} from "@trionesdev/react-router-auth"

// path 返回完整路径；需要参数的页面用查询串（?id=）。默认需要登录，匿名页面显式设置 anonymous
const route = <P extends string>(id: string, label: string, path: P, options?: Pick<RouteType, 'anonymous' | 'permission'>) =>
    ({id, label, path: () => path, anonymous: false, ...options})

export const RouteConstants = {
    SIGN_IN: route('sign-in', '登录', '/sign-in', {anonymous: true}),
    DASHBOARD: route('dashboard', '首页', '/dashboard'),
    // scaffold:route-constants
}
