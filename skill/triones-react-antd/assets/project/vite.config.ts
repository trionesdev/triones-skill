import {defineConfig, loadEnv} from 'vite'
import react from '@vitejs/plugin-react-swc'
import svgr from 'vite-plugin-svgr'
import path from 'node:path'

const src = (dir: string) => path.resolve(import.meta.dirname, 'src', dir)

export default defineConfig(({mode}) => {
    const env = loadEnv(mode, import.meta.dirname, '')
    return {
        plugins: [react(), svgr({svgrOptions: {icon: true}})],
        resolve: {
            alias: {
                '@app': src('app'),
                '@commons': src('commons'),
                '@components': src('components'),
                '@domains': src('domains'),
            },
        },
        server: {
            port: __PORT__,
            proxy: {
                '__API_PREFIX__': {
                    target: env.SERVER_PROXY_TARGET || '__BACKEND_URL__',
                    changeOrigin: true,
                },
            },
        },
    }
})
