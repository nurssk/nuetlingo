import katex from 'katex'
import { Fragment, type ReactNode } from 'react'

/** Tiny formatter for content text: **bold**, "- " bullets, blank line = paragraph; with `math`, $...$ is LaTeX. Content HTML is never injected: KaTeX escapes its input. */
export function Rich({ text, math }: { text: string; math?: boolean }) {
  const blocks = text.split(/\n{2,}/)
  return (
    <>
      {blocks.map((block, bi) => {
        const lines = block.split('\n')
        if (lines.every((l) => /^\s*[-•]\s+/.test(l))) {
          return (
            <ul key={bi}>
              {lines.map((l, li) => <li key={li}>{inline(l.replace(/^\s*[-•]\s+/, ''), math)}</li>)}
            </ul>
          )
        }
        return (
          <p key={bi}>
            {lines.map((l, li) => (
              <Fragment key={li}>
                {li > 0 && <br />}
                {inline(l, math)}
              </Fragment>
            ))}
          </p>
        )
      })}
    </>
  )
}

/** One line of text with the same **bold** / $math$ rules, for questions and options. */
export function Line({ text, math }: { text: string; math?: boolean }) {
  return <>{inline(text, math)}</>
}

/** Full-size fractions: inline ones are too small to read on a phone. */
const tex = (s: string) => (s.includes('\\frac') ? `\\displaystyle ${s}` : s)

function inline(s: string, math?: boolean): ReactNode[] {
  // split on maths first, so a ** inside a formula is never read as bold
  return (math ? s.split(/(\$[^$]+\$)/g) : [s]).flatMap((part, i) =>
    math && part.length > 2 && part.startsWith('$') && part.endsWith('$')
      ? [<span key={`m${i}`} dangerouslySetInnerHTML={{ __html: katex.renderToString(tex(part.slice(1, -1)), { throwOnError: false }) }} />]
      : part.split(/(\*\*[^*]+\*\*)/g).map((b, j) =>
          b.startsWith('**') && b.endsWith('**') ? <strong key={`${i}-${j}`}>{b.slice(2, -2)}</strong> : b,
        ),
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
