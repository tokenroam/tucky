/**
 * 契约层统一出口。
 * 职责：给前端、引擎和测试一次性导出稳定的领域类型与 API DTO。
 * 边界：只做 re-export，不在这里引入额外业务语义。
 */

export * from "./shared";
export * from "./domain";
export * from "./api";

