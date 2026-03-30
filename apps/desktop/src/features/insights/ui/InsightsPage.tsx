import { EmptyState, Badge, SectionHeader, StatChip, Surface } from "@/shared/ui/primitives";
import { InsightCard } from "@/entities/insight/ui/InsightCard";
import type { InsightCardModel, InsightTone, InsightType } from "@/entities/insight/model/types";
import { useInsightBoard } from "../model/useInsightBoard";

/**
 * 建议页。
 * 这里承接主动帮助能力，页面先把建议按“优先级 + 类型”整理好，再交给卡片展示理由和来源。
 */
export function InsightsPage() {
  const state = useInsightBoard();

  if (state.status === "loading") {
    return <Surface className="page-state">建议页正在整理…</Surface>;
  }

  if (state.status === "error") {
    return <EmptyState title="建议页不可用" description={state.error ?? "建议加载失败"} />;
  }

  const board = state.data;

  if (!board) {
    return null;
  }

  const overview = buildOverview(board.items);
  const sections = buildInsightSections(board.items);

  if (sections.length === 0) {
    return (
      <div className="page page--insights">
        <SectionHeader eyebrow="提醒与建议" title={board.title} description={board.description} />
        <EmptyState
          title="还没有建议"
          description="等系统积累出更多理解结果后，这里会自动长出提醒、简报和方向判断。"
        />
      </div>
    );
  }

  return (
    <div className="page page--insights">
      <SectionHeader eyebrow="提醒与建议" title={board.title} description={board.description} />

      <section className="page-section">
        <Surface>
          <p className="section-subtitle">阅读顺序</p>
          <p className="detail-paragraph">
            先看高优先级和多来源的提醒，再看整理和方向类建议。每个分组都先放最值得处理的卡片。
          </p>

          <div className="grid grid--2">
            <StatChip label="总建议" value={`${overview.total} 条`} />
            <StatChip label="高优先级" value={`${overview.highPriority} 条`} />
            <StatChip label="马上处理" value={`${overview.actionNow} 条`} />
            <StatChip label="多来源" value={`${overview.multiSource} 条`} />
          </div>
        </Surface>
      </section>

      {sections.map((section) => (
        <section className="page-section" key={section.type}>
          <SectionHeader
            eyebrow={section.eyebrow}
            title={section.title}
            description={section.description}
            action={<Badge tone={section.badgeTone}>{`${section.items.length} 条`}</Badge>}
          />

          <div className="grid grid--2">
            {section.items.map((insight) => (
              <InsightCard key={insight.id} insight={insight} compact />
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

const INSIGHT_TYPE_ORDER: InsightType[] = ["deadline", "commitment", "summary", "direction", "project"];

const INSIGHT_GROUP_META: Record<
  InsightType,
  {
    eyebrow: string;
    title: string;
    description: string;
  }
> = {
  deadline: {
    eyebrow: "优先处理",
    title: "截止提醒",
    description: "这组卡片最适合先看，通常对应明确时间点或必须先处理的动作。",
  },
  commitment: {
    eyebrow: "优先处理",
    title: "承诺提醒",
    description: "这组卡片说明你已经对外或对内做过承诺，建议先把责任链理顺。",
  },
  summary: {
    eyebrow: "整理输出",
    title: "主题简报",
    description: "这组卡片更适合被整理成一段能快速扫读的总结。",
  },
  direction: {
    eyebrow: "整理输出",
    title: "方向判断",
    description: "这组卡片更像是下一步判断，适合先看理由，再决定是否继续推进。",
  },
  project: {
    eyebrow: "项目追踪",
    title: "项目发现",
    description: "这组卡片偏向项目线索，适合直接挂回主题继续补上下文。",
  },
};

type InsightSection = {
  type: InsightType;
  eyebrow: string;
  title: string;
  description: string;
  items: InsightCardModel[];
  badgeTone: "neutral" | "task" | "interest" | "hybrid" | "accent" | "warning";
};

function buildOverview(items: InsightCardModel[]) {
  const total = items.length;
  const highPriority = items.filter((item) => item.tone === "high").length;
  const actionNow = items.filter((item) => item.type === "deadline" || item.type === "commitment").length;
  const multiSource = items.filter((item) => item.sourceTitles.length > 1).length;

  return {
    total,
    highPriority,
    actionNow,
    multiSource,
  };
}

function buildInsightSections(items: InsightCardModel[]): InsightSection[] {
  const groups = new Map<InsightType, InsightCardModel[]>();

  for (const item of items) {
    const bucket = groups.get(item.type) ?? [];
    bucket.push(item);
    groups.set(item.type, bucket);
  }

  return INSIGHT_TYPE_ORDER.flatMap((type) => {
    const groupItems = groups.get(type);
    if (!groupItems || groupItems.length === 0) {
      return [];
    }

    const sortedItems = [...groupItems].sort(sortInsightCard);
    const meta = INSIGHT_GROUP_META[type];
    const leadItem = sortedItems[0];
    const sourceCoverage = countUniqueSources(sortedItems);

    return [
      {
        type,
        eyebrow: meta.eyebrow,
        title: meta.title,
        description: `${trimText(leadItem.reason, 42)} · 覆盖 ${sourceCoverage} 个来源锚点。`,
        items: sortedItems,
        badgeTone: toneToBadgeTone(leadItem.tone),
      },
    ];
  });
}

function sortInsightCard(left: InsightCardModel, right: InsightCardModel) {
  const toneDelta = toneRank(left.tone) - toneRank(right.tone);
  if (toneDelta !== 0) {
    return toneDelta;
  }

  const sourceDelta = right.sourceTitles.length - left.sourceTitles.length;
  if (sourceDelta !== 0) {
    return sourceDelta;
  }

  return left.title.localeCompare(right.title, "zh-Hans-CN");
}

function toneRank(tone: InsightTone) {
  if (tone === "high") return 0;
  if (tone === "medium") return 1;
  return 2;
}

function toneToBadgeTone(tone: InsightTone): "neutral" | "task" | "interest" | "hybrid" | "accent" | "warning" {
  if (tone === "high") return "warning";
  if (tone === "medium") return "hybrid";
  return "neutral";
}

function countUniqueSources(items: InsightCardModel[]) {
  const uniqueSources = new Set<string>();

  for (const item of items) {
    for (const sourceTitle of item.sourceTitles) {
      uniqueSources.add(sourceTitle);
    }
  }

  return uniqueSources.size;
}

function trimText(value: string, maxLength: number) {
  if (value.length <= maxLength) {
    return value;
  }

  return `${value.slice(0, maxLength - 1)}…`;
}
