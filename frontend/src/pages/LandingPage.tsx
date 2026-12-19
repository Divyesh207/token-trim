import { ButtonLink, Card } from '../components/ui'
import { REPO_URL } from '../components/Layout'
import example from '../data/example.json'

const LEVERS = [
  {
    title: 'Right-size the model',
    body: 'Find the cheapest model rated for your task at the quality you need: frontier, good enough, or cheapest that works.',
  },
  {
    title: 'Cache the repeated prefix',
    body: 'Long system prompts are paid for on every request. We estimate your real cache hit rate from your traffic, not a guess.',
  },
  {
    title: 'Batch what can wait',
    body: 'Nightly jobs and back-office work can run at batch or off-peak rates, typically half price.',
  },
  {
    title: 'Route the easy requests',
    body: "Must stay on a frontier model? Send the easy share of traffic to a small model and keep the hard requests where they are.",
  },
]

const STEPS = [
  { n: '1', title: 'Describe your workload', body: 'Model, requests per month, prompt and response length, and the task. Several workloads at once.' },
  { n: '2', title: 'See the breakdown', body: 'Today’s spend, the optimised spend, each saving lever, and the top three alternatives per workload.' },
  { n: '3', title: 'Check our working', body: 'Every price links to the provider’s official page. Every model placement cites a public benchmark.' },
]

const FAQ = [
  {
    q: 'Is my data stored?',
    a: 'Your draft stays in your own browser. When you calculate, the workload and its results are saved under a random link so the report can be shared; that record has no name or email, only a salted hash of your IP address for rate limiting. If you enter your email (to get the report, a call or price alerts), it’s stored separately with any company, role and spend band you add, and never appears on the public page. Text in the plain-English box is sent to Groq to fill in the form and is not stored by us.',
  },
  {
    q: 'How accurate is this?',
    a: 'The arithmetic is exact for the numbers you enter, using list prices read from each provider’s official page on 16 Dec 2026. Your real bill will differ by as much as your averages and traffic patterns do. Assumptions (cache hit rate, routing share) are shown on every report.',
  },
  {
    q: 'Do you use AI to calculate my savings?',
    a: 'No. Costs and recommendations come from deterministic code you can read on GitHub. An LLM is only used, optionally, to turn a plain-English description into form fields you review first.',
  },
  {
    q: 'Why should I trust the model recommendations?',
    a: 'A model is only suggested if a public benchmark (Artificial Analysis, Arena) places it at or above the quality you asked for on your task type. Models without evidence are never recommended.',
  },
  {
    q: 'What is Meterline?',
    a: 'Meterline (fictional, for this assignment) sells committed-use LLM capacity and runs a routing gateway. Reports show what a 20% committed-capacity discount would add, separately from the savings you can capture yourself.',
  },
]

export function LandingPage() {
  return (
    <>
      <section className="border-b border-slate-200 bg-white">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 sm:py-24 lg:grid-cols-[1.1fr_0.9fr]">
          <div>
            <p className="text-sm font-semibold text-brand-700">Free LLM API cost audit · no signup</p>
            <h1 className="mt-4 text-4xl font-bold tracking-tight text-balance text-slate-900 sm:text-5xl">
              Find out what your LLM API bill should be.
            </h1>
            <p className="mt-5 max-w-xl text-lg text-pretty text-slate-600">
              Describe your workload. See which cheaper models meet your quality bar, what caching and batching would save, and every price’s source.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <ButtonLink to="/audit" className="px-6 py-3 text-base">
                Audit my LLM spend
              </ButtonLink>
              <ButtonLink to="/audit?example=1" variant="secondary" className="px-6 py-3 text-base">
                Try an example
              </ButtonLink>
            </div>
            <p className="mt-4 text-sm text-slate-500">Takes about two minutes. Results appear before we ask for anything.</p>
          </div>
          <Card className="p-6">
            <p className="text-sm font-medium text-slate-500">Example: support bot + ticket tagging on GPT-4o</p>
            <dl className="mt-4 grid grid-cols-2 gap-4">
              <div>
                <dt className="text-xs text-slate-500">Today</dt>
                <dd className="text-2xl font-semibold tabular-nums text-slate-900">${example.current_monthly}/mo</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Optimised</dt>
                <dd className="text-2xl font-semibold tabular-nums text-brand-700">${example.optimized_monthly}/mo</dd>
              </div>
            </dl>
            <div className="mt-5 h-3 overflow-hidden rounded-full bg-slate-100">
              <div className="h-full rounded-full bg-slate-400" style={{ width: `${(100 * example.optimized_monthly) / example.current_monthly}%` }} />
            </div>
            <p className="mt-3 text-sm text-slate-600">
              Move the bot to a cheaper tier-2 model and the tagging job to a small model on batch pricing.
            </p>
            <p className="mt-4 text-xs text-slate-500">Calculated by TokenTrim from the inputs in “Try an example”.</p>
          </Card>
        </div>
      </section>

      <section id="how-it-works" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-16 sm:px-6">
        <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">How it works</h2>
        <ol className="mt-8 grid gap-6 md:grid-cols-3">
          {STEPS.map((s) => (
            <li key={s.n} className="flex gap-4">
              <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-brand-50 text-sm font-bold text-brand-800">{s.n}</span>
              <div>
                <h3 className="font-semibold text-slate-900">{s.title}</h3>
                <p className="mt-1 text-slate-600">{s.body}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section className="border-y border-slate-200 bg-white">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">Four levers, counted once</h2>
          <p className="mt-3 max-w-2xl text-slate-600">
            Savings are applied in order, each on what is left after the one before, so a caching saving on a model you are leaving is never counted.
          </p>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {LEVERS.map((l) => (
              <Card key={l.title} className="p-5">
                <h3 className="font-semibold text-slate-900">{l.title}</h3>
                <p className="mt-2 text-sm text-slate-600">{l.body}</p>
              </Card>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">What teams say</h2>
        <p className="mt-2 text-sm font-medium text-amber-700">Mocked placeholder: illustrative quotes, not real customers.</p>
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <Card className="p-6">
            <blockquote className="text-slate-700">“We were sending every ticket-tagging call to our chat model. Moving it to a small model on batch cut that line by over 90%.”</blockquote>
            <p className="mt-3 text-sm text-slate-500">Mock: CTO, Series A support-automation startup</p>
          </Card>
          <Card className="p-6">
            <blockquote className="text-slate-700">“I liked that it told us our coding agent should stay where it was, and showed why.”</blockquote>
            <p className="mt-3 text-sm text-slate-500">Mock: Staff engineer, developer-tools company</p>
          </Card>
        </div>
      </section>

      <section className="border-t border-slate-200 bg-white">
        <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">Questions</h2>
          <div className="mt-6 divide-y divide-slate-200">
            {FAQ.map((f) => (
              <details key={f.q} className="group py-4">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 rounded-md font-medium text-slate-900 focus-visible:outline-2 focus-visible:outline-brand-600">
                  {f.q}
                  <span className="text-slate-400 transition-transform group-open:rotate-45" aria-hidden="true">+</span>
                </summary>
                <p className="mt-3 text-slate-600">{f.a}</p>
              </details>
            ))}
          </div>
          <p className="mt-10 text-sm text-slate-500">
            Read the method: <a className="underline underline-offset-4" href={`${REPO_URL}/blob/main/ARCHITECTURE.md`}>how the engine works</a>.
          </p>
        </div>
      </section>
    </>
  )
}
