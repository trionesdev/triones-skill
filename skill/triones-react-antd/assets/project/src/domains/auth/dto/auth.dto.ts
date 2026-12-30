export interface AccountSignInInput {
    tenantSerial?: string
    account: string
    password: string
}

export interface ActorProfile {
    id?: string
    username?: string
    nickname?: string
    avatar?: string
    role?: string
    userId?: string
    tenantId?: string
}
