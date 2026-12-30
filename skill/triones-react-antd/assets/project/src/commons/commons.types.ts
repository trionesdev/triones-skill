export type PageParams = {
    pageNum: number
    pageSize: number
}

export interface PageInfo<T> {
    pageNum?: number
    pageSize?: number
    total?: number
    pages?: number
    rows?: T[]
}
