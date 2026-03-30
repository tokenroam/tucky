import { createContext, useContext, type ReactNode } from "react";
import type { EngineClient } from "./types";

const EngineClientContext = createContext<EngineClient | null>(null);

/**
 * typed client 的注入点。
 * 现在先接 mock 实现，后面可以无痛替换成真正的 API 客户端。
 */
export function EngineClientProvider({
  value,
  children,
}: {
  value: EngineClient;
  children: ReactNode;
}) {
  return <EngineClientContext.Provider value={value}>{children}</EngineClientContext.Provider>;
}

export function useEngineClient() {
  const client = useContext(EngineClientContext);

  if (!client) {
    throw new Error("EngineClientProvider 未挂载，桌面端无法继续渲染。");
  }

  return client;
}
