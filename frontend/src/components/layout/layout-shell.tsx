// made by murari ambati
"use client";

import { usePathname } from "next/navigation";
import { AuthenticatedShell } from "@/components/layout/authenticated-shell";

const PUBLIC_ROUTES = ["/login"];

export function LayoutShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  // Login page gets no shell at all
  if (PUBLIC_ROUTES.includes(pathname)) {
    return <>{children}</>;
  }

  // Landing page (/) gets no shell — it redirects or shows public content
  if (pathname === "/") {
    return <>{children}</>;
  }

  // Everything else goes through the authenticated shell
  return <AuthenticatedShell>{children}</AuthenticatedShell>;
}
