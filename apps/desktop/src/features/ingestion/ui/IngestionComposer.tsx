import type { FormEvent } from "react";
import { Badge, Button, Surface, TextArea, TextInput } from "@/shared/ui/primitives";
import { cn } from "@/shared/lib/cn";
import { quickModes, useIngestionComposer } from "../model/useIngestionComposer";
import { FeedbackCard } from "./FeedbackCard";

/**
 * 首页投喂组件。
 * 这里负责表单交互与最近一次反馈展示，真实调用和状态编排交给 model 层。
 */
export function IngestionComposer({
  onSubmitted,
}: {
  onSubmitted?: () => void;
}) {
  const {
    activeMode,
    canSubmit,
    draft,
    errorMessage,
    feedback,
    mode,
    selectedFile,
    setDraft,
    setMode,
    selectFile,
    status,
    statusMessage,
    statusTone,
    submit,
  } = useIngestionComposer({ onSubmitted });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submit();
  }

  return (
    <Surface className="composer">
      <div className="composer__head">
        <div>
          <p className="eyebrow">快速投喂</p>
          <h2 className="section-title">先把碎片放进来，后面的结构化先交给系统</h2>
        </div>
        <Badge tone={statusTone}>{statusMessage}</Badge>
      </div>

      <form className="composer__body" onSubmit={handleSubmit}>
        <div className="composer__quick-modes">
          {quickModes.map((item) => (
            <Button
              key={item.key}
              type="button"
              variant={mode === item.key ? "primary" : "ghost"}
              className={cn(mode === item.key && "is-active")}
              onClick={() => setMode(item.key)}
            >
              {item.label}
            </Button>
          ))}
        </div>

        <p className="composer__hint">{activeMode.description}</p>

        {mode === "text" ? (
          <TextArea
            rows={4}
            value={draft}
            onChange={(event) => setDraft(event.currentTarget.value)}
            placeholder={activeMode.emptyHint}
          />
        ) : (
          <div className="composer__file-picker">
            <TextInput
              key={`${mode}-${selectedFile?.name ?? "empty"}`}
              type="file"
              accept={activeMode.accept}
              onChange={(event) => selectFile(event.currentTarget.files?.[0] ?? null)}
            />
            <p className="composer__hint">
              {selectedFile
                ? `已选文件：${selectedFile.name}${selectedFile.type ? ` · ${selectedFile.type}` : ""}`
                : activeMode.emptyHint}
            </p>
          </div>
        )}

        {errorMessage ? (
          <div aria-live="polite" role="alert" className="composer__error">
            <Badge tone="warning">投喂失败</Badge>
            <p className="composer__hint">{errorMessage}</p>
          </div>
        ) : null}

        <div className="composer__footer">
          <p className="composer__hint">
            当前投喂类型：{activeMode.label}
            {status === "submitting" ? " · 正在提交…" : ""}
          </p>
          <Button type="submit" variant="primary" disabled={!canSubmit}>
            {status === "submitting" ? "提交中…" : activeMode.submitLabel}
          </Button>
        </div>
      </form>

      {feedback ? (
        <div className="composer__feedback">
          <p className="eyebrow">最近一次反馈</p>
          <FeedbackCard
            title={feedback.title}
            routeLabel={feedback.routeLabel}
            summary={feedback.summary}
            fields={feedback.fields}
            topicName={feedback.topicName}
            nextAction={feedback.nextAction}
          />
        </div>
      ) : null}
    </Surface>
  );
}
