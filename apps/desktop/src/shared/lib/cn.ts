/**
 * 轻量 className 合并器。
 * 这里不引入额外依赖，避免骨架阶段把基础设施做重。
 */
export function cn(...parts: Array<string | undefined | null | false>) {
  return parts.filter(Boolean).join(" ");
}
