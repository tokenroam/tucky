import { useState } from "react";
import { Link } from "react-router-dom";
import { routePaths } from "@/app/route-paths";
import { EmptyState, LinkButton, SectionHeader, Surface } from "@/shared/ui/primitives";
import { MemoryCard } from "@/entities/memory-item/ui/MemoryCard";
import { TopicCard } from "@/entities/topic/ui/TopicCard";
import { InsightCard } from "@/entities/insight/ui/InsightCard";
import { FeedbackCard } from "@/features/ingestion/ui/FeedbackCard";
import { IngestionComposer } from "@/features/ingestion/ui/IngestionComposer";
import { useHomeDashboard } from "../model/useHomeDashboard";

/**
 * 首页。
 * 这是 MVP 的主舞台，优先展示投喂、理解反馈、主题和建议。
 */
export function HomePage() {
  const [refreshKey, setRefreshKey] = useState(0);
  const state = useHomeDashboard(refreshKey);

  function handleIngestionSubmitted() {
    // 投喂成功后主动拉一次首页总览，让主题、建议和最近理解同步更新。
    setRefreshKey((current) => current + 1);
  }

  if (state.status === "loading") {
    return <Surface className="page-state">首页正在装入壳层…</Surface>;
  }

  if (state.status === "error") {
    return (
      <EmptyState
        title="首页暂时无法打开"
        description={state.error ?? "首页数据加载失败"}
        actions={
          <LinkButton to={routePaths.home} variant="primary">
            重新进入首页
          </LinkButton>
        }
      />
    );
  }

  const dashboard = state.data;

  if (!dashboard) {
    return null;
  }

  return (
    <div className="page page--home">
      <Surface className="hero-card">
        <div className="hero-card__content">
          <p className="eyebrow">首页 / Home</p>
          <h1 className="hero-title">{dashboard.hero.title}</h1>
          <p className="hero-subtitle">{dashboard.hero.subtitle}</p>

          <div className="hero-card__actions">
            {dashboard.quickActions.map((action) => (
              <button key={action} type="button" className="button button--ghost">
                {action}
              </button>
            ))}
          </div>
        </div>

        <div className="hero-card__rail">
          <div className="hero-card__rail-panel">
            <p className="eyebrow">默认示例</p>
            <strong>项目推进助手</strong>
            <span>事务型场景优先</span>
          </div>
          <div className="hero-card__rail-panel">
            <p className="eyebrow">默认示例</p>
            <strong>技术主题雷达</strong>
            <span>兴趣型场景优先</span>
          </div>
          <LinkButton to={routePaths.search} variant="primary">
            去搜索
          </LinkButton>
        </div>
      </Surface>

      <IngestionComposer onSubmitted={handleIngestionSubmitted} />

      <section className="page-section">
        <SectionHeader
          eyebrow="今日理解"
          title="系统刚刚理解了这些"
          description="先看理解回报，再决定要不要继续推进、纠正路由或挂到主题。"
        />

        <div className="grid grid--2">
          <div className="stack">
            <p className="column-label">需要推进</p>
            {dashboard.taskFeed.map((item) => (
              <FeedbackCard
                key={item.id}
                title={`抽屉儿看到了：${item.title}`}
                routeLabel="我先按“要推进的事”处理了它"
                summary={item.summary}
                fields={item.keyFields}
                topicName={item.topicName}
                actionLabel="看看细节"
              />
            ))}
          </div>

          <div className="stack">
            <p className="column-label">值得跟踪</p>
            {dashboard.interestFeed.map((item) => (
              <FeedbackCard
                key={item.id}
                title={`抽屉儿看到了：${item.title}`}
                routeLabel="我先按“值得跟踪的话题”处理了它"
                summary={item.summary}
                fields={item.keyFields}
                topicName={item.topicName}
                actionLabel="生成简报"
              />
            ))}
          </div>
        </div>
      </section>

      <section className="page-section">
        <SectionHeader
          eyebrow="待处理建议"
          title="这些建议值得你顺手看一眼"
          description="建议先按项目、截止时间和主题简报三类能力来承接。"
          action={
            <LinkButton to={routePaths.insights} variant="ghost">
              打开建议页
            </LinkButton>
          }
        />

        <div className="grid grid--3">
          {dashboard.suggestions.map((insight) => (
            <InsightCard key={insight.id} insight={insight} />
          ))}
        </div>
      </section>

      <section className="page-section">
        <SectionHeader
          eyebrow="最近主题"
          title="最近活跃的上下文"
          description="主题页承接的是持续演化的上下文，而不是静态标签。"
          action={
            <LinkButton to={routePaths.topics} variant="ghost">
              查看全部主题
            </LinkButton>
          }
        />

        <div className="grid grid--3">
          {dashboard.topics.map((topic) => (
            <TopicCard key={topic.id} topic={topic} to={routePaths.topicDetail(topic.id)} compact />
          ))}
        </div>
      </section>

      <section className="page-section">
        <SectionHeader eyebrow="搜索入口" title="一句话也能先找回来" />
        <Surface className="home-search-card">
          <p>{dashboard.searchHint}</p>
          <div className="home-search-card__actions">
            <LinkButton to={routePaths.search} variant="primary">
              去搜索
            </LinkButton>
            <Link className="button button--soft" to={routePaths.settings}>
              看设置
            </Link>
          </div>
        </Surface>
      </section>
    </div>
  );
}
