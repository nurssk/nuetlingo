export type QType =
  | 'main_conclusion' | 'drawing_conclusion' | 'assumption' | 'flaw'
  | 'strengthen' | 'weaken' | 'matching' | 'principle' | 'problem_solving'
export type Key = 'A' | 'B' | 'C' | 'D' | 'E' | 'F' | 'G' | 'H'

export interface Item {
  id: string
  type: QType
  passage: string
  question: string
  options: { key: Key; text: string }[]
  answer: Key
  explanation: string
  whyWrong: Partial<Record<Key, string>>
  difficulty: 1 | 2 | 3
  image?: string
  source: string
  confidence: 'high' | 'medium' | 'low'
}

export interface Theory {
  type: QType
  title: string
  cards: { heading: string; body: string }[]
}

export interface Unit {
  id: string
  title: string
  subtitle: string
  types: QType[]
  color: string
  theory: Theory[]
  lessons: Item[][]
}

export interface MockPaper {
  id: string
  title: string
  source: string
  minutes: number
  items: Item[]
}
