import {createHashRouter} from "@trionesdev/react-router-auth"
import {RouterProvider} from "react-router"
import {routes} from "./routes.tsx"

// 在模块级创建一次：createHashRouter 会就地改写 routes，重复调用会重复包装鉴权
const router = createHashRouter(routes)

export const AppRouter = () => <RouterProvider router={router}/>
