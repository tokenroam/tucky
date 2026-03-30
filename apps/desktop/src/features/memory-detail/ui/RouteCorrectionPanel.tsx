import { Badge, Button, Surface, TextArea } from "@/shared/ui/primitives";
import { cn } from "@/shared/lib/cn";
import type { MemoryDetail } from "@/shared/model/contracts";
import { formatModeLabel } from "@/shared/lib/format";
import { useMemoryRouteCorrection } from "../model/useMemoryRouteCorrection";

const modeOptions = [
  { key: "task", label: "改成事务型" },
  { key: "interest", label: "改成兴趣型" },
  { key: "hybrid", label: "改成混合型" },
] as const;

/**
 * 详情页里的路由纠正面板。
 * 这里让用户直接改处理模式，并能先填默认原因再提交，尽量少打断阅读节奏。
 */
export function RouteCorrectionPanel({
  detail,
  onApplied,
}: {
  detail: MemoryDetail;
  onApplied?: () => void;
}) {
  const {
    canSubmit,
    chooseMode,
    errorMessage,
    fillDefaultReason,
    reason,
    selectedMode,
    setReason,
    status,
    statusMessage,
    submit,
  } = useMemoryRouteCorrection(detail, onApplied);

  return (
    <Surface className="detail-correction">
      <div className="detail-correction__head">
        <div>
          <p className="section-subtitle">路由纠正</p>
          <h3 className="section-title">如果系统理解偏了，可以直接改</h3>
        </div>
        <Badge tone={status === "error" ? "warning" : status === "success" ? "accent" : "neutral"}>
          {statusMessage}
        </Badge>
      </div>

      <div className="detail-correction__current">
        <span>当前处理模式：{formatModeLabel(detail.processingMode)}</span>
        <span>当前路由原因：{detail.routeReason}</span>
      </div>

      <div className="detail-correction__modes">
        {modeOptions.map((item) => (
          <Button
            key={item.key}
            type="button"
            variant={selectedMode === item.key ? "primary" : "ghost"}
            className={cn(selectedMode === item.key && "is-active")}
            onClick={() => chooseMode(item.key)}
          >
            {item.label}
          </Button>
        ))}
      </div>

      <TextArea
        rows={4}
        value={reason}
        onChange={(event) => setReason(event.currentTarget.value)}
        placeholder="可以直接写纠正原因，也可以先点“填入默认原因”。"
      />

      <div className="detail-correction__footer">
        <p className="detail-correction__hint">提交后会自动刷新详情，并保留纠正历史。</p>
        <div className="detail-correction__actions">
          <Button type="button" variant="soft" onClick={fillDefaultReason}>
            填入默认原因
          </Button>
          <Button type="button" variant="primary" disabled={!canSubmit || status === "submitting"} onClick={submit}>
            {status === "submitting" ? "提交中…" : "确认纠正"}
          </Button>
        </div>
      </div>

      {errorMessage ? <p className="detail-correction__error">{errorMessage}</p> : null}
    </Surface>
  );
}
