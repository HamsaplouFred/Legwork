"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function NavLinks({ items }: { items: { href: string; label: string }[] }) {
  const path = usePathname();
  return (
    <ul className="flex flex-wrap gap-x-5 gap-y-1 text-sm">
      {items.map((n) => {
        const current = n.href === "/" ? path === "/" : path.startsWith(n.href);
        return (
          <li key={n.href}>
            <Link href={n.href} className="nav-link" aria-current={current ? "page" : undefined}>
              {n.label}
            </Link>
          </li>
        );
      })}
    </ul>
  );
}
