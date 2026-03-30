import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { navigationItems } from "../navigation";
import { routePaths } from "../route-paths";
import { Button, TextInput } from "@/shared/ui/primitives";
import type { FormEvent, ReactNode } from "react";

/**
 * 应用级桌面壳层。
 * 这里承载导航、品牌、全局搜索入口和主内容区域，不放任何具体页面业务。
 */
export function AppShell({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const location = useLocation();

  function handleSearchSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const query = String(formData.get("query") ?? "").trim();

    navigate(query ? `${routePaths.search}?q=${encodeURIComponent(query)}` : routePaths.search);
  }

  return (
    <div className="app-shell">
      <aside className="shell-sidebar">
        <Link to={routePaths.home} className="brand">
          <span className="brand__mark">T</span>
          <span className="brand__copy">
            <strong>抽屉儿</strong>
            <small>Tucky Desktop</small>
          </span>
        </Link>

        <nav className="shell-nav" aria-label="主导航">
          {navigationItems.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              end={item.href === routePaths.home}
              className={({ isActive }) => (isActive ? "nav-link nav-link--active" : "nav-link")}
            >
              <span className="nav-link__label">{item.label}</span>
              <span className="nav-link__hint">{item.hint}</span>
            </NavLink>
          ))}
        </nav>

        <div className="shell-sidebar__note">
          <p>首页优先展示投喂回报、最近主题和建议，不把原始文件堆放在主视觉里。</p>
        </div>
      </aside>

      <main className="shell-main">
        <header className="shell-topbar">
          <form className="command-bar" onSubmit={handleSearchSubmit}>
            <label className="sr-only" htmlFor="global-search">
              全局搜索
            </label>
            <TextInput id="global-search" name="query" placeholder="搜一句你还记得的话，或者直接问抽屉儿" />
            <Button type="submit" variant="primary">
              搜索
            </Button>
          </form>

          <div className="shell-topbar__status">
            <span className="status-dot" />
            <span>当前位置：{location.pathname}</span>
          </div>
        </header>

        <div className="shell-content">{children}</div>
      </main>
    </div>
  );
}
