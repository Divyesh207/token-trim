import { useEffect, useState } from 'react'
import { loadDraft, saveDraft } from '../../lib/storage'
import { emptyLine, exampleLines, LIMITS, withoutInferred } from './draft'
import type { LineDraft } from './draft'

/** Workload form state that survives reloads (localStorage). `?example=1` loads the brief's example. */
export function useWorkloadDraft(useExample: boolean) {
  const [lines, setLines] = useState<LineDraft[]>(() => (useExample ? exampleLines() : (loadDraft() ?? [emptyLine()])))

  useEffect(() => {
    saveDraft(lines)
  }, [lines])

  return {
    lines,
    update: (id: string, patch: Partial<LineDraft>) =>
      setLines((prev) =>
        prev.map((l) => (l.id === id ? { ...l, ...patch, inferred: withoutInferred(l, Object.keys(patch)) } : l)),
      ),
    replaceAll: (next: LineDraft[]) => setLines(next.length ? next.slice(0, LIMITS.maxLines) : [emptyLine()]),
    add: () => setLines((prev) => (prev.length >= LIMITS.maxLines ? prev : [...prev, emptyLine()])),
    remove: (id: string) => setLines((prev) => (prev.length > 1 ? prev.filter((l) => l.id !== id) : prev)),
    reset: () => setLines([emptyLine()]),
    loadExample: () => setLines(exampleLines()),
  }
}
