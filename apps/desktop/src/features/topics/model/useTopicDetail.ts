import { useAsyncResource } from "@/shared/lib/useAsyncResource";
import { useEngineClient } from "@/lib/engine-client";

/**
 * 主题详情页资源钩子。
 * 当路由带 topicId 时，页面切到详情态。
 */
export function useTopicDetail(topicId: string) {
  const client = useEngineClient();
  return useAsyncResource(
    () => (topicId ? client.getTopicDetail(topicId) : Promise.resolve(null)),
    [client, topicId],
  );
}
