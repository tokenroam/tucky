import type { MemoryDetail, TopicDetail } from "@/shared/model/contracts";
import { homeFeedInterestItems, homeFeedTaskItems, topicCards } from "./demo-data.base";

/**
 * 详情级演示数据。
 * 这里会把首页浅数据扩成详情页需要的路由原因、证据锚点和时间线。
 */
export const memoryDetails: Record<string, MemoryDetail> = {
  "m-1001": {
    ...homeFeedTaskItems[0],
    routeReason: "该内容包含明确负责人、截止时间、预算和交付物，事务密度高。",
    routeSignals: ["出现动作词：交付、确认、补齐", "实体密度高：人名、日期、金额"],
    extractedText:
      "李明承诺周五前交第一版方案，预算上限 30 万，供应商报价需要在周中补齐后再汇总。",
    rawPreview: "会议录音转写片段 / 现场截图 / 临时备注",
    evidence: [
      { label: "负责人", detail: "李明" },
      { label: "截止时间", detail: "周五" },
      { label: "预算", detail: "30 万" },
    ],
    timeline: [
      { label: "投喂", time: "2026-03-26 10:00", description: "用户上传会议录音。" },
      { label: "抽取", time: "2026-03-26 10:01", description: "提取出负责人、时间和预算。" },
      { label: "路由", time: "2026-03-26 10:02", description: "判定为 task。" },
    ],
    relatedItems: [
      { id: "m-1004", title: "AI 编码工具文章", summary: "同主题的推进记录。" },
      { id: "m-1002", title: "3 月报销提醒", summary: "同样带有明确截止点。" },
    ],
    actions: [
      { label: "生成待办", tone: "primary", hint: "把承诺动作拆成行动项" },
      { label: "添加提醒", tone: "secondary", hint: "在截止日前再次提醒" },
    ],
  },
  "m-1002": {
    ...homeFeedTaskItems[1],
    routeReason: "该内容包含明确日期、金额和报销节点，适合直接进入事务型处理。",
    routeSignals: ["出现日期字段：3 月 31 日", "出现金额字段：1,248 元"],
    extractedText: "3 月 31 日前完成报销，金额为 1,248 元，附件需要补齐。",
    rawPreview: "发票照片 / 审批单截图 / 备注文本",
    evidence: [
      { label: "报销截止", detail: "3 月 31 日" },
      { label: "金额", detail: "1,248 元" },
      { label: "状态", detail: "待补附件" },
    ],
    timeline: [
      { label: "投喂", time: "2026-03-25 18:20", description: "用户上传报销图片。" },
      { label: "抽取", time: "2026-03-25 18:21", description: "提取出日期与金额。" },
      { label: "路由", time: "2026-03-25 18:22", description: "判定为 task。" },
    ],
    relatedItems: [{ id: "m-1001", title: "Q2 增长会纪要", summary: "同样需要截止提醒。" }],
    actions: [
      { label: "生成提醒", tone: "primary", hint: "在截止日前再次提醒" },
      { label: "核对附件", tone: "secondary", hint: "检查发票和审批单是否齐全" },
    ],
  },
  "m-1003": {
    ...homeFeedInterestItems[0],
    routeReason: "该内容没有明确事务约束，但持续围绕同一主题讨论方法、路线和观点。",
    routeSignals: ["来源为视频访谈", "主题词重复出现：agent、工具、可解释性"],
    extractedText:
      "这一批材料讨论 agent 规划、工具执行和可解释性三条路线，并强调先把可控性做稳。",
    rawPreview: "视频字幕 / 访谈摘录 / 网页补充材料",
    evidence: [
      { label: "来源数量", detail: "3 条" },
      { label: "核心观点", detail: "规划优先，执行可控" },
      { label: "适合动作", detail: "生成主题简报" },
    ],
    timeline: [
      { label: "投喂", time: "2026-03-26 15:40", description: "导入访谈视频。" },
      { label: "抽取", time: "2026-03-26 15:41", description: "压缩成主题概括。" },
      { label: "路由", time: "2026-03-26 15:42", description: "判定为 interest。" },
    ],
    relatedItems: [
      { id: "m-1004", title: "AI 编码工具文章", summary: "同属技术主题雷达。" },
      { id: "m-1001", title: "Q2 增长会纪要", summary: "同样具备下一步建议。" },
    ],
    actions: [
      { label: "生成主题简报", tone: "primary", hint: "压缩最近材料的共识和分歧" },
      { label: "提炼方向", tone: "secondary", hint: "给出下一步值得跟进的方向" },
    ],
  },
  "m-1004": {
    ...homeFeedInterestItems[1],
    routeReason: "该内容主要围绕主题归纳和观点比较，没有明确事务约束。",
    routeSignals: ["来源为网页摘录", "出现主题词：编码工具、代理式协作"],
    extractedText: "文章对比了代理式编码工具、补全式工具和 IDE 内协作形态。",
    rawPreview: "网页摘录 / 文章笔记 / 重点标注",
    evidence: [
      { label: "来源", detail: "网页摘录" },
      { label: "主题", detail: "AI 编码工具" },
      { label: "适合动作", detail: "归并到主题页" },
    ],
    timeline: [
      { label: "投喂", time: "2026-03-24 11:40", description: "用户保存网页材料。" },
      { label: "抽取", time: "2026-03-24 11:41", description: "压缩为观点摘要。" },
      { label: "路由", time: "2026-03-24 11:42", description: "判定为 hybrid。" },
    ],
    relatedItems: [{ id: "m-1003", title: "Agent Engineering 访谈摘录", summary: "同一技术主题的另一材料。" }],
    actions: [
      { label: "生成简报", tone: "primary", hint: "整理成主题概览" },
      { label: "挂到主题", tone: "secondary", hint: "继续收集相近材料" },
    ],
  },
};

export const topicDetails: Record<string, TopicDetail> = {
  "topic-q2-growth": {
    ...topicCards[0],
    summary: "围绕投放、落地页和周会承诺形成的推进上下文，当前最需要的是把任务拆细。",
    timeline: [
      { label: "3 月 26 日", detail: "李明确认周五前交方案，预算上限 30 万。" },
      { label: "3 月 25 日", detail: "补充供应商报价与落地页修改建议。" },
      { label: "3 月 22 日", detail: "第一次讨论增长实验和数据口径。" },
    ],
    keyFacts: ["负责人：李明", "截止：周五", "预算：30 万", "风险：报价未齐"],
    pendingItems: ["补齐供应商报价", "确认交付物口径", "建立周五提醒"],
    sourceItems: [memoryDetails["m-1001"], memoryDetails["m-1004"]],
    suggestions: ["生成项目推进清单", "整理对外同步摘要"],
  },
  "topic-agent-engineering": {
    ...topicCards[1],
    summary: "围绕 agent 规划、工具调用和可解释性演化的长期关注主题，最近开始出现方向收敛。",
    timeline: [
      { label: "3 月 26 日", detail: "访谈视频强调规划先于执行。" },
      { label: "3 月 24 日", detail: "网页摘录对比了代理式工具和补全式工具。" },
      { label: "3 月 20 日", detail: "补充了编码代理的实现笔记。" },
    ],
    keyFacts: ["核心观点：规划优先", "来源分布：视频 / 网页 / 文本", "最近变化：开始收敛到可解释性"],
    pendingItems: ["整理主题简报", "提炼值得跟进的方向"],
    sourceItems: [memoryDetails["m-1003"]],
    suggestions: ["生成主题简报", "提炼一个值得跟进的方向"],
  },
  "topic-reimburse": {
    ...topicCards[2],
    summary: "所有报销单据、审批流和截止时间都聚在一个主题里，适合用提醒和核对清单收口。",
    timeline: [
      { label: "3 月 25 日", detail: "发票日期与审批单完成对齐。" },
      { label: "3 月 21 日", detail: "确认付款对象和报销周期。" },
    ],
    keyFacts: ["截止：3 月 31 日", "金额：1,248 元", "状态：待报销"],
    pendingItems: ["发送最后提醒", "检查附件齐全性"],
    sourceItems: [memoryDetails["m-1002"]],
    suggestions: ["生成提醒卡", "整理提交清单"],
  },
};
