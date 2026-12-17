# nuetlingo

**Ойла** — подготовка к NUET: Math и Critical Thinking.

Подготовка к NUET (обе секции) в формате Duolingo: путь из юнитов по типам вопросов, теория перед уроком, мгновенный разбор, повтор ошибок, XP/стрик, пробники с таймером.

## Запуск

```bash
cd app && ~/.bun/bin/bun install && ~/.bun/bin/bun run dev
```

Сборка: `bun run build` → `app/dist` (статический сайт, можно на Vercel).

## Структура

- `content/items/*.json` — тренировочный банк (путь + тренировка по типу). Формат: `content/SCHEMA.md`.
- `content/theory/*.json` — карточки «Как решать» по слайдам преподавателя.
- `content/mocks/*.json` — полные прошлые варианты (TSA и др.) для режима пробника; в путь не попадают.
- `app/public/img/` — таблицы и рисунки к задачам.
- `materials/` — исходники с Google Drive и OCR (только локально, в git не входит).
- `scripts/verify_math/*.py` — независимый пересчёт ответов по математике (`uv run --with sympy python scripts/verify_math/<unit>.py`).
- `scripts/check_keys.py` — сверка ответов CT с официальными ключами (нужна локальная папка `materials/`).
- `content/private/` — лицензионные варианты Cambridge 9694, только локально, в git не входят.
- `scripts/validate.py` — проверка банка (запускать после любых правок контента).
- `scripts/ocr` — OCR скриншотов через macOS Vision (`scripts/ocr <папка> <out.json>`).

## Ответы

Скриншоты пришли без ключей: ответы и разборы написаны Claude. У каждого вопроса есть `confidence`; вопросы с `medium`/`low` в приложении помечены «Ответ на проверке у преподавателя». Найти их:

```bash
python3 -c "import json,glob;[print(i['id'],i['answer']) for f in glob.glob('content/**/*.json',recursive=True) for i in (json.load(open(f)) if 'items/' in f else json.load(open(f)).get('items',[]) if 'mocks/' in f else []) if i.get('confidence')!='high']"
```

## Прогресс

Пока хранится в `localStorage` браузера (`app/src/store.ts`), аккаунтов нет.
