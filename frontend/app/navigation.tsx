"use client";
import { usePathname } from "next/navigation";
import { useState, useEffect } from "react";
import { Menu, X, ChevronDown, Sun, Moon } from "lucide-react";

const homeLinks = [
  ["/#how", "How it works"],
  ["/demo", "Sample case"],
  ["/cases", "My cases"],
];
const primary = [
  ["/workspace", "Workspace"],
  ["/cases", "My cases"],
  ["/intelligence", "Connections"],
];
const tools = [
  ["/reports", "Community reports"],
  ["/analytics", "Model performance"],
  ["/website", "Check a website"],
  ["/status", "System status"],
  ["/demo", "Sample case"],
];
export default function Navigation() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const [light, setLight] = useState(true);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    setLight(document.documentElement.dataset.theme !== "dark");
    const keys = (event: KeyboardEvent) => {
      if (
        event.defaultPrevented ||
        event.metaKey ||
        event.ctrlKey ||
        !event.altKey ||
        event.shiftKey
      )
        return;
      if (
        (event.target as HTMLElement)?.closest(
          "input,textarea,select,[contenteditable]",
        )
      )
        return;
      if (event.code === "KeyN" || event.code === "KeyC") {
        event.preventDefault();
        window.location.assign(event.code === "KeyN" ? "/workspace" : "/cases");
      }
    };
    const toast = (event: Event) =>
      setNotice((event as CustomEvent<string>).detail);
    document.addEventListener("keydown", keys);
    window.addEventListener("hireguard-notice", toast);
    return () => {
      document.removeEventListener("keydown", keys);
      window.removeEventListener("hireguard-notice", toast);
    };
  }, []);
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(""), 3500);
    return () => clearTimeout(timer);
  }, [notice]);
  function theme() {
    const next = light ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    setLight(!light);
    try {
      localStorage.setItem("hireguard.theme", next);
    } catch {}
  }
  const home = path === "/";
  const active = path.startsWith("/investigations/") ? "/cases" : path;
  return (
    <div
      className="mast"
      onKeyDown={(e) => {
        if (e.key === "Escape") {
          setOpen(false);
          e.currentTarget.querySelector("details")?.removeAttribute("open");
        }
      }}
    >
      <nav aria-label="Main">
        <a href="/" className="wordmark">
          <svg width="34" height="36" viewBox="0 0 34 36" aria-hidden="true">
            <path
              fill="currentColor"
              d="M1 5 15 0v11l-6 3v7l6-3v16L1 24Zm32 0L19 0v16l6-3v7l-6 3v11l14-10Z"
            />
          </svg>
          HireGuard
        </a>
        <div id="routeLinks" className={open ? "expanded" : ""}>
          {(home ? homeLinks : primary).map(([url, label]) => (
            <a
              key={url}
              href={url}
              title={
                url === "/workspace"
                  ? "New investigation (Alt + N)"
                  : url === "/cases"
                    ? "Cases (Alt + C)"
                    : undefined
              }
              aria-current={active === url ? "page" : undefined}
            >
              {label}
            </a>
          ))}
          {!home && (
            <details
              onBlur={(e) => {
                if (!e.currentTarget.contains(e.relatedTarget))
                  e.currentTarget.open = false;
              }}
            >
              <summary>
                More <ChevronDown size={16} />
              </summary>
              <div>
                {tools.map(([url, label]) => (
                  <a
                    key={url}
                    href={url}
                    aria-current={active === url ? "page" : undefined}
                  >
                    {label}
                  </a>
                ))}
              </div>
            </details>
          )}
        </div>
        {path === "/" && (
          <a href="/workspace" className="start">
            Check an offer
          </a>
        )}
        <button
          className="theme"
          onClick={theme}
          aria-label={light ? "Switch to dark theme" : "Switch to light theme"}
        >
          {light ? <Moon size={18} /> : <Sun size={18} />}
        </button>
        <button
          aria-label="Toggle navigation"
          aria-expanded={open}
          aria-controls="routeLinks"
          onClick={() => setOpen(!open)}
        >
          {open ? <X /> : <Menu />}
        </button>
      </nav>
      <div role="status" aria-live="polite">
        {notice && <div className="notice">{notice}</div>}
      </div>
    </div>
  );
}
