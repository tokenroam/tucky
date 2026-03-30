import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { routePaths } from "@/app/route-paths";
import { Badge, EmptyState, LinkButton, SectionHeader, Surface } from "@/shared/ui/primitives";
import { useMemoryDetail } from "../model/useMemoryDetail";
import { formatDateTime, formatModeLabel, formatSourceLabel } from "@/shared/lib/format";
import { RouteCorrectionPanel } from "./RouteCorrectionPanel";

/**
 * 记忆详情页。
 * 这一页重点展示原始内容、抽取文本、路由原因、证据锚点和可执行动作。
 */
export function MemoryDetailPage() {
  const { memoryId } = useParams<{ memoryId: string }>();
  const [refreshKey, setRefreshKey] = useState(0);
  const state = useMemoryDetail(memoryId ?? "", refreshKey);

  if (!memoryId) {
    return <EmptyState title="没有找到记忆 ID" description="这个页面需要从搜索结果或主题里进入。" />;
  }

  if (state.status === "loading") {
    return <Surface className="page-state">记忆详情正在展开…</Surface>;
  }

  if (state.status === "error") {
    return <EmptyState title="详情页暂时不可用" description={state.error ?? "详情加载失败"} />;
  }

  const detail = state.data;

  if (!detail) {
    return <EmptyState title="这条记忆不存在" description="当前 mock 客户端里没有这条记录。返回搜索再试一次。" />;
  }

  return (
    <div className="page page--detail">
      <SectionHeader
        eyebrow="记忆详情"
        title={detail.title}
        description={`最近更新于 ${formatDateTime(detail.updatedAt)} · ${detail.topicName}`}
        action={
          <LinkButton to={routePaths.search} variant="ghost">
            返回搜索
          </LinkButton>
        }
      />

      <div className="page-section grid grid--2">
        <Surface>
          <p className="section-subtitle">路由与结构化理解</p>
          <div className="detail-tags">
            <Badge tone={detail.processingMode === "task" ? "task" : detail.processingMode === "interest" ? "interest" : "hybrid"}>
              {formatModeLabel(detail.processingMode)}
            </Badge>
            <Badge tone="neutral">{formatSourceLabel(detail.sourceType)}</Badge>
          </div>
          <p className="detail-paragraph">{detail.routeReason}</p>
          <ul className="detail-list">
            {detail.routeSignals.map((signal) => (
              <li key={signal}>{signal}</li>
            ))}
          </ul>
        </Surface>

        <Surface>
          <p className="section-subtitle">可执行动作</p>
          <div className="stack">
            {detail.actions.map((action) => (
              <button key={action.label} type="button" className={`button button--${action.tone === "primary" ? "primary" : "soft"}`}>
                {action.label}
              </button>
            ))}
          </div>
        </Surface>
      </div>

      <div className="page-section">
        <RouteCorrectionPanel
          detail={detail}
          onApplied={() => {
            window.setTimeout(() => {
              setRefreshKey((current) => current + 1);
            }, 180);
          }}
        />
      </div>

      <div className="page-section grid grid--2">
        <Surface>
          <p className="section-subtitle">原始内容</p>
          <p className="detail-paragraph">{detail.rawPreview}</p>
          <p className="section-subtitle">抽取结果</p>
          <p className="detail-paragraph">{detail.extractedText}</p>
        </Surface>

        <Surface>
          <p className="section-subtitle">证据锚点</p>
          <div className="stack">
            {detail.evidence.map((item) => (
              <div key={item.label} className="detail-pair">
                <strong>{item.label}</strong>
                <span>{item.detail}</span>
              </div>
            ))}
          </div>
        </Surface>
      </div>

      <div className="page-section grid grid--2">
        <Surface>
          <p className="section-subtitle">时间线</p>
          <div className="timeline">
            {detail.timeline.map((item) => (
              <div key={item.label + item.time} className="timeline-item">
                <strong>{item.label}</strong>
                <span>{item.time}</span>
                <p>{item.description}</p>
              </div>
            ))}
          </div>
        </Surface>

        <Surface>
          <p className="section-subtitle">关联信息</p>
          <div className="stack">
            {detail.relatedItems.map((item) => (
              <Link key={item.id} to={routePaths.memoryDetail(item.id)} className="related-link">
                <strong>{item.title}</strong>
                <span>{item.summary}</span>
              </Link>
            ))}
          </div>
        </Surface>
      </div>
    </div>
  );
}
