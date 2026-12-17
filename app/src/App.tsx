import { useState } from 'react'
import { allItems, itemById, mockPapers, presentTypes, subjectLabel, subjectOf, typeLabel, units } from './content'
import { Lesson } from './Lesson'
import { Mock } from './Mock'
import { liveStreak, mistakeIds, resetProgress, todayXp, useProgress, type Progress } from './store'
import { Theory } from './Theory'
import type { Item, QType, Subject, Unit } from './types'
import { ProgressBar, shuffle } from './ui'

type Tab = 'path' | 'review' | 'mock' | 'me'
type Screen =
  | { kind: 'tabs' }
  | { kind: 'theory'; unit: Unit }
  | { kind: 'lesson'; items: Item[]; title: string; color: string; lessonKey?: string }
  | { kind: 'mock'; items: Item[]; minutes: number; title: string }

// NUET format: each section is 30 questions in 60 minutes, no calculator, no penalties.
const MOCK_SIZE = 30
const MOCK_MINUTES = 60
const PRACTICE_SIZE = 10
const SUBJECT_KEY = 'oila.subject'

export default function App() {
  const [tab, setTab] = useState<Tab>('path')
  const [subject, setSubjectState] = useState<Subject>(() => (localStorage.getItem(SUBJECT_KEY) === 'ct' ? 'ct' : 'math'))
  const setSubject = (s: Subject) => (localStorage.setItem(SUBJECT_KEY, s), setSubjectState(s))
  const [screen, setScreen] = useState<Screen>({ kind: 'tabs' })
  const p = useProgress()
  const home = () => setScreen({ kind: 'tabs' })

  if (screen.kind === 'theory') {
    const u = screen.unit
    return <Theory unit={u} onExit={home} onStart={() => startLesson(u, 0)} />
  }
  if (screen.kind === 'lesson') return <Lesson key={screen.lessonKey ?? screen.title + screen.items[0]?.id} {...screen} onExit={home} />
  if (screen.kind === 'mock') return <Mock {...screen} onExit={home} />

  function startLesson(u: Unit, i: number) {
    setScreen({ kind: 'lesson', items: u.lessons[i], title: `${u.title} · урок ${i + 1}`, color: u.color, lessonKey: `${u.id}:${i}` })
  }

  return (
    <div className="screen app">
      <TopBar p={p} />
      <main className="page">
        <div className="subjects" role="tablist" aria-label="Предмет">
          {(['math', 'ct'] as const).map((s) => (
            <button key={s} role="tab" aria-selected={subject === s} className={subject === s ? 'active' : ''} onClick={() => setSubject(s)}>
              {subjectLabel[s]}
            </button>
          ))}
        </div>
        {tab === 'path' && <PathView p={p} subject={subject} onTheory={(u) => setScreen({ kind: 'theory', unit: u })} onLesson={startLesson} />}
        {tab === 'review' && (
          <ReviewView
            p={p}
            subject={subject}
            onStart={(items, title) => setScreen({ kind: 'lesson', items, title, color: '#ff5a5f' })}
          />
        )}
        {tab === 'mock' && <MockView p={p} subject={subject} onStart={(items, minutes, title) => setScreen({ kind: 'mock', items, minutes, title })} />}
        {tab === 'me' && <MeView p={p} subject={subject} />}
      </main>
      <nav className="tabbar">
        {([
          ['path', '🧭', 'Путь'],
          ['review', '🔁', 'Ошибки'],
          ['mock', '⏱', 'Пробник'],
          ['me', '👤', 'Профиль'],
        ] as const).map(([id, icon, label]) => (
          <button key={id} className={tab === id ? 'active' : ''} onClick={() => setTab(id)}>
            <span className="tab-icon">{icon}</span>
            {label}
          </button>
        ))}
      </nav>
    </div>
  )
}

function TopBar({ p }: { p: Progress }) {
  const streak = liveStreak(p)
  const tx = todayXp(p)
  return (
    <header className="topbar">
      <div className="brand">ойла<span>NUET · Math + Critical Thinking</span></div>
      <div className="chips">
        <span className={`chip ${streak ? 'fire' : ''}`} title="Дней подряд">🔥 {streak}</span>
        <span className="chip xp" title="Опыт">⚡ {p.xp}</span>
      </div>
      <div className="goal" title="Цель на сегодня">
        <ProgressBar value={tx / p.dailyGoal} color="#f59e0b" />
        <small>{tx >= p.dailyGoal ? 'Цель дня выполнена ✓' : `Цель дня: ${tx}/${p.dailyGoal} XP`}</small>
      </div>
    </header>
  )
}

function PathView({ p, subject, onTheory, onLesson }: { p: Progress; subject: Subject; onTheory: (u: Unit) => void; onLesson: (u: Unit, i: number) => void }) {
  return (
    <div className="path">
      {units.filter((u) => u.subject === subject).map((u) => {
        const doneN = u.lessons.filter((_, i) => p.done[`${u.id}:${i}`] !== undefined).length
        const total = u.lessons.length
        return (
          <section key={u.id} className="unit">
            <div className="unit-banner" style={{ background: u.color }}>
              <div>
                <div className="unit-sub">{u.subtitle}</div>
                <h2>{u.title}</h2>
              </div>
              <button className="banner-btn" onClick={() => onTheory(u)} disabled={!u.theory.length}>📖 Теория</button>
            </div>
            {total === 0 ? (
              <p className="muted pad">Задания для этого юнита готовятся.</p>
            ) : (
              <>
                <div className="nodes">
                  {u.lessons.map((lesson, i) => {
                    const best = p.done[`${u.id}:${i}`]
                    const open = i === 0 || p.done[`${u.id}:${i - 1}`] !== undefined
                    const current = open && best === undefined
                    return (
                      <div key={i} className="node-wrap" style={{ transform: `translateX(${Math.sin(i * 1.1) * 70}px)` }}>
                        <button
                          className={`node ${best !== undefined ? 'done' : ''} ${current ? 'current' : ''}`}
                          style={{ '--c': u.color } as React.CSSProperties}
                          disabled={!open}
                          onClick={() => (i === 0 && !p.theorySeen[u.id] && u.theory.length ? onTheory(u) : onLesson(u, i))}
                          title={`Урок ${i + 1} · ${lesson.length} вопросов`}
                        >
                          {best === undefined ? (open ? '★' : '🔒') : best >= 0.8 ? '👑' : '✓'}
                        </button>
                        {current && <span className="node-label">Начать</span>}
                      </div>
                    )
                  })}
                </div>
                <div className="unit-foot muted">Уроков пройдено: {doneN}/{total}</div>
              </>
            )}
          </section>
        )
      })}
    </div>
  )
}

function ReviewView({ p, subject, onStart }: { p: Progress; subject: Subject; onStart: (items: Item[], title: string) => void }) {
  const mistakes = mistakeIds(p).map((id) => itemById.get(id)).filter((x): x is Item => !!x && subjectOf(x.type) === subject)
  const types = presentTypes.filter((t) => subjectOf(t) === subject)
  return (
    <div>
      <div className="card hero-card">
        <h2>Работа над ошибками</h2>
        <p className="muted">
          {mistakes.length
            ? `${mistakes.length} ${plural(mistakes.length, 'вопрос', 'вопроса', 'вопросов')} ждут повторения. Ответишь верно — уйдут из списка.`
            : 'Ошибок пока нет. Они появятся здесь после уроков.'}
        </p>
        <button className="btn danger wide" disabled={!mistakes.length} onClick={() => onStart(mistakes.slice(0, PRACTICE_SIZE), 'Работа над ошибками')}>
          Повторить {Math.min(PRACTICE_SIZE, mistakes.length) || ''}
        </button>
      </div>
      <h3>Тренировка по типу</h3>
      <div className="type-grid">
        {types.map((t) => {
          const pool = allItems.filter((i) => i.type === t)
          return (
            <button key={t} className="type-tile" onClick={() => onStart(shuffle(pool).slice(0, PRACTICE_SIZE), typeLabel[t])}>
              <strong>{typeLabel[t]}</strong>
              <span className="muted">{pool.length} вопр.</span>
            </button>
          )
        })}
      </div>
    </div>
  )
}

function MockView({ p, subject, onStart }: { p: Progress; subject: Subject; onStart: (items: Item[], minutes: number, title: string) => void }) {
  const size = Math.min(MOCK_SIZE, allItems.filter((i) => subjectOf(i.type) === subject).length)
  const papers = mockPapers.filter((m) => subjectOf(m.items[0].type) === subject)
  const mixed = `Смешанный · ${subjectLabel[subject]}`
  const best = (title: string) => p.mocks.filter((m) => m.title === title).sort((a, b) => b.score / b.total - a.score / a.total)[0]
  return (
    <div>
      <h2>Пробники</h2>
      <p className="muted">В NUET каждая секция — 30 вопросов за 60 минут, без калькулятора и без штрафов. Разбор откроется после сдачи.</p>
      <div className="paper-list">
        {papers.map((m) => {
          const b = best(m.title)
          return (
            <button key={m.id} className="paper" onClick={() => onStart(m.items, m.minutes, m.title)}>
              <div>
                <strong>{m.title}</strong>
                <span className="muted">{m.items.length} вопросов · {m.minutes} мин</span>
              </div>
              <span className={b ? 'paper-score' : 'paper-go'}>{b ? `${b.score}/${b.total}` : 'Начать'}</span>
            </button>
          )
        })}
        <button className="paper" disabled={!size} onClick={() => onStart(buildMock(subject), MOCK_MINUTES, mixed)}>
          <div>
            <strong>{mixed}</strong>
            <span className="muted">{size} вопросов из тренировочной базы · {MOCK_MINUTES} мин</span>
          </div>
          <span className="paper-go">Начать</span>
        </button>
      </div>
      {p.mocks.length > 0 && (
        <>
          <h3>История</h3>
          <div className="type-table">
            {[...p.mocks].reverse().map((m) => (
              <div key={m.at} className="type-row">
                <span>
                  {m.title ?? 'Пробник'}
                  <span className="muted small"> · {new Date(m.at).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })}</span>
                </span>
                <span>{m.score}/{m.total} · {Math.round((m.score / m.total) * 100)}%</span>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}

function MeView({ p, subject }: { p: Progress; subject: Subject }) {
  const types = presentTypes.filter((t) => subjectOf(t) === subject)
  return (
    <div>
      <h2>Прогресс по типам</h2>
      <div className="type-table">
        {types.map((t) => {
          const pool = allItems.filter((i) => i.type === t)
          const seen = pool.filter((i) => p.items[i.id])
          const ok = seen.filter((i) => p.items[i.id].lastCorrect).length
          return (
            <div key={t} className="type-row col">
              <div className="row-between">
                <span>{typeLabel[t]}</span>
                <span className="muted">{seen.length}/{pool.length} · {seen.length ? Math.round((ok / seen.length) * 100) : 0}% верно</span>
              </div>
              <ProgressBar value={seen.length ? ok / pool.length : 0} color="#10b981" />
            </div>
          )
        })}
      </div>
      <p className="muted small">Всего вопросов в базе: {allItems.length}. Прогресс хранится в этом браузере.</p>
      <button className="btn ghost" onClick={() => confirm('Сбросить весь прогресс?') && resetProgress()}>Сбросить прогресс</button>
    </div>
  )
}

/** Mixed mock with roughly even coverage of every question type. */
function buildMock(subject: Subject): Item[] {
  const bank = allItems.filter((i) => subjectOf(i.type) === subject)
  const byType = new Map<QType, Item[]>()
  shuffle(bank).forEach((i) => byType.set(i.type, [...(byType.get(i.type) ?? []), i]))
  const out: Item[] = []
  while (out.length < Math.min(MOCK_SIZE, bank.length)) {
    for (const pool of byType.values()) {
      const it = pool.pop()
      if (it && out.length < MOCK_SIZE) out.push(it)
    }
  }
  return shuffle(out)
}

function plural(n: number, one: string, few: string, many: string) {
  const m10 = n % 10, m100 = n % 100
  if (m10 === 1 && m100 !== 11) return one
  if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return few
  return many
}
