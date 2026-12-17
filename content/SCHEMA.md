# Content schema (NUET Critical Thinking)

## content/items/<type>.json — array of Item
```ts
type QType = 'main_conclusion'|'drawing_conclusion'|'assumption'|'flaw'|'strengthen'|'weaken'|'matching'|'principle'|'problem_solving'
  | 'm_number'|'m_ratio'|'m_algebra'|'m_equations'|'m_graphs'|'m_angles'|'m_mensuration'|'m_trig';   // Mathematics
type Key = 'A'|'B'|'C'|'D'|'E'|'F'|'G'|'H';  // keep every option the source has
interface Item {
  id: string;            // "<prefix>-NN", e.g. "mc-01", "dc-07", "as-03", "fl-12", "ws-04", "ma-02", "pr-05", "ps-09"
  type: QType;
  passage: string;       // argument text exactly as in the source (fix OCR typos only), paragraphs separated by "\n\n". "" if the whole question is an image.
  question: string;      // e.g. "Which one of the following best expresses the main conclusion of the above argument?"
  options: { key: Key; text: string }[];   // usually A–E
  answer: Key;
  explanation: string;   // RUSSIAN, 2–5 sentences in the tutor's style: разбери структуру (premise → conclusion / gap), почему верный ответ верный. English terms (premise, conclusion, assumption, flaw) are fine.
  whyWrong: Partial<Record<Key, string>>;  // RUSSIAN, one short line for EVERY wrong option (name the trap: "это premise, а не вывод", "generalisation", "вне текста", "слишком сильно (only)")
  difficulty: 1 | 2 | 3;
  image?: string;        // "img/<id>.png" — ONLY when a table/chart/diagram/figure is needed to answer; copy the screenshot to app/public/img/<id>.png
  source: string;        // original screenshot file name(s), "folder/file.png; folder/file2.png"
  verified?: string;     // official key this answer was checked against, e.g. "TSA 2018 Q7" (written by scripts/check_keys.py)
  confidence: 'high' | 'medium' | 'low';   // how sure you are of the answer key
}
```

## content/theory/<type>.json — Theory
```ts
interface Theory {
  type: QType;
  title: string;          // RU, e.g. "Главный вывод (Main Conclusion)"
  cards: { heading: string; body: string }[];  // RU, 4–8 short cards; body may use **bold**, "- " bullets and line breaks. One card = one idea. Include the algorithm / signal words / one mini-example.
}
```

## content/mocks/<id>.json — a full past paper used as a timed mock
```ts
interface Mock {
  id: string;        // e.g. "tsa-2019"
  title: string;     // e.g. "TSA Oxford 2019 · Section 1"
  source: string;    // pdf file name
  minutes: number;   // official time limit of the paper
  items: Item[];     // in paper order; ids "<mockid>-NN" e.g. "tsa-2019-07"; type = the CT question type, or 'problem_solving'
}
```

## Mathematics items
Same Item format, with these differences:
- passage: "" unless a longer context is needed; put the problem in `question`. English, as in the exam. explanation/whyWrong in Russian.
- Maths is LaTeX between single dollars: `$x^2-5x+6=0$` (KaTeX, inline only). In JSON escape backslashes: `"$\\frac{1}{2}$"`. Plain numbers and words stay outside the dollars. Never use a dollar sign for currency: write "£5" or "5 tenge".
- 4-6 options; exactly one is correct; wrong options come from real slips, and whyWrong names that slip.
- No calculator: numbers must work out by hand in about 2 minutes.
- Diagram needed: an SVG at app/public/img/<id>.svg, white background, viewBox about 360x260, black lines, labels >= 14px. Set image "img/<id>.svg".
- Every answer is computed independently in scripts/verify_math/<type>.py (sympy / brute force), not just asserted.

## Units of mathematics (NUET 2024 specification, sections M1-M5)
m_number: M1, M2 · m_ratio: M3 · m_algebra: M4.1-4.8 · m_equations: M4.15-4.17 · m_graphs: M4.9-4.14, M4.18-4.19
m_angles: M5.1-5.6, 5.8, 5.9 · m_mensuration: M5.11, 5.12, 5.14-5.17 · m_trig: M5.7, 5.10, 5.13, 5.18, 5.19
Outside the spec, do not use: calculus, sine/cosine rule, logarithms, probability, statistics.
