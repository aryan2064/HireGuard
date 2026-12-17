"use client";

import { useCallback, useEffect, useState } from "react";
import { base, type Case } from "./desk";

type Summary = Pick<
  Case,
  | "id"
  | "title"
  | "created_at"
  | "revision"
  | "risk_score"
  | "assessment"
  | "archived"
  | "status"
>;

// Only repeat the read. Saving, archiving and deleting must never be replayed.
export function useCases() {
  const [items, setItems] = useState<Summary[]>();
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  const reload = useCallback(() => {
    setError("");
    setRevision((value) => value + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const delays = [750, 1500, 3000, 5000, 8000];
    async function load(attempt: number) {
      try {
        const response = await fetch(base + "/cases", {
          cache: "no-store",
          signal: AbortSignal.any([
            controller.signal,
            AbortSignal.timeout(8000),
          ]),
        });
        if (!response.ok && response.status < 500) {
          if (!controller.signal.aborted)
            setError(
              "Could not load cases (HTTP " +
                response.status +
                "). Open HireGuard at http://localhost:3000 and try again.",
            );
          return;
        }
        if (!response.ok) throw Error();
        const rows: Summary[] = await response.json();
        if (!Array.isArray(rows)) throw Error();
        if (!controller.signal.aborted) setItems(rows);
      } catch {
        if (controller.signal.aborted) return;
        if (attempt < delays.length) {
          timer = setTimeout(() => load(attempt + 1), delays[attempt]);
        } else {
          setError(
            "Could not refresh cases. Check that both HireGuard containers are running, then try again.",
          );
        }
      }
    }
    load(0);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [revision]);

  return { items, error, reload };
}
