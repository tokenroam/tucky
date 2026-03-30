import { Badge, Button, Surface } from "@/shared/ui/primitives";
import { cn } from "@/shared/lib/cn";

/**
 * 投喂完成反馈卡。
 * 首页优先展示这一块，告诉用户“系统理解了什么、为什么这样分流、接下来能做什么”。
 */
export function FeedbackCard({
  title,
  routeLabel,
  summary,
  fields,
  topicName,
  nextAction,
  actionLabel,
  compact = false,
}: {
  title: string;
  routeLabel: string;
  summary: string;
  fields: string[];
  topicName: string;
  nextAction?: string;
  actionLabel?: string;
  compact?: boolean;
}) {
  return (
    <Surface className={cn("feedback-card", compact && "feedback-card--compact")}>
      <div className="feedback-card__head">
        <Badge tone="neutral">投喂反馈</Badge>
        <span className="feedback-card__route">{routeLabel}</span>
      </div>
      <h3 className="feedback-card__title">{title}</h3>
      <p className="feedback-card__summary">{summary}</p>
      <div className="feedback-card__fields">
        {fields.map((field) => (
          <span key={field} className="feedback-card__field">
            {field}
          </span>
        ))}
      </div>
      <div className="feedback-card__footer">
        <div>
          <p className="feedback-card__topic">挂到：{topicName}</p>
          <p className="feedback-card__hint">下一步：{nextAction ?? "继续整理、挂到主题或生成提醒。"}</p>
        </div>
        {actionLabel ? <Button variant="primary">{actionLabel}</Button> : null}
      </div>
    </Surface>
  );
}
