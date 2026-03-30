import type { InsightCardModel } from "../model/types";
import { Badge, Button, Surface } from "@/shared/ui/primitives";
import { cn } from "@/shared/lib/cn";
import { formatInsightTypeLabel } from "@/shared/lib/format";

/**
 * 建议卡片。
 * 这里承接项目发现、截止提醒、一键整理和主题简报等主动帮助结果。
 */
export function InsightCard({
  insight,
  compact = false,
}: {
  insight: InsightCardModel;
  compact?: boolean;
}) {
  const sourceHint = insight.sourceTitles.length > 1
    ? `覆盖 ${insight.sourceTitles.length} 个来源`
    : insight.sourceTitles[0] ?? "暂无来源";

  return (
    <Surface className={cn("insight-card", compact && "insight-card--compact")}>
      <div className="insight-card__head">
        <Badge tone={insight.tone === "high" ? "accent" : insight.tone === "medium" ? "warning" : "neutral"}>
          {formatInsightTypeLabel(insight.type)}
        </Badge>
        <h3 className="insight-card__title">{insight.title}</h3>
      </div>

      <p className="insight-card__reason">{insight.reason}</p>
      <p className="insight-card__reason">{sourceHint}</p>

      <div className="insight-card__sources">
        {insight.sourceTitles.map((sourceTitle) => (
          <span key={sourceTitle} className="insight-card__source">
            {sourceTitle}
          </span>
        ))}
      </div>

      <div className="insight-card__footer">
        <Button variant={insight.tone === "high" ? "primary" : "soft"}>{insight.actionLabel}</Button>
      </div>
    </Surface>
  );
}
