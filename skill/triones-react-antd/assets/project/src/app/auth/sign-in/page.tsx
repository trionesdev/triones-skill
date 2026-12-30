import {useAuthentication} from "@trionesdev/auth-react"
import {useRequest} from "ahooks"
import {Alert, Button, Form, Input} from "antd"
import {useNavigate} from "react-router"
import {authApi} from "@domains/auth/api"
import type {AccountSignInInput, ActorProfile} from "@domains/auth"
import styles from "./sign-in.module.less"

const SignInPage = () => {
    const navigate = useNavigate()
    const {setActor} = useAuthentication<ActorProfile>()
    const {run: signIn, loading, error} = useRequest(async (values: AccountSignInInput) => {
        await authApi.accountSignIn(values)
        return authApi.getActorProfile()
    }, {
        manual: true,
        onSuccess: (actor) => {
            setActor?.(actor)
            navigate('/', {replace: true})
        },
    })

    return <div className={styles.page}>
        <div className={styles.panel}>
            <h1 className={styles.title}>__TITLE__</h1>
            <Form<AccountSignInInput> layout="vertical" size="large" onFinish={signIn} disabled={loading}>
__TENANT_SERIAL_FIELD__
                <Form.Item name="account" label="账号" rules={[{required: true, message: '请输入账号'}]}>
                    <Input autoComplete="username"/>
                </Form.Item>
                <Form.Item name="password" label="密码" rules={[{required: true, message: '请输入密码'}]}>
                    <Input.Password autoComplete="current-password"/>
                </Form.Item>
                {error && <Form.Item><Alert type="error" showIcon title={error.message || '登录失败，请重试'}/></Form.Item>}
                <Button type="primary" htmlType="submit" block loading={loading}>登录</Button>
            </Form>
        </div>
    </div>
}

export default SignInPage
