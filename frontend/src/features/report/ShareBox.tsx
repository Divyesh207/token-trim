import { useState } from 'react'
import { Button } from '../../components/ui'
import { formatUsd } from '../../lib/format'
import type { WorkloadReport } from '../../lib/types'

/** The growth loop: a public link with a preview image, one click to copy or post it. */
export function ShareBox({ url, report }: { url: string; report: WorkloadReport }) {
  const [copied, setCopied] = useState<'idle' | 'copied' | 'failed'>('idle')
  const text =
    report.verdict === 'efficient'
      ? 'Ran our LLM API spend through TokenTrim: already close to the cheapest setup.'
      : `TokenTrim says we could cut our LLM API bill by ${formatUsd(report.totals.monthly_savings)}/month.`

  async function copy() {
    try {
      await navigator.clipboard.writeText(url)
      setCopied('copied')
    } catch {
      setCopied('failed')
    }
  }

  const link = 'inline-flex items-center rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-800 shadow-sm hover:bg-slate-50'
  return (
    <div>
      <div className="flex flex-col gap-2 sm:flex-row">
        <label htmlFor="share-url" className="sr-only">
          Public link to this report
        </label>
        <input
          id="share-url"
          readOnly
          value={url}
          onFocus={(e) => e.currentTarget.select()}
          className="block w-full min-w-0 rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-800"
        />
        <Button variant="secondary" onClick={copy} className="shrink-0">
          {copied === 'copied' ? 'Copied' : 'Copy link'}
        </Button>
      </div>
      <p className="mt-1 text-xs text-slate-500" role="status">
        {copied === 'failed' ? 'Copy failed: select the link and copy it yourself.' : 'Anyone with the link sees the models, volumes and savings. Never your email or company.'}
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <a className={link} target="_blank" rel="noopener noreferrer" href={`https://x.com/intent/post?text=${encodeURIComponent(text)}&url=${encodeURIComponent(url)}`}>
          Post on X
        </a>
        <a className={link} target="_blank" rel="noopener noreferrer" href={`https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(url)}`}>
          Share on LinkedIn
        </a>
        <a className={link} href={url}>
          Open public page
        </a>
      </div>
    </div>
  )
}
