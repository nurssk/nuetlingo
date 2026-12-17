import { useEffect, useRef, useState } from 'react'
import { subjectOf, typeLabel } from './content'
import { finishSession, recordAnswer } from './store'
import type { Item, Key } from './types'
import { Figure, Line, ProgressBar, Rich } from './ui'

interface Props {
  items: Item[]
  title: string
  color: string
  lessonKey?: string // set for path lessons so completion is remembered
  onExit: () => void
}

const XP_PER_CORRECT = 2
const XP_FINISH = 10

/** Practice session: answer → instant feedback with разбор; wrong answers come back once at the end. */
export function Lesson({ items, title, color, lessonKey, onExit }: Props) {
  const [queue, setQueue] = useState<Item[]>(items)
  const [pos, setPos] = useState(0)
  const [picked, setPicked] = useState<Key | null>(null)
  const [checked, setChecked] = useState(false)
  const [firstTry, setFirstTry] = useState<Record<string, boolean>>({})
  const [finished, setFinished] = useState<null | { xp: number; acc: number; secs: number }>(null)
  const started = useRef(Date.now())
  const requeued = useRef(new Set<string>())

  const item = queue[pos]
  const correct = checked && picked === item?.answer
  const doneCount = pos + (checked ? 1 : 0)

  function check() {
    if (!picked || checked) return
    const ok = picked === item.answer
    setChecked(true)
    if (!(item.id in firstTry)) {
      setFirstTry((f) => ({ ...f, [item.id]: ok }))
      recordAnswer(item.id, ok)
    } else if (ok) {
      recordAnswer(item.id, true) // fixed on the retry: drop it from the mistakes queue
    }
    if (!ok && !requeued.current.has(item.id)) {
      requeued.current.add(item.id)
      setQueue((q) => [...q, item])
    }
  }

  function next() {
    if (pos + 1 < queue.length) {
      setPos(pos + 1)
      setPicked(null)
      setChecked(false)
      return
    }
    const first = Object.values(firstTry)
    const nCorrect = first.filter(Boolean).length
    const acc = first.length ? nCorrect / first.length : 0
    const xp = XP_FINISH + nCorrect * XP_PER_CORRECT
    finishSession(xp, lessonKey, acc)
    setFinished({ xp, acc, secs: Math.round((Date.now() - started.current) / 1000) })
  }

  // keyboard: A–E / 1–5 to pick, Enter to check / continue
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (finished) return
      if (e.key === 'Enter') return checked ? next() : check()
      if (checked) return
      const k = e.key.toUpperCase()
      const idx = '12345678'.indexOf(k)
      const key = (idx >= 0 ? 'ABCDEFGH'[idx] : k) as Key
      if (item?.options.some((o) => o.key === key)) setPicked(key)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  if (finished) {
    return (
      <div className="screen center">
        <div className="result">
          <div className="result-emoji">{finished.acc >= 0.8 ? '🏆' : finished.acc >= 0.5 ? '💪' : '📚'}</div>
          <h1>{finished.acc >= 0.8 ? 'Отлично!' : finished.acc >= 0.5 ? 'Хорошая работа' : 'Урок пройден'}</h1>
          <div className="stats-row">
            <Stat label="XP" value={`+${finished.xp}`} tone="amber" />
            <Stat label="С первой попытки" value={`${Math.round(finished.acc * 100)}%`} tone="green" />
            <Stat label="Время" value={fmtTime(finished.secs)} tone="blue" />
          </div>
          <button className="btn primary wide" style={{ '--c': color } as React.CSSProperties} onClick={onExit}>
            Продолжить
          </button>
        </div>
      </div>
    )
  }

  if (!item) return null
  const math = subjectOf(item.type) === 'math'

  return (
    <div className="screen lesson">
      <header className="lesson-top">
        <button className="icon-btn" aria-label="Выйти" onClick={() => (doneCount === 0 || confirm('Выйти? Прогресс урока не сохранится.')) && onExit()}>
          ✕
        </button>
        <ProgressBar value={doneCount / queue.length} color={color} />
      </header>

      <div className="lesson-body">
        <div className="eyebrow" style={{ color }}>
          {requeued.current.has(item.id) && pos >= items.length ? '↻ Ещё раз · ' : ''}
          {lessonKey || title === typeLabel[item.type] ? title : `${typeLabel[item.type]} · ${title}`}
        </div>
        {item.passage && (
          <div className="passage">
            <Rich text={item.passage} math={math} />
          </div>
        )}
        {item.image && <Figure src={item.image} />}
        <h2 className="question"><Line text={item.question} math={math} /></h2>
        <div className="options">
          {item.options.map((o) => {
            const state = !checked
              ? picked === o.key ? 'picked' : ''
              : o.key === item.answer ? 'right' : o.key === picked ? 'wrong' : 'dim'
            return (
              <button key={o.key} className={`option ${state}`} disabled={checked} onClick={() => setPicked(o.key)}>
                <span className="opt-key">{o.key}</span>
                <span><Line text={o.text} math={math} /></span>
              </button>
            )
          })}
        </div>
      </div>

      <footer className={`sheet ${checked ? (correct ? 'ok' : 'bad') : ''}`}>
        {checked && (
          <div className="feedback">
            <h3>{correct ? '✓ Верно!' : `✗ Правильный ответ: ${item.answer}`}</h3>
            {!correct && picked && item.whyWrong[picked] && (
              <p className="why-wrong">
                <strong>Почему не {picked}:</strong> <Line text={item.whyWrong[picked]} math={math} />
              </p>
            )}
            <div className="explain">
              <Rich text={item.explanation} math={math} />
            </div>
            {item.confidence !== 'high' && <p className="flag">Ответ на проверке у преподавателя</p>}
            {item.verified && <p className="verified">Сверено с ключом {item.verified}</p>}
          </div>
        )}
        <button
          className={`btn wide ${checked ? (correct ? 'success' : 'danger') : 'primary'}`}
          disabled={!picked}
          onClick={checked ? next : check}
        >
          {checked ? 'Дальше' : 'Проверить'}
        </button>
      </footer>
    </div>
  )
}

export function Stat({ label, value, tone }: { label: string; value: string; tone: 'amber' | 'green' | 'blue' | 'red' }) {
  return (
    <div className={`stat ${tone}`}>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
    </div>
  )
}

export function fmtTime(s: number) {
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}
