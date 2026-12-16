import { ButtonLink } from '../components/ui'

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-xl px-4 py-20 text-center sm:px-6">
      <p className="text-sm font-semibold text-brand-700">404</p>
      <h1 className="mt-2 text-2xl font-bold text-slate-900">This page doesn’t exist</h1>
      <ButtonLink to="/" className="mt-6">
        Back to TokenTrim
      </ButtonLink>
    </div>
  )
}
