import {
  BookOpenText,
  Clock3,
  Menu,
  Moon,
  Plus,
  Settings2,
  SlidersHorizontal,
  Sun,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useApp } from "../lib/app-context";
import { CouncilMark, Logo } from "./Logo";
import { cx } from "./ui";

interface NavItem {
  to: string;
  labelZh: string;
  labelEn: string;
  icon: ReactNode;
  end?: boolean;
}

const navItems: NavItem[] = [
  {
    to: "/",
    labelZh: "新议题",
    labelEn: "New inquiry",
    icon: <Plus size={15} aria-hidden="true" />,
    end: true,
  },
  {
    to: "/history",
    labelZh: "档案",
    labelEn: "Archive",
    icon: <Clock3 size={15} aria-hidden="true" />,
  },
  {
    to: "/manual",
    labelZh: "人工比较",
    labelEn: "Compare",
    icon: <BookOpenText size={15} aria-hidden="true" />,
  },
  {
    to: "/preferences",
    labelZh: "个性化",
    labelEn: "Preferences",
    icon: <SlidersHorizontal size={15} aria-hidden="true" />,
  },
  {
    to: "/settings",
    labelZh: "设置",
    labelEn: "Settings",
    icon: <Settings2 size={15} aria-hidden="true" />,
  },
];

export function AppShell() {
  const { choose, locale, setLocale, theme, toggleTheme } = useApp();
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const drawerRef = useRef<HTMLElement>(null);
  const headerRef = useRef<HTMLElement>(null);
  const mainRef = useRef<HTMLElement>(null);
  const footerRef = useRef<HTMLElement>(null);
  const restoreFocusRef = useRef(false);

  const isRuntime = /^\/(chamber|review|report)(\/|$)/.test(location.pathname);
  const visibleNavItems = useMemo(
    () => navItems.filter((item) => !(isRuntime && item.to === "/history")),
    [isRuntime],
  );

  useEffect(() => {
    restoreFocusRef.current = false;
    setMenuOpen(false);
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [location.pathname]);

  useEffect(() => {
    document.body.classList.toggle("menu-open", menuOpen);
    return () => document.body.classList.remove("menu-open");
  }, [menuOpen]);

  useEffect(() => {
    const drawer = drawerRef.current;
    if (!drawer) return;
    if (menuOpen) drawer.removeAttribute("inert");
    else drawer.setAttribute("inert", "");
  }, [menuOpen]);

  useEffect(() => {
    if (!menuOpen) return;
    restoreFocusRef.current = true;
    const previous = document.activeElement as HTMLElement | null;
    const drawer = drawerRef.current;
    const background = [headerRef.current, mainRef.current, footerRef.current].filter(
      (node): node is HTMLElement => Boolean(node),
    );
    background.forEach((node) => node.setAttribute("inert", ""));
    drawer?.removeAttribute("inert");
    const focusTimer = window.setTimeout(() => {
      const first = drawer?.querySelector<HTMLElement>(
        'button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])',
      );
      first?.focus();
    }, 30);

    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        return;
      }
      if (event.key !== "Tab" || !drawer) return;
      const focusables = Array.from(
        drawer.querySelectorAll<HTMLElement>(
          'button:not([disabled]), a[href], input:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      ).filter((node) => node.getAttribute("tabindex") !== "-1");
      if (!focusables.length) return;
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (event.shiftKey && (document.activeElement === first || !drawer.contains(document.activeElement))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !drawer.contains(document.activeElement))) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => {
      window.clearTimeout(focusTimer);
      document.removeEventListener("keydown", handleKey);
      background.forEach((node) => node.removeAttribute("inert"));
      if (restoreFocusRef.current) {
        (previous ?? menuButtonRef.current)?.focus();
      }
    };
  }, [menuOpen]);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        {choose("跳到主要内容", "Skip to main content")}
      </a>
      <header className="site-header" ref={headerRef}>
        <div className="site-header__inner">
          <Logo />
          <nav className="desktop-nav" aria-label={choose("主要导航", "Primary navigation")}>
            {visibleNavItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) => cx("nav-link", isActive && "is-active")}
              >
                {choose(item.labelZh, item.labelEn)}
              </NavLink>
            ))}
          </nav>
          <div className="header-tools">
            <button
              type="button"
              className="locale-switch"
              onClick={() => setLocale(locale === "zh" ? "en" : "zh")}
              aria-label={choose("切换为英文", "Switch to Chinese")}
            >
              <span className={cx(locale === "zh" && "is-active")}>中</span>
              <span className="locale-switch__rule" />
              <span className={cx(locale === "en" && "is-active")}>EN</span>
            </button>
            <button
              type="button"
              className="icon-btn"
              onClick={toggleTheme}
              aria-label={choose("切换深浅模式", "Toggle color theme")}
            >
              {theme === "light" ? (
                <Moon size={17} aria-hidden="true" />
              ) : (
                <Sun size={17} aria-hidden="true" />
              )}
            </button>
            <button
              ref={menuButtonRef}
              type="button"
              className="icon-btn mobile-menu-btn"
              onClick={() => setMenuOpen(true)}
              aria-label={choose("打开菜单", "Open menu")}
              aria-expanded={menuOpen}
              aria-controls="council-mobile-drawer"
              aria-haspopup="dialog"
            >
              <Menu size={19} aria-hidden="true" />
            </button>
          </div>
        </div>
      </header>

      <div
        className={cx("mobile-drawer-backdrop", menuOpen && "is-open")}
        onClick={() => setMenuOpen(false)}
        aria-hidden="true"
      />
      <aside
        ref={drawerRef}
        id="council-mobile-drawer"
        className={cx("mobile-drawer", menuOpen && "is-open")}
        aria-hidden={!menuOpen}
        role="dialog"
        aria-modal="true"
        aria-labelledby="council-mobile-drawer-title"
      >
        <div className="mobile-drawer__top">
          <div className="brand">
            <CouncilMark small />
            <span className="brand__copy">
              <span className="brand__name" id="council-mobile-drawer-title">THE COUNCIL</span>
            </span>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={() => setMenuOpen(false)}
            aria-label={choose("关闭菜单", "Close menu")}
            tabIndex={menuOpen ? 0 : -1}
          >
            <X size={20} aria-hidden="true" />
          </button>
        </div>
        <nav className="mobile-nav" aria-label={choose("移动导航", "Mobile navigation")}>
          {visibleNavItems.map((item, index) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              tabIndex={menuOpen ? 0 : -1}
              onClick={() => {
                restoreFocusRef.current = false;
              }}
              className={({ isActive }) => cx("mobile-nav__link", isActive && "is-active")}
            >
              <span className="mobile-nav__number">0{index + 1}</span>
              <span>{item.icon}</span>
              <span>{choose(item.labelZh, item.labelEn)}</span>
            </NavLink>
          ))}
        </nav>
        <p className="mobile-drawer__note">
          {choose(
            "本地优先 · API 密钥永不会进入浏览器",
            "Local-first · API keys never enter the browser",
          )}
        </p>
      </aside>

      <main id="main-content" tabIndex={-1} ref={mainRef}>
        <Outlet />
      </main>

      <footer className="site-footer" ref={footerRef}>
        <div className="site-footer__brand">
          <CouncilMark small />
          <p>THE COUNCIL</p>
        </div>
        <p className="site-footer__statement">
          {choose(
            "不是替你做决定，而是让判断经得起分歧。",
            "Not a machine for answers. A room for better questions.",
          )}
        </p>
        <div className="site-footer__meta">
          <span>MKT350 · Emerging Technologies, Communication & Culture</span>
          <span>{choose("本地研究工具 · 2026", "Local research instrument · 2026")}</span>
        </div>
      </footer>
    </div>
  );
}

