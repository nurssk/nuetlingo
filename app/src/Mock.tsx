import { useEffect, useRef, useState } from 'react'
import { fmtTime, Stat } from './Lesson'
import { typeLabel } from './content'
import { finishSession, recordAnswer, saveMock } from './store'
import type { Item, Key } from './types'
import { Figure, Rich } from './ui'

/** Exam mode: no feedback until the end, a countdown, free navigation and flags — like the real test. */
export function Mock({ items, minutes, title, onExit }: { items: Item[]; minutes: number; title: string; onExit: () => void }) {
  const [answers, setAnswers] = useState<Record<string, Key>>({})
  const [flags, setFlags] = useState<Record<string, true>>({})
  const [i, setI] = useState(0)
  const [left, setLeft] = useState(minutes * 60)
  const [submitted, setSubmitted] = useState(false)
  const [reviewI, setReviewI] = useState<number | null>(null)
  const started = useRef(Date.now())

  useEffect(() => {
    if (submitted) return
    const t = setInterval(() => setLeft((s) => s - 1), 1000)
    return () => clearInterval(t)
  }, [submitted])

  useEffect(() => {
    if (left <= 0 && !submitted) submit()
  })

  function submit() {
    if (submitted) return
    const score = items.filter((it) => answers[it.id] === it.answer).length
    items.forEach((it) => answers[it.id] && recordAnswer(it.id, answers[it.id] === it.answer))
    saveMock(title, score, items.length, Math.round((Date.now() - started.current) / 1000))
    finishSession(score * 2)
    setSubmitted(true)
  }

  if (submitted && reviewI === null) {
    const score = items.filter((it) => answers[it.id] === it.answer).length
    const byType = new Map<string, { ok: number; n: number }>()
    items.forEach((it) => {
      const r = byType.get(it.type) ?? { ok: 0, n: 0 }
      r.n++
      if (answers[it.id] === it.answer) r.ok++
      byType.set(it.type, r)
    })
    return (
      <div className="screen">
        <div className="page">
          <h1>Результат пробника</h1>
          <div className="stats-row">
            <Stat label="Баллы" value={`${score}/${items.length}`} tone="green" />
            <Stat label="Процент" value={`${Math.round((score / items.length) * 100)}%`} tone="blue" />
            <Stat label="Время" value={fmtTime(Math.round((Date.now() - started.current) / 1000))} tone="amber" />
          </div>
          <h3>По типам вопросов</h3>
          <div className="type-table">
            {[...byType].map(([t, r]) => (
              <div key={t} className="type-row">
                <span>{typeLabel[t as Item['type']]}</span>
                <span className={r.ok / r.n >= 0.7 ? 'good' : r.ok / r.n >= 0.4 ? 'mid' : 'low'}>
                  {r.ok}/{r.n}
                </span>
              </div>
            ))}
          </div>
          <h3>Разбор</h3>
          <div className="grid-nav">
            {items.map((it, k) => (
              <button key={it.id} className={`cell ${answers[it.id] === it.answer ? 'ok' : 'bad'}`} onClick={() => setReviewI(k)}>
                {k + 1}
              </button>
            ))}
          </div>
          <button className="btn primary wide" onClick={onExit}>Готово</button>
        </div>
      </div>
    )
  }

  const idx = reviewI ?? i
  const item = items[idx]
  const mine = answers[item.id]

  return (
    <div className="screen lesson">
      <header className="lesson-top">
        <button className="icon-btn" aria-label="Выйти" onClick={() => (submitted ? setReviewI(null) : confirm('Выйти из пробника? Ответы не сохранятся.') && onExit())}>
          ✕
        </button>
        <div className="mock-head">
          <span>{title} · {idx + 1}/{items.length}</span>
          {!submitted && <span className={`timer ${left < 300 ? 'hot' : ''}`}>⏱ {fmtTime(Math.max(0, left))}</span>}
        </div>
      </header>

      <div className="lesson-body">
        <div className="eyebrow">{typeLabel[item.type]}</div>
        {item.passage && <div className="passage"><Rich text={item.passage} /></div>}
        {item.image && <Figure src={item.image} />}
        <h2 className="question">{item.question}</h2>
        <div className="options">
          {item.options.map((o) => {
            const state = !submitted
              ? mine === o.key ? 'picked' : ''
              : o.key === item.answer ? 'right' : o.key === mine ? 'wrong' : 'dim'
            return (
              <button key={o.key} className={`option ${state}`} disabled={submitted} onClick={() => setAnswers({ ...answers, [item.id]: o.key })}>
                <span className="opt-key">{o.key}</span>
                <span>{o.text}</span>
              </button>
            )
          })}
        </div>
        {submitted && (
          <div className="explain boxed">
            {mine && mine !== item.answer && item.whyWrong[mine] && <p><strong>Почему не {mine}:</strong> {item.whyWrong[mine]}</p>}
            <Rich text={item.explanation} />
          </div>
        )}
      </div>

      <footer className="sheet">
        {!submitted && (
          <div className="grid-nav small">
            {items.map((it, k) => (
              <button key={it.id} className={`cell ${k === i ? 'cur' : ''} ${answers[it.id] ? 'ans' : ''} ${flags[it.id] ? 'flag' : ''}`} onClick={() => setI(k)}>
                {k + 1}
              </button>
            ))}
          </div>
        )}
        <div className="row">
          <button className="btn ghost" disabled={idx === 0} onClick={() => (submitted ? setReviewI(idx - 1) : setI(i - 1))}>←</button>
          {!submitted && (
            <button className={`btn ghost ${flags[item.id] ? 'on' : ''}`} onClick={() => setFlags((f) => {
              const n = { ...f }
              if (n[item.id]) delete n[item.id]
              else n[item.id] = true
              return n
            })}>
              ⚑
            </button>
          )}
          {idx < items.length - 1 ? (
            <button className="btn primary wide" onClick={() => (submitted ? setReviewI(idx + 1) : setI(i + 1))}>Дальше</button>
          ) : submitted ? (
            <button className="btn primary wide" onClick={() => setReviewI(null)}>К результату</button>
          ) : (
            <button className="btn success wide" onClick={() => {
              const blank = items.length - Object.keys(answers).length
              if (!blank || confirm(`Без ответа: ${blank}. Сдать?`)) submit()
            }}>
              Сдать
            </button>
          )}
        </div>
      </footer>
    </div>
  )
}
