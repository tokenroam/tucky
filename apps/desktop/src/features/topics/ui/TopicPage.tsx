import { useParams } from "react-router-dom";
import { routePaths } from "@/app/route-paths";
import { EmptyState, LinkButton, SectionHeader, Surface } from "@/shared/ui/primitives";
import type { TopicCardModel } from "@/shared/model/contracts";
import { TopicCard } from "@/entities/topic/ui/TopicCard";
import { MemoryCard } from "@/entities/memory-item/ui/MemoryCard";
import { useTopicsCatalog } from "../model/useTopicsCatalog";
import { useTopicDetail } from "../model/useTopicDetail";
import { formatCount, formatDateTime, formatModeLabel, formatTopicTypeLabel } from "@/shared/lib/format";

/**
 * 主题页。
 * 总览态负责让用户看见哪些上下文正在推进，详情态负责把一个主题的摘要、关键事实和来源组织清楚。
 */
export function TopicPage() {
  const { topicId } = useParams<{ topicId?: string }>();
  const catalogState = useTopicsCatalog();
  const detailState = useTopicDetail(topicId ?? "");

  if (topicId) {
    return renderTopicDetail(detailState);
  }

  return renderTopicCatalog(catalogState.data ?? [], catalogState.status, catalogState.error ?? undefined);
}

function renderTopicCatalog(
  topics: NonNullable<ReturnType<typeof useTopicsCatalog>["data"]>,
  status: ReturnType<typeof useTopicsCatalog>["status"],
  error?: string,
) {
  if (status === "loading") {
    return <Surface className="page-state">主题列表正在整理…</Surface>;
  }

  if (status === "error") {
    return <EmptyState title="主题列表不可用" description={error ?? "主题列表加载失败"} />;
  }

  const taskTopics = topics.filter((topic) => topic.topicMode === "task");
  const trackTopics = topics.filter((topic) => topic.topicMode !== "task");
  const totalItems = topics.reduce((sum, topic) => sum + topic.itemCount, 0);
  const totalUpdates = topics.reduce((sum, topic) => sum + topic.updateCount, 0);
  const latestUpdatedAt = topics[0]?.updatedAt;

  return (
    <div className="page page--topics">
      <SectionHeader
        eyebrow="主题页"
        title="让碎片围绕一个真实目标被组织起来"
        description="主题不是静态分类，而是持续被记忆、待办和建议共同推着往前走的上下文容器。"
        action={
          <LinkButton to={routePaths.insights} variant="ghost">
            去看建议
          </LinkButton>
        }
      />

      <Surface>
        <p className="section-subtitle">主题脉络</p>
          <div className="detail-list">
            <p>当前共有 {formatCount(topics.length, "个主题")}，累计承载 {formatCount(totalItems)}。</p>
            <p>需要推进的主题 {formatCount(taskTopics.length, "个")}，值得持续跟踪的主题 {formatCount(trackTopics.length, "个")}。</p>
            <p>累计更新 {formatCount(totalUpdates, "次")}，最近更新于 {latestUpdatedAt ? formatDateTime(latestUpdatedAt) : "暂无"}。</p>
          </div>
        </Surface>

      <div className="page-section grid grid--2">
        <TopicGroup
          title="优先推进"
          description="更接近任务、项目和截止节点的主题先放在前面。"
          topics={taskTopics}
          emptyText="还没有明显的推进型主题。后续有待办、承诺或截止时间时，这一栏会先长出来。"
        />

        <TopicGroup
          title="持续跟踪"
          description="偏知识积累、兴趣延展和观察记录的主题放在这里。"
          topics={trackTopics}
          emptyText="还没有明显的跟踪型主题。继续投喂内容后，这一栏会慢慢丰富起来。"
        />
      </div>

      <div className="page-section">
        <Surface>
          <p className="section-subtitle">下一步</p>
          <p className="detail-paragraph">
            点开任意主题，可以看到摘要、关键事实、最近变化、待处理事项和来源条目。我们优先让内容可解释，再让内容可行动。
          </p>
          <LinkButton
            to={topics[0] ? routePaths.topicDetail(topics[0].id) : routePaths.insights}
            variant="primary"
          >
            {topics[0] ? "打开第一个主题" : "先去看建议"}
          </LinkButton>
        </Surface>
      </div>
    </div>
  );
}

function renderTopicDetail(
  state: ReturnType<typeof useTopicDetail>,
) {
  if (state.status === "loading") {
    return <Surface className="page-state">主题详情正在展开…</Surface>;
  }

  if (state.status === "error") {
    return <EmptyState title="主题详情不可用" description={state.error ?? "主题加载失败"} />;
  }

  const detail = state.data;

  if (!detail) {
    return <EmptyState title="主题不存在" description="当前数据源里没有这条主题。" />;
  }

  return (
    <div className="page page--topic">
      <SectionHeader
        eyebrow="主题详情"
        title={detail.title}
        description={`${formatModeLabel(detail.topicMode)} · ${formatTopicTypeLabel(detail.topicType)} · ${formatCount(detail.itemCount)} · ${formatCount(detail.updateCount, "次更新")}`}
        action={
          <LinkButton to={routePaths.topics} variant="ghost">
            返回主题总览
          </LinkButton>
        }
      />

      <div className="page-section grid grid--2">
        <Surface>
          <p className="section-subtitle">主题摘要</p>
          <p className="detail-paragraph">{detail.summary}</p>
          <div className="detail-list">
            {detail.keyFacts.map((fact) => (
              <p key={fact}>{fact}</p>
            ))}
          </div>
        </Surface>

        <Surface>
          <p className="section-subtitle">主题状态</p>
          <div className="detail-list">
            <p>主题模式：{formatModeLabel(detail.topicMode)}</p>
            <p>主题类型：{formatTopicTypeLabel(detail.topicType)}</p>
            <p>来源记忆：{formatCount(detail.sourceItems.length)}</p>
            <p>推荐动作：{detail.nextAction}</p>
          </div>
        </Surface>
      </div>

      <div className="page-section grid grid--2">
        <Surface>
          <p className="section-subtitle">建议动作</p>
          <div className="stack">
            {detail.suggestions.map((suggestion) => (
              <button key={suggestion} type="button" className="button button--soft">
                {suggestion}
              </button>
            ))}
          </div>
        </Surface>

        <Surface>
          <p className="section-subtitle">待处理事项</p>
          <div className="stack">
            {detail.pendingItems.length > 0 ? (
              detail.pendingItems.map((item) => (
                <div key={item} className="detail-pair">
                  <span>{item}</span>
                </div>
              ))
            ) : (
              <p className="detail-paragraph">这个主题暂时还没有待处理事项，说明它更像是积累中的上下文。</p>
            )}
          </div>
        </Surface>
      </div>

      <div className="page-section grid grid--2">
        <Surface>
          <p className="section-subtitle">最近变化</p>
          <div className="timeline">
            {detail.timeline.map((item) => (
              <div key={item.label + item.detail} className="timeline-item">
                <strong>{item.label}</strong>
                <p>{item.detail}</p>
              </div>
            ))}
          </div>
        </Surface>

        <Surface>
          <p className="section-subtitle">上下文提示</p>
          <div className="detail-list">
            <p>推荐动作：{detail.nextAction}</p>
            <p>来源记忆：{formatCount(detail.sourceItems.length)}</p>
            <p>关键事实：{formatCount(detail.keyFacts.length, "条")}</p>
          </div>
        </Surface>
      </div>

      <div className="page-section">
        <SectionHeader eyebrow="来源条目" title="这个主题挂了哪些记忆" />
        <div className="stack">
          {detail.sourceItems.map((item) => (
            <MemoryCard key={item.id} item={item} to={routePaths.memoryDetail(item.id)} compact />
          ))}
        </div>
      </div>
    </div>
  );
}

function TopicGroup({
  title,
  description,
  topics,
  emptyText,
}: {
  title: string;
  description: string;
  topics: TopicCardModel[];
  emptyText: string;
}) {
  return (
    <Surface>
      <p className="section-subtitle">{title}</p>
      <p className="detail-paragraph">{description}</p>
      {topics.length > 0 ? (
        <div className="stack">
          {topics.map((topic) => (
            <TopicCard key={topic.id} topic={topic} to={routePaths.topicDetail(topic.id)} compact />
          ))}
        </div>
      ) : (
        <p className="detail-paragraph">{emptyText}</p>
      )}
    </Surface>
  );
}
