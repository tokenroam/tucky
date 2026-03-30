import { useAsyncResource } from "@/shared/lib/useAsyncResource";
import { useEngineClient } from "@/lib/engine-client";

/**
 * 首页只需要一份总览数据。
 * 这一层不做聚合规则，只负责向 typed client 请求首页壳层数据。
 */
export function useHomeDashboard(refreshKey = 0) {
  const client = useEngineClient();
  return useAsyncResource(() => client.getHomeDashboard(), [client, refreshKey]);
}
