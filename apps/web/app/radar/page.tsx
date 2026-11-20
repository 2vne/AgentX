"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function RadarRedirect() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/policies");
  }, [router]);
  return null;
}
