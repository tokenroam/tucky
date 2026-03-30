import { useState } from "react";
import { useEngineClient } from "@/lib/engine-client";
import type { MemoryItemSummary, MemoryProcessingMode, MemorySourceType } from "@/shared/model/contracts";

export type IngestionMode = "text" | "image" | "pdf" | "audio" | "video";

export const quickModes: Array<{
  key: IngestionMode;
  label: string;
  description: string;
  accept?: string;
  submitLabel: string;
  emptyHint: string;
}> = [
  {
    key: "text",
    label: "写点什么",
    description: "直接贴文本，让引擎立刻做首轮理解。",
    submitLabel: "投喂文本",
    emptyHint: "可以先写一句话，或者贴一段以后想找回来的内容。",
  },
  {
    key: "image",
    label: "扔张图",
    description: "上传截图、照片或票据，走真实文件投喂链路。",
    accept: "image/*",
    submitLabel: "上传图片",
    emptyHint: "请选择图片文件后再提交。",
  },
  {
    key: "pdf",
    label: "塞个 PDF",
    description: "上传 PDF 资料，先让引擎接收文件并产出首轮反馈。",
    accept: ".pdf,application/pdf",
    submitLabel: "上传 PDF",
    emptyHint: "请选择 PDF 文件后再提交。",
  },
  {
    key: "audio",
    label: "丢段语音",
    description: "上传音频文件，交给引擎后续处理链路。",
    accept: "audio/*",
    submitLabel: "上传音频",
    emptyHint: "请选择音频文件后再提交。",
  },
  {
    key: "video",
    label: "扔个视频",
    description: "上传视频文件，先把原始材料送进系统。",
    accept: "video/*",
    submitLabel: "上传视频",
    emptyHint: "请选择视频文件后再提交。",
  },
];

export type IngestionStatus = "idle" | "submitting" | "success" | "error";

export interface IngestionFeedbackViewModel {
  title: string;
  routeLabel: string;
  summary: string;
  fields: string[];
  topicName: string;
  nextAction: string;
}

type StatusTone = "neutral" | "accent" | "warning";

/**
 * 投喂 feature 的状态收口点。
 * UI 只关心“当前模式、表单内容、提交状态、最近一次反馈”，不直接拼请求细节。
 */
export function useIngestionComposer({
  onSubmitted,
}: {
  onSubmitted?: () => void;
} = {}) {
  const client = useEngineClient();
  const [mode, setModeState] = useState<IngestionMode>("text");
  const [draft, setDraft] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [status, setStatus] = useState<IngestionStatus>("idle");
  const [statusMessage, setStatusMessage] = useState("还没投喂，先写一句也行。");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<IngestionFeedbackViewModel | null>(null);

  const activeMode = quickModes.find((item) => item.key === mode) ?? quickModes[0];

  function setMode(nextMode: IngestionMode) {
    const nextConfig = quickModes.find((item) => item.key === nextMode) ?? quickModes[0];

    setModeState(nextMode);
    setStatus("idle");
    setErrorMessage(null);

    // 文件模式切换时清空旧选择，避免把图片误传到 PDF/音频等入口。
    if (nextMode !== "text") {
      setSelectedFile(null);
      setStatusMessage(`已切到${nextConfig.label}模式，请先选择文件。`);
      return;
    }

    setStatusMessage("文本模式已就绪，写好内容就能直接投喂。");
  }

  function updateDraft(value: string) {
    setDraft(value);
    setErrorMessage(null);

    if (status === "error") {
      setStatus("idle");
      setStatusMessage("内容已更新，可以重新提交。");
    }
  }

  function selectFile(file: File | null) {
    setSelectedFile(file);
    setErrorMessage(null);
    setStatus("idle");

    if (!file) {
      setStatusMessage(activeMode.emptyHint);
      return;
    }

    setStatusMessage(`已选择 ${file.name}，点击“${activeMode.submitLabel}”即可提交。`);
  }

  async function submit() {
    setErrorMessage(null);

    if (mode === "text") {
      const content = draft.trim();
      if (!content) {
        setStatus("error");
        setStatusMessage("文本内容还是空的，先写一点再投喂。");
        setErrorMessage("请输入要投喂的文本内容。");
        return;
      }

      await runSubmit(async () => {
        const result = await client.ingestText({
          title: buildTextTitle(content),
          content,
        });

        setDraft("");
        setFeedback(buildFeedback(result));
        setStatusMessage("文本已送进引擎，最近一次理解反馈如下。");
        onSubmitted?.();
      });
      return;
    }

    if (!selectedFile) {
      setStatus("error");
      setStatusMessage(activeMode.emptyHint);
      setErrorMessage("请先选择一个文件再上传。");
      return;
    }

    await runSubmit(async () => {
      const uploadedFile = selectedFile;
      const result = await client.ingestFile({ file: uploadedFile });

      setSelectedFile(null);
      setFeedback(buildFeedback(result));
      setStatusMessage(`文件 ${uploadedFile.name} 已提交，最近一次反馈如下。`);
      onSubmitted?.();
    });
  }

  async function runSubmit(task: () => Promise<void>) {
    try {
      setStatus("submitting");
      setStatusMessage("正在把内容交给引擎，请稍等一下。");
      await task();
      setStatus("success");
    } catch (error) {
      const message = error instanceof Error ? error.message : "投喂失败，请稍后再试。";
      setStatus("error");
      setStatusMessage("这次投喂没有成功，请根据错误提示重试。");
      setErrorMessage(message);
    }
  }

  return {
    activeMode,
    draft,
    errorMessage,
    feedback,
    mode,
    selectedFile,
    setDraft: updateDraft,
    setMode,
    selectFile,
    status,
    statusMessage,
    statusTone: toStatusTone(status),
    submit,
    canSubmit: status !== "submitting" && (mode === "text" ? draft.trim().length > 0 : Boolean(selectedFile)),
  };
}

function buildFeedback(item: MemoryItemSummary): IngestionFeedbackViewModel {
  return {
    title: item.title,
    routeLabel: `系统先按“${formatProcessingMode(item.processingMode)}”路线继续处理`,
    summary: item.summary,
    fields: [`处理模式：${formatProcessingMode(item.processingMode)}`, `来源：${formatSourceType(item.sourceType)}`, ...item.keyFields].slice(0, 4),
    topicName: item.topicName || "待进一步归档",
    nextAction: item.nextAction,
  };
}

function buildTextTitle(content: string) {
  const firstLine = content.split("\n")[0]?.trim() ?? "";
  return firstLine.slice(0, 24) || undefined;
}

function formatProcessingMode(mode: MemoryProcessingMode) {
  if (mode === "interest") return "值得跟踪的话题";
  if (mode === "hybrid") return "混合整理";
  return "需要推进的事项";
}

function formatSourceType(sourceType: MemorySourceType) {
  if (sourceType === "image") return "图片";
  if (sourceType === "pdf") return "PDF";
  if (sourceType === "audio") return "音频";
  if (sourceType === "video") return "视频";
  if (sourceType === "web_clip") return "网页摘录";
  return "文本";
}

function toStatusTone(status: IngestionStatus): StatusTone {
  if (status === "success") return "accent";
  if (status === "error") return "warning";
  return "neutral";
}
