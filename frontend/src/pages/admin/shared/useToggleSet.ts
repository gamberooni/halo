import { useState, useCallback } from "react";

/**
 * Manages a `Set<string>` with a stable toggle function.
 *
 * Replaces the repeated pattern:
 * ```ts
 * setState((prev) => {
 *   const next = new Set(prev);
 *   if (next.has(id)) next.delete(id); else next.add(id);
 *   return next;
 * });
 * ```
 *
 * @param initial - Optional initial set of IDs.
 * @returns `[set, toggle, setSet]`
 */
export function useToggleSet(
  initial?: Set<string>
): [Set<string>, (id: string) => void, React.Dispatch<React.SetStateAction<Set<string>>>] {
  const [set, setSet] = useState<Set<string>>(initial ?? new Set());

  const toggle = useCallback((id: string) => {
    setSet((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  return [set, toggle, setSet];
}
