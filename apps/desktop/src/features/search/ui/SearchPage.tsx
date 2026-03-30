import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { EmptyState, SectionHeader, Surface, TextInput } from "@/shared/ui/primitives";
import { SearchResultCard } from "./SearchResultCard";
import { useSearchResults } from "../model/useSearchResults";
import type { SearchFilters } from "@/shared/model/contracts";

const sourceOptions: Array<{ label: string; value: SearchFilters["sourceType"] }> = [
  { label: "全部来源", value: "all" },
  { label: "文本", value: "text" },
  { label: "图片", value: "image" },
  { label: "PDF", value: "pdf" },
  { label: "音频", value: "audio" },
  { label: "视频", value: "video" },
  { label: "网页摘录", value: "web_clip" },
];

/**
 * 搜索页。
 * 用 URL 参数承接搜索词，用简单筛选壳层承接处理模式和来源类型。
 */
export function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [queryInput, setQueryInput] = useState(searchParams.get("q") ?? "");
  const [mode, setMode] = useState<SearchFilters["mode"]>((searchParams.get("mode") as SearchFilters["mode"]) ?? "all");
  const [sourceType, setSourceType] = useState<SearchFilters["sourceType"]>(
    (searchParams.get("sourceType") as SearchFilters["sourceType"]) ?? "all",
  );

  useEffect(() => {
    setQueryInput(searchParams.get("q") ?? "");
    setMode((searchParams.get("mode") as SearchFilters["mode"]) ?? "all");
    setSourceType((searchParams.get("sourceType") as SearchFilters["sourceType"]) ?? "all");
  }, [searchParams]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSearchParams((params) => {
      params.set("q", queryInput.trim());
      params.set("mode", mode ?? "all");
      params.set("sourceType", sourceType ?? "all");
      return params;
    });
  }

  const filters = useMemo<SearchFilters>(() => ({ mode, sourceType }), [mode, sourceType]);
  const state = useSearchResults(searchParams.get("q") ?? "", filters);

  return (
    <div className="page page--search">
      <SectionHeader
        eyebrow="搜索"
        title="把记得住的一句扔进来，先让抽屉儿翻一翻"
        description="这个页面先承接事实找回和主题找回两种意图。"
      />

      <Surface className="search-panel">
        <form className="search-panel__form" onSubmit={handleSubmit}>
          <TextInput
            value={queryInput}
            onChange={(event) => setQueryInput(event.currentTarget.value)}
            placeholder="比如：上周例会里谁说周五前发方案"
          />
          <button type="submit" className="button button--primary">
            搜索
          </button>
        </form>

        <div className="search-panel__filters">
          <div className="chip-group">
            {["all", "task", "interest", "hybrid"].map((value) => (
              <button
                key={value}
                type="button"
                className={mode === value ? "button button--primary" : "button button--ghost"}
                onClick={() => setMode(value as SearchFilters["mode"])}
              >
                {value === "all" ? "全部模式" : value}
              </button>
            ))}
          </div>

          <div className="chip-group">
            {sourceOptions.map((option) => (
              <button
                key={option.label}
                type="button"
                className={sourceType === option.value ? "button button--soft" : "button button--ghost"}
                onClick={() => setSourceType(option.value)}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>
      </Surface>

      {state.status === "loading" ? <Surface className="page-state">搜索结果整理中…</Surface> : null}

      {state.status === "error" ? (
        <EmptyState title="搜索暂时不可用" description={state.error ?? "搜索请求失败"} />
      ) : null}

      {state.status === "success" && state.data ? (
        <div className="page-section">
          <p className="page-caption">
            命中 {state.data.results.length} 条，当前查询：{state.data.query || "空"}
          </p>

          {state.data.results.length === 0 ? (
            <EmptyState title="抽屉儿没翻到这个" description={state.data.emptyHint} />
          ) : (
            <div className="stack">
              {state.data.results.map((result) => (
                <SearchResultCard key={result.id} result={result} />
              ))}
            </div>
          )}
        </div>
      ) : null}
    </div>
  );
}
