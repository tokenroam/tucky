import { useAsyncResource } from "@/shared/lib/useAsyncResource";
import { useEngineClient } from "@/lib/engine-client";

/**
 * 记忆详情页资源钩子。
 * 这里仅根据 memoryId 拉详情，不在前端自己拼结构化字段。
 */
export function useMemoryDetail(memoryId: string, refreshKey = 0) {
  const client = useEngineClient();
  return useAsyncResource(() => client.getMemoryDetail(memoryId), [client, memoryId, refreshKey]);
}
