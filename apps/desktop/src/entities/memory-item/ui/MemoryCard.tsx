import { Link } from "react-router-dom";
import type { MemoryItemSummary } from "../model/types";
import { Badge, LinkButton, Surface } from "@/shared/ui/primitives";
import { cn } from "@/shared/lib/cn";
import { formatDateTime, formatModeLabel, formatSourceLabel } from "@/shared/lib/format";

/**
 * 记忆条目卡片。
 * 统一承接任务型、兴趣型和混合型条目，避免页面层重复拼卡片结构。
 */
export function MemoryCard({
  item,
  to,
  compact = false,
}: {
  item: MemoryItemSummary;
  to?: string;
  compact?: boolean;
}) {
  return (
    <Surface className={cn("memory-card", compact && "memory-card--compact")}>
      <div className="memory-card__head">
        <div className="memory-card__title-block">
          <div className="memory-card__title-row">
            <h3 className="memory-card__title">
              {to ? (
                <Link to={to} className="memory-card__link">
                  {item.title}
                </Link>
              ) : (
                item.title
              )}
            </h3>
          </div>
          <p className="memory-card__summary">{item.summary}</p>
        </div>

        <div className="memory-card__badges">
          <Badge tone={item.processingMode === "task" ? "task" : item.processingMode === "interest" ? "interest" : "hybrid"}>
            {formatModeLabel(item.processingMode)}
          </Badge>
          <Badge tone="neutral">{formatSourceLabel(item.sourceType)}</Badge>
        </div>
      </div>

      <div className="memory-card__fields">
        {item.keyFields.map((field) => (
          <span key={field} className="memory-card__field">
            {field}
          </span>
        ))}
      </div>

        <div className="memory-card__footer">
        <div>
          <p className="memory-card__topic">{item.topicName}</p>
          <p className="memory-card__meta">最近更新于 {formatDateTime(item.updatedAt)}</p>
        </div>
        {to ? (
          <LinkButton to={to} variant="soft">
            查看详情
          </LinkButton>
        ) : (
          <span className="memory-card__action">{item.nextAction}</span>
        )}
      </div>
    </Surface>
  );
}
