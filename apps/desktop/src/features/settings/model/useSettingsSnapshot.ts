import { useAsyncResource } from "@/shared/lib/useAsyncResource";
import { useEngineClient } from "@/lib/engine-client";

/**
 * 设置页资源钩子。
 * 先展示当前壳层和本地优先状态，后续再挂真实配置面板。
 */
export function useSettingsSnapshot() {
  const client = useEngineClient();
  return useAsyncResource(() => client.getSettingsSnapshot(), [client]);
}
