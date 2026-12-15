import { Fragment, type ReactNode } from 'react'

/** Tiny formatter for content text: **bold**, "- " bullets, blank line = paragraph. No HTML from content is ever injected. */
export function Rich({ text }: { text: string }) {
  const blocks = text.split(/\n{2,}/)
  return (
    <>
      {blocks.map((block, bi) => {
        const lines = block.split('\n')
        if (lines.every((l) => /^\s*[-•]\s+/.test(l))) {
          return (
            <ul key={bi}>
              {lines.map((l, li) => <li key={li}>{inline(l.replace(/^\s*[-•]\s+/, ''))}</li>)}
            </ul>
          )
        }
        return (
          <p key={bi}>
            {lines.map((l, li) => (
              <Fragment key={li}>
                {li > 0 && <br />}
                {inline(l)}
              </Fragment>
            ))}
          </p>
        )
      })}
    </>
  )
}

function inline(s: string): ReactNode[] {
  return s.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
    part.startsWith('**') && part.endsWith('**') ? <strong key={i}>{part.slice(2, -2)}</strong> : part,
  )
}

export function ProgressBar({ value, color }: { value: number; color?: string }) {
  return (
    <div className="bar">
      <div className="bar-fill" style={{ width: `${Math.round(Math.min(1, value) * 100)}%`, background: color }} />
    </div>
  )
}

export function shuffle<T>(xs: T[]): T[] {
  const a = [...xs]
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[a[i], a[j]] = [a[j], a[i]]
  }
  return a
}

/** Original screenshot / figure for questions that need a table or diagram; tap to open full size. */
export function Figure({ src }: { src: string }) {
  const url = `${import.meta.env.BASE_URL}${src}`
  return (
    <a className="figure" href={url} target="_blank" rel="noreferrer">
      <img src={url} alt="Таблица или рисунок к задаче" />
      <span>Нажми, чтобы увеличить</span>
    </a>
  )
}
