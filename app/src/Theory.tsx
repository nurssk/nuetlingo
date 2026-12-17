import { useState } from 'react'
import { markTheory } from './store'
import type { Unit } from './types'
import { Line, ProgressBar, Rich } from './ui'

/** "Как решать" — the tutor's slides as swipeable cards before the first lesson of a unit. */
export function Theory({ unit, onExit, onStart }: { unit: Unit; onExit: () => void; onStart: () => void }) {
  const cards = unit.theory.flatMap((t) => t.cards)
  const [i, setI] = useState(0)
  const last = i === cards.length - 1

  if (!cards.length) {
    return (
      <div className="screen center">
        <p>Теория для этого юнита ещё не загружена.</p>
        <button className="btn primary" onClick={onExit}>Назад</button>
      </div>
    )
  }

  return (
    <div className="screen lesson">
      <header className="lesson-top">
        <button className="icon-btn" aria-label="Закрыть" onClick={onExit}>✕</button>
        <ProgressBar value={(i + 1) / cards.length} color={unit.color} />
      </header>
      <div className="lesson-body">
        <div className="eyebrow" style={{ color: unit.color }}>
          Как решать · {unit.subtitle} · {i + 1}/{cards.length}
        </div>
        <div className="theory-card" style={{ borderColor: unit.color }}>
          <h2><Line text={cards[i].heading} math={unit.subject === 'math'} /></h2>
          <Rich text={cards[i].body} math={unit.subject === 'math'} />
        </div>
      </div>
      <footer className="sheet">
        <div className="row">
          {i > 0 && <button className="btn ghost" onClick={() => setI(i - 1)}>Назад</button>}
          <button
            className="btn primary wide"
            style={{ '--c': unit.color } as React.CSSProperties}
            onClick={() => {
              if (!last) return setI(i + 1)
              markTheory(unit.id)
              onStart()
            }}
          >
            {last ? 'К заданиям' : 'Понятно'}
          </button>
        </div>
      </footer>
    </div>
  )
}
