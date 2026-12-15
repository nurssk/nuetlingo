import { useSyncExternalStore } from 'react'

// All progress lives in localStorage for now; one object so it is easy to move to a backend later.
export interface ItemStat {
  seen: number
  correct: number
  last: number // timestamp of last attempt
  lastCorrect: boolean
}
export interface Progress {
  xp: number
  streak: number
  lastDay: string // YYYY-MM-DD of the last day with a finished lesson
  dailyGoal: number
  todayXp: number
  todayDay: string
  done: Record<string, number> // lessonKey "unitId:index" -> best accuracy (0..1)
  theorySeen: Record<string, true> // unitId
  items: Record<string, ItemStat>
  mocks: { at: number; title: string; score: number; total: number; seconds: number }[]
}

const KEY = 'oila.progress.v1'
const fresh = (): Progress => ({
  xp: 0, streak: 0, lastDay: '', dailyGoal: 30, todayXp: 0, todayDay: '',
  done: {}, theorySeen: {}, items: {}, mocks: [],
})

let state: Progress = load()
const listeners = new Set<() => void>()

function load(): Progress {
  try {
    const raw = localStorage.getItem(KEY)
    return raw ? { ...fresh(), ...JSON.parse(raw) } : fresh()
  } catch {
    return fresh()
  }
}

export function update(fn: (p: Progress) => Progress) {
  state = fn(state)
  localStorage.setItem(KEY, JSON.stringify(state))
  listeners.forEach((l) => l())
}

export function useProgress(): Progress {
  return useSyncExternalStore(
    (l) => (listeners.add(l), () => listeners.delete(l)),
    () => state,
  )
}

export const today = (d = new Date()) => d.toLocaleDateString('sv-SE') // YYYY-MM-DD in local time

function dayDiff(a: string, b: string) {
  return Math.round((Date.parse(b) - Date.parse(a)) / 86_400_000)
}

/** Streak shown to the user: still alive if the last lesson was today or yesterday. */
export function liveStreak(p: Progress) {
  if (!p.lastDay) return 0
  return dayDiff(p.lastDay, today()) <= 1 ? p.streak : 0
}

export function todayXp(p: Progress) {
  return p.todayDay === today() ? p.todayXp : 0
}

export function recordAnswer(id: string, correct: boolean) {
  update((p) => {
    const s = p.items[id] ?? { seen: 0, correct: 0, last: 0, lastCorrect: false }
    return {
      ...p,
      items: { ...p.items, [id]: { seen: s.seen + 1, correct: s.correct + (correct ? 1 : 0), last: Date.now(), lastCorrect: correct } },
    }
  })
}

export function finishSession(xp: number, lessonKey?: string, accuracy?: number) {
  update((p) => {
    const t = today()
    const gap = p.lastDay ? dayDiff(p.lastDay, t) : Infinity
    const streak = gap === 0 ? p.streak : gap === 1 ? p.streak + 1 : 1
    const done = { ...p.done }
    if (lessonKey && accuracy !== undefined) done[lessonKey] = Math.max(done[lessonKey] ?? 0, accuracy)
    return {
      ...p,
      xp: p.xp + xp,
      todayXp: (p.todayDay === t ? p.todayXp : 0) + xp,
      todayDay: t,
      streak,
      lastDay: t,
      done,
    }
  })
}

export function markTheory(unitId: string) {
  update((p) => ({ ...p, theorySeen: { ...p.theorySeen, [unitId]: true } }))
}

export function saveMock(title: string, score: number, total: number, seconds: number) {
  update((p) => ({ ...p, mocks: [...p.mocks, { at: Date.now(), title, score, total, seconds }] }))
}

export function resetProgress() {
  update(() => fresh())
}

/** Items whose last attempt was wrong — the "work on mistakes" queue, oldest first. */
export function mistakeIds(p: Progress) {
  return Object.entries(p.items)
    .filter(([, s]) => !s.lastCorrect)
    .sort((a, b) => a[1].last - b[1].last)
    .map(([id]) => id)
}
