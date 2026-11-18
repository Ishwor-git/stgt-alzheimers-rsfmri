import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";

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

export function AppLayout({ children, status, disclaimer = text.disclaimerFallback }: AppLayoutProps) {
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
        <main id="main" className={styles.main}>
          {children}
        </main>
      </div>
    </>
  );
}
