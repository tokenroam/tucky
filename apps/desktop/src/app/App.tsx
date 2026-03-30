import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./layout/AppShell";
import { routePaths } from "./route-paths";
import { createMockEngineClient } from "@/lib/engine-client/mock";
import { createHttpEngineClient } from "@/lib/engine-client/http";
import { EngineClientProvider } from "@/lib/engine-client/provider";
import { HomePage } from "@/features/home/ui/HomePage";
import { SearchPage } from "@/features/search/ui/SearchPage";
import { MemoryDetailPage } from "@/features/memory-detail/ui/MemoryDetailPage";
import { TopicPage } from "@/features/topics/ui/TopicPage";
import { InsightsPage } from "@/features/insights/ui/InsightsPage";
import { SettingsPage } from "@/features/settings/ui/SettingsPage";

const engineBaseUrl = import.meta.env.VITE_ENGINE_BASE_URL as string | undefined;
const activeEngineClient = engineBaseUrl ? createHttpEngineClient(engineBaseUrl) : createMockEngineClient();

/**
 * 应用入口。
 * 这里只组装路由与 provider，不把具体页面逻辑塞进这一层。
 */
export function App() {
  return (
    <EngineClientProvider value={activeEngineClient}>
      <BrowserRouter>
        <AppShell>
          <Routes>
            <Route path={routePaths.home} element={<HomePage />} />
            <Route path={routePaths.search} element={<SearchPage />} />
            <Route path="/memory/:memoryId" element={<MemoryDetailPage />} />
            <Route path={routePaths.topics} element={<TopicPage />} />
            <Route path="/topics/:topicId" element={<TopicPage />} />
            <Route path={routePaths.insights} element={<InsightsPage />} />
            <Route path={routePaths.settings} element={<SettingsPage />} />
            <Route path="*" element={<Navigate to={routePaths.home} replace />} />
          </Routes>
        </AppShell>
      </BrowserRouter>
    </EngineClientProvider>
  );
}
