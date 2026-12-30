import type {FC} from "react"
import {Tag} from "antd"

type OptionTagProps = {
    option?: { label?: string, color?: string }
    defaultLabel?: string
}

/** 把枚举选项渲染为标签；没有匹配项时显示 defaultLabel 或 -- */
export const OptionTag: FC<OptionTagProps> = ({option, defaultLabel}) => {
    const label = option?.label || defaultLabel
    return label ? <Tag color={option?.color}>{label}</Tag> : '--'
}
