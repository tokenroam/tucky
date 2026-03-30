import { EmptyState, SectionHeader, Surface } from "@/shared/ui/primitives";
import { useSettingsSnapshot } from "../model/useSettingsSnapshot";

/**
 * 设置页。
 * 目前先保留本地优先、引擎状态和输入类型说明，后续再接真实配置。
 */
export function SettingsPage() {
  const state = useSettingsSnapshot();

  if (state.status === "loading") {
    return <Surface className="page-state">设置页正在打开…</Surface>;
  }

  if (state.status === "error") {
    return <EmptyState title="设置页不可用" description={state.error ?? "设置加载失败"} />;
  }

  const snapshot = state.data;

  if (!snapshot) {
    return null;
  }

  return (
    <div className="page page--settings">
      <SectionHeader eyebrow="设置" title="本地优先壳层" description={snapshot.privacyNote} />

      <div className="grid grid--2">
        <Surface>
          <p className="section-subtitle">运行状态</p>
          <div className="detail-pair">
            <strong>存储模式</strong>
            <span>{snapshot.storageMode}</span>
          </div>
          <div className="detail-pair">
            <strong>引擎状态</strong>
            <span>{snapshot.engineState}</span>
          </div>
        </Surface>

        <Surface>
          <p className="section-subtitle">支持的输入类型</p>
          <div className="stack">
            {snapshot.sourceModes.map((mode) => (
              <div key={mode} className="detail-pair">
                <span>{mode}</span>
              </div>
            ))}
          </div>
        </Surface>
      </div>
    </div>
  );
}
