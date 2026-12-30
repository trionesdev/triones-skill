import {useState} from "react"
import {MenuFoldOutlined, MenuUnfoldOutlined} from "@ant-design/icons"
import {Button, Layout, Menu} from "antd"
import {Outlet, useMatches} from "react-router"
import {ActorDropdown} from "./ActorDropdown.tsx"
import {useNavMenus} from "../../hooks/useNavMenus.tsx"
import styles from "./core-layout.module.less"

const CoreLayout = () => {
    const [collapsed, setCollapsed] = useState(false)
    const menus = useNavMenus()
    const selectedKeys = useMatches().map((match) => match.id)
    // 直接打开深层链接时展开所在分组
    const openKeys = menus
        .filter((menu) => menu && 'children' in menu && menu.children?.some((child) => selectedKeys.includes(String(child?.key))))
        .map((menu) => String(menu?.key))

    return <Layout className={styles.layout}>
        <Layout.Header className={styles.header}>
            <div className={styles.title}>__TITLE__</div>
            <ActorDropdown/>
        </Layout.Header>
        <Layout>
            <Layout.Sider theme="light" width={220} collapsedWidth={60} collapsed={collapsed}>
                <div className={styles.sider}>
                    <Menu className={styles.menu} mode="inline" items={menus}
                          selectedKeys={selectedKeys} defaultOpenKeys={openKeys}/>
                    <Button type="text" size="large" block aria-label={collapsed ? '展开菜单' : '收起菜单'}
                            icon={collapsed ? <MenuUnfoldOutlined/> : <MenuFoldOutlined/>}
                            onClick={() => setCollapsed(!collapsed)}/>
                </div>
            </Layout.Sider>
            <Layout.Content className={styles.content}>
                <Outlet/>
            </Layout.Content>
        </Layout>
    </Layout>
}

export default CoreLayout
