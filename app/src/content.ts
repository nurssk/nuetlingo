import type { Item, MockPaper, QType, Theory, Unit } from './types'

const itemFiles = import.meta.glob<Item[]>('../../content/items/*.json', { eager: true, import: 'default' })
const theoryFiles = import.meta.glob<Theory>('../../content/theory/*.json', { eager: true, import: 'default' })

const mockFiles = import.meta.glob<MockPaper>('../../content/mocks/*.json', { eager: true, import: 'default' })

/** Practice bank (path + training). Past papers stay separate so a mock is never seen before it is sat. */
export const allItems: Item[] = Object.values(itemFiles).flat()
export const mockPapers: MockPaper[] = Object.values(mockFiles).sort((a, b) => b.id.localeCompare(a.id))
export const itemById = new Map([...allItems, ...mockPapers.flatMap((m) => m.items)].map((i) => [i.id, i]))
const theories: Theory[] = Object.values(theoryFiles)

// Curriculum order follows the tutor's lessons: structure first, then gaps, then errors, then abstract types.
const UNITS: Omit<Unit, 'theory' | 'lessons'>[] = [
  { id: 'mc', title: 'Главный вывод', subtitle: 'Main Conclusion', types: ['main_conclusion'], color: '#2f6bff' },
  { id: 'dc', title: 'Что следует из текста', subtitle: 'Drawing a Conclusion', types: ['drawing_conclusion'], color: '#7c4dff' },
  { id: 'as', title: 'Скрытое допущение', subtitle: 'Assumption', types: ['assumption'], color: '#00a884' },
  { id: 'fl', title: 'Ошибка в рассуждении', subtitle: 'Identifying the Flaw', types: ['flaw'], color: '#ff5a5f' },
  { id: 'ws', title: 'Усилить и ослабить', subtitle: 'Strengthen / Weaken', types: ['strengthen', 'weaken'], color: '#f59e0b' },
  { id: 'pr', title: 'Применить принцип', subtitle: 'Applying Principles', types: ['principle'], color: '#0ea5e9' },
  { id: 'ma', title: 'Похожий аргумент', subtitle: 'Matching Arguments', types: ['matching'], color: '#d946ef' },
  { id: 'ps', title: 'Решение задач', subtitle: 'Problem Solving', types: ['problem_solving'], color: '#10b981' },
]

export const LESSON_SIZE = 5

function chunk<T>(xs: T[], n: number): T[][] {
  const out: T[][] = []
  for (let i = 0; i < xs.length; i += n) out.push(xs.slice(i, i + n))
  // fold a tiny tail into the previous lesson instead of a 1–2 question lesson
  if (out.length > 1 && out[out.length - 1].length < 3) out[out.length - 2].push(...out.pop()!)
  return out
}

export const units: Unit[] = UNITS.map((u) => {
  const items = allItems
    .filter((i) => u.types.includes(i.type))
    .sort((a, b) => a.difficulty - b.difficulty || a.id.localeCompare(b.id, undefined, { numeric: true }))
  return {
    ...u,
    theory: theories.filter((t) => u.types.includes(t.type)),
    lessons: chunk(items, LESSON_SIZE),
  }
})

export const typeLabel: Record<QType, string> = {
  main_conclusion: 'Главный вывод',
  drawing_conclusion: 'Вывод из текста',
  assumption: 'Допущение',
  flaw: 'Ошибка',
  strengthen: 'Усиление',
  weaken: 'Ослабление',
  matching: 'Похожий аргумент',
  principle: 'Принцип',
  problem_solving: 'Задачи',
}

/** Question types present in the bank, in curriculum order. */
export const presentTypes: QType[] = units.flatMap((u) => u.types).filter((t) => allItems.some((i) => i.type === t))
