import { useAsyncResource } from "@/shared/lib/useAsyncResource";
import { useEngineClient } from "@/lib/engine-client";

/**
 * 建议页资源钩子。
 * 这里只拿建议卡片列表，不在前端自己生成建议规则。
 */
export function useInsightBoard() {
  const client = useEngineClient();
  return useAsyncResource(() => client.getInsightBoard(), [client]);
}
