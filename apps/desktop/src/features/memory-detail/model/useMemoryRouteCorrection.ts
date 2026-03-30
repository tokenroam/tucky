import { useEffect, useState } from "react";
import { useEngineClient } from "@/lib/engine-client";
import type { MemoryDetail, MemoryProcessingMode } from "@/shared/model/contracts";

export type RouteCorrectionStatus = "idle" | "submitting" | "success" | "error";

/**
 * 详情页路由纠正状态机。
 * 这里负责表单字段、默认原因、提交状态和成功/失败反馈，不直接管页面布局。
 */
export function useMemoryRouteCorrection(
  memory: MemoryDetail,
  onApplied?: () => void,
) {
  const client = useEngineClient();
  const [selectedMode, setSelectedMode] = useState<MemoryProcessingMode>(memory.processingMode);
  const [reason, setReason] = useState(buildDefaultReason(memory, memory.processingMode));
  const [status, setStatus] = useState<RouteCorrectionStatus>("idle");
  const [statusMessage, setStatusMessage] = useState("如果你觉得系统分错了，可以直接改。");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    setSelectedMode(memory.processingMode);
    setReason(buildDefaultReason(memory, memory.processingMode));
    setStatus("idle");
    setStatusMessage("如果你觉得系统分错了，可以直接改。");
    setErrorMessage(null);
  }, [memory.id, memory.processingMode, memory.routeReason]);

  function chooseMode(nextMode: MemoryProcessingMode) {
    setSelectedMode(nextMode);
    setErrorMessage(null);
    if (!reason.trim()) {
      setReason(buildDefaultReason(memory, nextMode));
    }
    setStatusMessage(`已切到 ${formatMode(nextMode)}，可以补一句纠正原因。`);
  }

  function fillDefaultReason() {
    setReason(buildDefaultReason(memory, selectedMode));
    setErrorMessage(null);
    setStatusMessage(`已填入 ${formatMode(selectedMode)} 的默认原因。`);
  }

  async function submit() {
    const trimmedReason = reason.trim() || buildDefaultReason(memory, selectedMode);

    try {
      setStatus("submitting");
      setErrorMessage(null);
      setStatusMessage("正在提交路由纠正并等待刷新。");
      const response = await client.correctMemoryRoute({
        memoryId: memory.id,
        processingMode: selectedMode,
        correctionReason: trimmedReason,
      });
      setSelectedMode(response.correctedProcessingMode);
      setReason(buildDefaultReason(memory, response.correctedProcessingMode));
      setStatus("success");
      setStatusMessage(`已改成 ${formatMode(response.correctedProcessingMode)}，详情会自动刷新。`);
      onApplied?.();
    } catch (error) {
      const message = error instanceof Error ? error.message : "路由纠正提交失败";
      setStatus("error");
      setStatusMessage("这次没有改成功，请根据错误提示重试。");
      setErrorMessage(message);
    }
  }

  return {
    canSubmit:
      status !== "submitting" &&
      reason.trim().length > 0 &&
      selectedMode !== memory.processingMode,
    chooseMode,
    fillDefaultReason,
    reason,
    selectedMode,
    setReason,
    status,
    statusMessage,
    errorMessage,
    submit,
  };
}

function buildDefaultReason(memory: MemoryDetail, processingMode: MemoryProcessingMode) {
  const topic = memory.topicName ? `围绕 ${memory.topicName}` : "围绕当前内容";
  if (processingMode === "interest") {
    return `${topic} 更像长期跟踪的主题材料，先按兴趣型处理。`;
  }
  if (processingMode === "hybrid") {
    return `${topic} 同时包含事务和主题线索，先按混合型处理。`;
  }
  return `${topic} 更像需要继续推进的事项，先按事务型处理。`;
}

function formatMode(mode: MemoryProcessingMode) {
  return mode === "interest" ? "兴趣型" : mode === "hybrid" ? "混合型" : "事务型";
}
