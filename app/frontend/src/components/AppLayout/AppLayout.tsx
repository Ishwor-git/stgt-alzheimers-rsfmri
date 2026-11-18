import { type ReactNode, useEffect, useRef } from "react";
import { NavLink, useLocation } from "react-router-dom";

import { navItems, routes } from "@/config/app";
import { text } from "@/config/text";

import { Banner } from "../Banner/Banner";
import { cx } from "../cx";
import { ThemeToggle } from "../ThemeToggle/ThemeToggle";
import styles from "./AppLayout.module.css";

interface AppLayoutProps {
  children: ReactNode;
  /** Header slot for the model status pill (wired to /api/health in F5). */
  status?: ReactNode;
  /** The backend's disclaimer; always shown, falls back to the local copy. */
  disclaimer?: string;
}

/** After in-app navigation, move focus to <main> so screen readers start at the new page. */
function useFocusOnNavigate() {
  const { pathname } = useLocation();
  const mainRef = useRef<HTMLElement>(null);
  const firstPath = useRef(pathname);
  useEffect(() => {
    if (pathname === firstPath.current) return;
    firstPath.current = "";
    mainRef.current?.focus();
  }, [pathname]);
  return mainRef;
}

export function AppLayout({ children, status, disclaimer = text.disclaimerFallback }: AppLayoutProps) {
  const mainRef = useFocusOnNavigate();
  return (
    <>
      <a className={styles.skip} href="#main">
        {text.layout.skipToContent}
      </a>
      <header className={styles.header}>
        <span className={styles.brand}>{text.appName}</span>
        <nav aria-label={text.nav.label} className={styles.nav}>
          {navItems.map((key) => (
            <NavLink
              key={key}
              to={routes[key]}
              end={key === "overview"}
              className={({ isActive }) => cx(styles.link, isActive && styles.active)}
            >
              {text.nav[key]}
            </NavLink>
          ))}
        </nav>
        <div className={styles.tools}>
          {status}
          <ThemeToggle />
        </div>
      </header>
      <div className={styles.page}>
        <Banner tone="disclaimer">{disclaimer}</Banner>
        <main id="main" ref={mainRef} tabIndex={-1} className={styles.main}>
          {children}
        </main>
      </div>
    </>
  );
}
