import {Button, Result} from "antd"
import {isRouteErrorResponse, useRouteError} from "react-router"

export const ErrorBoundary = () => {
    const error = useRouteError()
    const notFound = isRouteErrorResponse(error) && error.status === 404
    return <Result
        status={notFound ? '404' : 'error'}
        title={notFound ? '页面不存在' : '页面出错了'}
        subTitle={error instanceof Error ? error.message : undefined}
        extra={<Button type="primary" onClick={() => {
            window.location.hash = '#/'
            window.location.reload()
        }}>返回首页</Button>}
    />
}
