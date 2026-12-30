import axios, {type AxiosInstance, type AxiosRequestConfig, type InternalAxiosRequestConfig} from "axios"
import {TrionesErr} from "@trionesdev/commons"

/**
 * 请求基类。成功时直接返回响应体，失败时统一以含 message 的对象拒绝：
 * 业务错误为后端返回的 {code, message}，其余为 TrionesErr。
 */
export abstract class BaseTrionesApi {
    private readonly client: AxiosInstance

    constructor() {
        this.client = axios.create({
            baseURL: this.baseUrl(),
            // 数组参数序列化为 a=1&a=2，与 Spring 的 @RequestParam List 对应
            paramsSerializer: {indexes: null},
        })
        this.client.interceptors.request.use((config) => {
            this.beforeRequest(config)
            return config
        })
        this.client.interceptors.response.use(
            (response) => response.data,
            (error) => {
                const status = error?.response?.status
                if (!status) {
                    return Promise.reject(new TrionesErr(500, '网络异常，请稍后再试'))
                }
                if (status === 401) {
                    this.onUnauthorized()
                    return Promise.reject(new TrionesErr(401, '登录已失效，请重新登录'))
                }
                const body = error.response.data
                if (status < 500 && body?.message) {
                    return Promise.reject(body)
                }
                return Promise.reject(new TrionesErr(status, status < 500 ? '请求失败，请检查后重试' : '服务器异常，请稍后再试'))
            },
        )
    }

    abstract baseUrl(): string

    abstract beforeRequest(config: InternalAxiosRequestConfig): void

    abstract onUnauthorized(): void

    // 响应拦截器已解包为响应体，因此断言为 Promise<T>
    get<T = void>(url: string, config?: AxiosRequestConfig): Promise<T> {
        return this.client.get(url, config) as Promise<T>
    }

    delete<T = void>(url: string, config?: AxiosRequestConfig): Promise<T> {
        return this.client.delete(url, config) as Promise<T>
    }

    post<T = void>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
        return this.client.post(url, data, config) as Promise<T>
    }

    put<T = void>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
        return this.client.put(url, data, config) as Promise<T>
    }

    postForm<T = void>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
        return this.client.postForm(url, data, config) as Promise<T>
    }
}
