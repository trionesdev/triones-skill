import type {InternalAxiosRequestConfig} from "axios"
import {BaseTrionesApi} from "@commons/http/base-triones-api.ts"
import {TokenUtils} from "@commons/util/TokenUtils.ts"

export class BaseApi extends BaseTrionesApi {
    baseUrl() {
        return '__API_PREFIX__'
    }

    beforeRequest(config: InternalAxiosRequestConfig) {
        const {accessToken} = TokenUtils.getToken()
        if (accessToken) {
            config.headers.set('Authorization', `Bearer ${accessToken}`)
        }
    }

    onUnauthorized() {
        TokenUtils.removeToken()
        window.location.hash = '#/sign-in'
    }
}
