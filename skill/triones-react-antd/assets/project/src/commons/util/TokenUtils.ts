import {StorageUtils} from "@trionesdev/browser-commons"
import {ACCESS_TOKEN} from "@commons/commons.constants.ts"

export class TokenUtils {
    static setToken(token: { accessToken: string }) {
        StorageUtils.setItem(ACCESS_TOKEN, token.accessToken)
    }

    static getToken() {
        return {accessToken: StorageUtils.getItem(ACCESS_TOKEN)}
    }

    static removeToken() {
        StorageUtils.removeItem(ACCESS_TOKEN)
    }
}
