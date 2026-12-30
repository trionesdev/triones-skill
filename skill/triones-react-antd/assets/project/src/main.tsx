import {createRoot} from "react-dom/client"
import {legacyLogicalPropertiesTransformer, StyleProvider} from "@ant-design/cssinjs"
import {AuthenticationProvider, AuthorizationProvider} from "@trionesdev/auth-react"
import {ConfigProvider} from "antd"
import zhCN from "antd/es/locale/zh_CN"
import dayjs from "dayjs"
import "dayjs/locale/zh-cn.js"
import {TokenUtils} from "@commons/util/TokenUtils.ts"
import {authApi} from "@domains/auth/api"
import type {ActorProfile} from "@domains/auth"
import {AppRouter} from "./router"
import "./index.css"

dayjs.locale('zh-cn')

// 以下回调是 Provider 的 effect 依赖，必须保持引用稳定，不要改成 JSX 内联函数
const fetchActor = async () => TokenUtils.getToken().accessToken ? await authApi.getActorProfile() : null

const toSignIn = () => {
    window.location.hash = '#/sign-in'
}

const signOut = () => {
    TokenUtils.removeToken()
    toSignIn()
}

// 接入权限接口后返回 {master, permissions}；返回空对象表示没有任何权限，声明了 permission 的路由不可访问
const fetchAuthorization = async () => ({})

createRoot(document.getElementById('root')!).render(
    <StyleProvider transformers={[legacyLogicalPropertiesTransformer]}>
        <ConfigProvider locale={zhCN}>
            <AuthenticationProvider<ActorProfile | null> actorRequest={fetchActor} onUnAuthenticated={toSignIn}
                                                         onSignOut={signOut}>
                <AuthorizationProvider authorizationRequest={fetchAuthorization}>
                    <AppRouter/>
                </AuthorizationProvider>
            </AuthenticationProvider>
        </ConfigProvider>
    </StyleProvider>
)
