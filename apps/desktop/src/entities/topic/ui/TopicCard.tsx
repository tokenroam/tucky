import { Link } from "react-router-dom";
import type { TopicCardModel } from "../model/types";
import { Badge, LinkButton, Surface } from "@/shared/ui/primitives";
import { cn } from "@/shared/lib/cn";
import { formatCount, formatDateTime, formatModeLabel, formatTopicTypeLabel } from "@/shared/lib/format";

/**
 * 主题卡片。
 * 主题在这里不是分类，而是可以持续演化的上下文容器。
 */
export function TopicCard({
  topic,
  to,
  compact = false,
}: {
  topic: TopicCardModel;
  to?: string;
  compact?: boolean;
}) {
  return (
    <Surface className={cn("topic-card", compact && "topic-card--compact")}>
      <div className="topic-card__head">
        <div>
          <h3 className="topic-card__title">
            {to ? (
              <Link to={to} className="topic-card__link">
                {topic.title}
              </Link>
            ) : (
              topic.title
            )}
          </h3>
          <p className="topic-card__summary">{topic.summary}</p>
        </div>

        <Badge tone={topic.topicMode === "task" ? "task" : topic.topicMode === "interest" ? "interest" : "hybrid"}>
          {formatModeLabel(topic.topicMode)}
        </Badge>
      </div>

      <div className="topic-card__stats">
        <span>{formatCount(topic.itemCount)}</span>
        <span>{formatCount(topic.updateCount, "次更新")}</span>
        <span>{formatTopicTypeLabel(topic.topicType)}</span>
        <span>{formatDateTime(topic.updatedAt)}</span>
      </div>

      <div className="topic-card__footer">
        <p className="topic-card__action">{topic.nextAction}</p>
        {to ? (
          <LinkButton to={to} variant="ghost">
            打开主题
          </LinkButton>
        ) : null}
      </div>
    </Surface>
  );
}
