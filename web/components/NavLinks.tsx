"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

// Desktop shows every link in a row. On phones (CSS, max-width 640px) the list folds behind a Menu button so the
// header stays one line; the panel closes when a link is picked and on Escape.
export function NavLinks({ items }: { items: { href: string; label: string }[] }) {
  const path = usePathname();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <>
      <button
        type="button"
        className="nav-toggle"
        aria-expanded={open}
        aria-controls="main-nav-list"
        onClick={() => setOpen(!open)}
      >
        <span>{open ? "Close" : "Menu"}</span>
        <span aria-hidden className="nav-toggle-icon" />
      </button>
      <ul id="main-nav-list" className="flex flex-wrap gap-x-5 gap-y-1 text-sm" data-open={open || undefined}>
        {items.map((n) => {
          const current = n.href === "/" ? path === "/" : path.startsWith(n.href);
          return (
            <li key={n.href}>
              <Link href={n.href} className="nav-link" onClick={() => setOpen(false)} aria-current={current ? "page" : undefined}>
                {n.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </>
  );
}
