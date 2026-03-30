import { useAsyncResource } from "@/shared/lib/useAsyncResource";
import { useEngineClient } from "@/lib/engine-client";
import type { SearchFilters } from "@/shared/model/contracts";

/**
 * 搜索页资源钩子。
 * 搜索输入和筛选条件都会转成 typed client 请求，页面层只消费结果。
 */
export function useSearchResults(query: string, filters: SearchFilters) {
  const client = useEngineClient();
  const normalizedQuery = query.trim();
  return useAsyncResource(
    () =>
      normalizedQuery
        ? client.searchMemories({ query: normalizedQuery, filters })
        : Promise.resolve({
            query: "",
            filters,
            results: [],
            emptyHint: "先输入一句你还记得的话，抽屉儿再帮你往下翻。",
          }),
    [client, normalizedQuery, filters.mode, filters.sourceType],
  );
}
