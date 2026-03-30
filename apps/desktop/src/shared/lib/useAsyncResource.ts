import { useEffect, useState } from "react";

export type AsyncStatus = "idle" | "loading" | "success" | "error";

export interface AsyncResourceState<T> {
  status: AsyncStatus;
  data: T | null;
  error: string | null;
}

/**
 * 统一异步资源壳层。
 * 这里只做加载态、错误态和成功态管理，不掺入任何领域规则。
 */
export function useAsyncResource<T>(loader: () => Promise<T>, deps: readonly unknown[] = []) {
  const [state, setState] = useState<AsyncResourceState<T>>({
    status: "idle",
    data: null,
    error: null,
  });

  useEffect(() => {
    let active = true;
    setState({ status: "loading", data: null, error: null });

    loader()
      .then((data) => {
        if (active) {
          setState({ status: "success", data, error: null });
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setState({
            status: "error",
            data: null,
            error: error instanceof Error ? error.message : "加载失败",
          });
        }
      });

    return () => {
      active = false;
    };
  }, deps);

  return state;
}
