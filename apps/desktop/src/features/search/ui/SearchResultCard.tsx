import { Link } from "react-router-dom";
import type { MemorySearchResult } from "@/shared/model/contracts";
import { Badge, Surface } from "@/shared/ui/primitives";
import { formatDateTime, formatModeLabel, formatSourceLabel } from "@/shared/lib/format";
import { routePaths } from "@/app/route-paths";

/**
 * 搜索结果卡片。
 * 这里强调命中原因、命中信号和可回到详情页的跳转。
 */
export function SearchResultCard({ result }: { result: MemorySearchResult }) {
  return (
    <Surface className="search-result-card">
      <div className="search-result-card__head">
        <div>
          <h3 className="search-result-card__title">
            <Link className="search-result-card__link" to={routePaths.memoryDetail(result.id)}>
              {result.title}
            </Link>
          </h3>
          <p className="search-result-card__snippet">{result.snippet}</p>
        </div>
        <div className="search-result-card__badges">
          <Badge tone={result.processingMode === "task" ? "task" : result.processingMode === "interest" ? "interest" : "hybrid"}>
            {formatModeLabel(result.processingMode)}
          </Badge>
          <Badge tone="neutral">{formatSourceLabel(result.sourceType)}</Badge>
        </div>
      </div>

      <p className="search-result-card__reason">{result.matchReason}</p>

      <div className="search-result-card__signals">
        {result.matchedSignals.map((signal) => (
          <span key={signal} className="search-result-card__signal">
            {signal}
          </span>
        ))}
      </div>

      <div className="search-result-card__footer">
        <span>最近更新于 {formatDateTime(result.updatedAt)}</span>
        <span>
          {result.hasDate ? "含日期" : "无日期"} · {result.hasMoney ? "含金额" : "无金额"} ·{" "}
          {result.hasContact ? "含联系人" : "无联系人"}
        </span>
      </div>
    </Surface>
  );
}
