import type {RouteObject} from "@trionesdev/react-router-auth"
import {Navigate} from "react-router"
import SignInPage from "@app/auth/sign-in/page.tsx"
import DashboardPage from "@app/dashboard/page.tsx"
import {ErrorBoundary} from "@app/error"
import CoreLayout from "@app/layout/CoreLayout.tsx"
import {RouteConstants} from "./route.constants.ts"
// scaffold:route-imports

export const routes: RouteObject[] = [
    {...RouteConstants.SIGN_IN, element: <SignInPage/>},
    {
        path: () => '/', element: <CoreLayout/>, ErrorBoundary, children: [
            {index: true, element: <Navigate to={RouteConstants.DASHBOARD.path()} replace/>},
            {...RouteConstants.DASHBOARD, element: <DashboardPage/>},
            // scaffold:routes
        ],
    },
    {path: () => '*', anonymous: true, element: <Navigate to="/" replace/>},
]
