import { routePaths } from "./route-paths";

/**
 * 桌面端侧边栏导航项。
 * 这里只列出一级入口，详情页保留给内容跳转，不放在主导航里。
 */
export const navigationItems = [
  { label: "首页", href: routePaths.home, hint: "今天投喂与理解回报" },
  { label: "搜索", href: routePaths.search, hint: "找回记忆和主题" },
  { label: "主题", href: routePaths.topics, hint: "持续跟踪的上下文" },
  { label: "建议", href: routePaths.insights, hint: "主动帮助和 wow 时刻" },
  { label: "设置", href: routePaths.settings, hint: "本地优先与占位配置" },
] as const;
