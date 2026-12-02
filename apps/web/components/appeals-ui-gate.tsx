"use client";

import { useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";

import { APPEALS_UI_ENABLED } from "@/lib/features";

/** Hides appeals routes when the demo flag is off; does not delete backend data. */
export function AppealsUiGate({ children }: { children: ReactNode }) {
  const router = useRouter();

  useEffect(() => {
    if (!APPEALS_UI_ENABLED) {
      router.replace("/overview");
    }
  }, [router]);

  if (!APPEALS_UI_ENABLED) return null;
  return children;
}
