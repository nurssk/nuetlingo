import type { Item, MockPaper, QType, Subject, Theory, Unit } from './types'

const itemFiles = import.meta.glob<Item[]>('../../content/items/*.json', { eager: true, import: 'default' })
const theoryFiles = import.meta.glob<Theory>('../../content/theory/*.json', { eager: true, import: 'default' })

const mockFiles = import.meta.glob<MockPaper>('../../content/mocks/*.json', { eager: true, import: 'default' })
// Licensed papers kept out of git: present only on the tutor's machine, simply absent elsewhere.
const privateMockFiles = import.meta.glob<MockPaper>('../../content/private/mocks/*.json', { eager: true, import: 'default' })

/** Practice bank (path + training). Past papers stay separate so a mock is never seen before it is sat. */
export const allItems: Item[] = Object.values(itemFiles).flat()
export const mockPapers: MockPaper[] = [...Object.values(mockFiles), ...Object.values(privateMockFiles)].sort((a, b) => b.id.localeCompare(a.id))
export const itemById = new Map([...allItems, ...mockPapers.flatMap((m) => m.items)].map((i) => [i.id, i]))
const theories: Theory[] = Object.values(theoryFiles)

// Curriculum order follows the tutor's lessons: structure first, then gaps, then errors, then abstract types.
const UNITS: Omit<Unit, 'theory' | 'lessons' | 'subject'>[] = [
  { id: 'mc', title: 'Главный вывод', subtitle: 'Main Conclusion', types: ['main_conclusion'], color: '#2f6bff' },
  { id: 'dc', title: 'Что следует из текста', subtitle: 'Drawing a Conclusion', types: ['drawing_conclusion'], color: '#7c4dff' },
  { id: 'as', title: 'Скрытое допущение', subtitle: 'Assumption', types: ['assumption'], color: '#00a884' },
  { id: 'fl', title: 'Ошибка в рассуждении', subtitle: 'Identifying the Flaw', types: ['flaw'], color: '#ff5a5f' },
  { id: 'ws', title: 'Усилить и ослабить', subtitle: 'Strengthen / Weaken', types: ['strengthen', 'weaken'], color: '#f59e0b' },
  { id: 'pr', title: 'Применить принцип', subtitle: 'Applying Principles', types: ['principle'], color: '#0ea5e9' },
  { id: 'ma', title: 'Похожий аргумент', subtitle: 'Matching Arguments', types: ['matching'], color: '#d946ef' },
  { id: 'ps', title: 'Решение задач', subtitle: 'Problem Solving', types: ['problem_solving'], color: '#10b981' },
  // Mathematics follows the sections of the NUET 2024 specification (M1–M5)
  { id: 'mnu', title: 'Числа, степени, корни', subtitle: 'Units & Number', types: ['m_number'], color: '#2f6bff' },
  { id: 'mra', title: 'Отношения и проценты', subtitle: 'Ratio & Proportion', types: ['m_ratio'], color: '#7c4dff' },
  { id: 'mal', title: 'Выражения и формулы', subtitle: 'Algebra', types: ['m_algebra'], color: '#00a884' },
  { id: 'meq', title: 'Уравнения и неравенства', subtitle: 'Equations & Inequalities', types: ['m_equations'], color: '#ff5a5f' },
  { id: 'mgr', title: 'Графики и последовательности', subtitle: 'Functions, Graphs & Sequences', types: ['m_graphs'], color: '#f59e0b' },
  { id: 'man', title: 'Углы и окружности', subtitle: 'Angles, Polygons & Circles', types: ['m_angles'], color: '#0ea5e9' },
  { id: 'mme', title: 'Площади, объёмы, подобие', subtitle: 'Mensuration & Similarity', types: ['m_mensuration'], color: '#d946ef' },
  { id: 'mtr', title: 'Тригонометрия и векторы', subtitle: 'Trigonometry, Coordinates & Vectors', types: ['m_trig'], color: '#10b981' },
]

export const subjectOf = (t: QType): Subject => (t.startsWith('m_') ? 'math' : 'ct')
export const subjectLabel: Record<Subject, string> = { math: 'Math', ct: 'Critical Thinking' }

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
    subject: subjectOf(u.types[0]),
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
  m_number: 'Числа и степени',
  m_ratio: 'Отношения и проценты',
  m_algebra: 'Выражения',
  m_equations: 'Уравнения',
  m_graphs: 'Графики',
  m_angles: 'Углы и окружности',
  m_mensuration: 'Площади и объёмы',
  m_trig: 'Тригонометрия',
}

/** Question types present in the bank, in curriculum order. */
export const presentTypes: QType[] = units.flatMap((u) => u.types).filter((t) => allItems.some((i) => i.type === t))
