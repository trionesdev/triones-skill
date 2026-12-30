import {LogoutOutlined, UserOutlined} from "@ant-design/icons"
import {useAuthentication} from "@trionesdev/auth-react"
import {Avatar, Dropdown, Space} from "antd"
import type {ActorProfile} from "@domains/auth"

export const ActorDropdown = () => {
    const {actor, signOut} = useAuthentication<ActorProfile>()
    return <Dropdown menu={{
        items: [{key: 'sign-out', label: '退出登录', icon: <LogoutOutlined/>, onClick: () => signOut?.()}],
    }}>
        <Space style={{cursor: 'pointer'}}>
            <Avatar icon={<UserOutlined/>} src={actor?.avatar}/>
            <span>{actor?.nickname || actor?.username}</span>
        </Space>
    </Dropdown>
}
