"""路由纠正构造器。

这层把“用户想把一条记忆改成另一种处理模式”所需的派生逻辑单独收口，
避免 `MemoryService` 既要编排流程又要承担大量字符串与字段重建细节。
"""

from __future__ import annotations

from tucky_engine.domain.models import Memory, RouteCorrection


def build_route_correction(
    memory: Memory,
    corrected_processing_mode: str,
    correction_reason: str,
) -> RouteCorrection:
    """基于现有 memory 构造一条可落库的路由纠正记录。"""

    normalized_mode = normalize_mode(corrected_processing_mode)
    reason = correction_reason.strip() or "用户手动纠正路由"
    corrected_item_type = derive_item_type(memory, normalized_mode)
    corrected_summary = derive_summary(memory, normalized_mode)
    corrected_working_text = derive_working_text(memory, normalized_mode, corrected_summary)
    corrected_route_reason = f"用户手动改为{mode_label(normalized_mode)}：{reason}"
    return RouteCorrection(
        memory_id=memory.id or 0,
        previous_processing_mode=memory.processing_mode or "task",
        corrected_processing_mode=normalized_mode,
        previous_item_type=memory.item_type or "待办",
        corrected_item_type=corrected_item_type,
        previous_route_reason=memory.route_reason or "系统初始路由结果",
        corrected_route_reason=corrected_route_reason,
        correction_reason=reason,
        corrected_summary=corrected_summary,
        corrected_working_text=corrected_working_text,
    )


def normalize_mode(value: str) -> str:
    """校验并标准化处理模式。"""

    normalized = value.strip().lower()
    if normalized not in {"task", "interest", "hybrid"}:
        raise ValueError(f"unsupported processing mode: {value}")
    return normalized


def derive_item_type(memory: Memory, processing_mode: str) -> str:
    """在人工改路由时，顺带给出更贴合模式的业务分类。"""

    text = f"{memory.title} {memory.content} {memory.summary}".lower()
    if processing_mode == "task":
        if any(keyword in text for keyword in ("报销", "付款", "发票", "账单", "金额")):
            return "账单/报销"
        if any(keyword in text for keyword in ("预约", "复查", "会议", "行程")):
            return "行程/预约"
        if any(keyword in text for keyword in ("方案", "客户", "项目", "需求")):
            return "项目素材"
        return "待办"
    if processing_mode == "interest":
        if any(keyword in text for keyword in ("新闻", "热点", "资讯")):
            return "新闻动态"
        if any(keyword in text for keyword in ("观点", "分析", "评论")):
            return "观点/分析"
        return "参考资料"
    return "项目素材" if memory.source_type in {"image", "pdf", "audio", "video", "file"} else "决策材料"


def derive_summary(memory: Memory, processing_mode: str) -> str:
    """根据目标模式生成一条更贴近用户心智的摘要。"""

    topic_name = memory.topics[0] if memory.topics else "当前主题"
    if processing_mode == "task":
        return f"这条内容已改为事务型处理，后续重点围绕 {topic_name} 推进具体动作。"
    if processing_mode == "interest":
        return f"这条内容已改为兴趣型处理，后续更适合围绕 {topic_name} 做持续归纳。"
    return f"这条内容已改为混合型处理，后续会同时保留 {topic_name} 的事实视图和主题视图。"


def derive_working_text(memory: Memory, processing_mode: str, summary: str) -> str:
    """给纠正后的条目重建默认工作表征。"""

    key_fields = memory.metadata.get("key_fields", [])
    lines = ["工作表征", f"处理模式: {processing_mode}", f"摘要: {summary}"]
    if key_fields:
        lines.append("关键字段: " + "；".join(str(field) for field in key_fields[:4]))
    if memory.topics:
        lines.append("主题: " + " / ".join(memory.topics[:3]))
    return "\n".join(lines)


def mode_label(processing_mode: str) -> str:
    """把内部模式码转成用户可读标签。"""

    if processing_mode == "interest":
        return "兴趣型"
    if processing_mode == "hybrid":
        return "混合型"
    return "事务型"
