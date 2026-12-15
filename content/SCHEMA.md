# Content schema (NUET Critical Thinking)

## content/items/<type>.json — array of Item
```ts
type QType = 'main_conclusion'|'drawing_conclusion'|'assumption'|'flaw'|'strengthen'|'weaken'|'matching'|'principle'|'problem_solving';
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
