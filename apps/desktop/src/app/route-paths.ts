/**
 * 路由路径统一定义。
 * 这个文件只负责路径字符串，不放页面逻辑，避免各个 feature 自己拼路径。
 */
export const routePaths = {
  home: "/",
  search: "/search",
  memoryDetail: (memoryId: string) => `/memory/${memoryId}`,
  topics: "/topics",
  topicDetail: (topicId: string) => `/topics/${topicId}`,
  insights: "/insights",
  settings: "/settings",
} as const;
