import {BaseApi} from "@commons/http/base.api.ts"
import {TokenUtils} from "@commons/util/TokenUtils.ts"
import type {AccountSignInInput, ActorProfile} from "../dto"

export class AuthApi extends BaseApi {
    async accountSignIn(data: AccountSignInInput) {
        TokenUtils.setToken(await this.post<{ accessToken: string }>('__SIGN_IN_PATH__', data))
    }

    getActorProfile() {
        return this.get<ActorProfile>('__PROFILE_PATH__')
    }
}
