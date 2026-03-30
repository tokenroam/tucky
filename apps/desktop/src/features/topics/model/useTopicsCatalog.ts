import { useAsyncResource } from "@/shared/lib/useAsyncResource";
import { useEngineClient } from "@/lib/engine-client";

/**
 * 主题页列表态资源。
 * 目前 typed client 还没有单独的主题列表接口，所以先复用首页总览里的主题集合。
 */
export function useTopicsCatalog() {
  const client = useEngineClient();
  return useAsyncResource(
    () =>
      client.getHomeDashboard().then((dashboard) =>
        dashboard.topics
          .slice()
          .sort((left, right) => {
            if (left.topicMode !== right.topicMode) {
              return left.topicMode === "task" ? -1 : 1;
            }

            if (right.itemCount !== left.itemCount) {
              return right.itemCount - left.itemCount;
            }

            return right.updatedAt.localeCompare(left.updatedAt);
          }),
      ),
    [client],
  );
}
