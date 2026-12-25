# Инструменты для видео «What is this called?»

Скрипты для ежедневной задачи: фото Pexels → озвучка Kokoro → рендер MP4 (1080×1920, 30 fps, H.264 SDR, AAC 48 кГц).
Все скрипты принимают первым аргументом рабочую папку `WORK` (вне репозитория, например scratchpad).

## Порядок работы

```bash
T=tools                    # путь к этой папке
W=/path/to/work            # рабочая папка
bash $T/setup.sh $W        # шрифты, модель Kokoro, пакеты (повторный запуск ничего не перекачивает)
```

1. **Фото.** Найти через WebSearch (allowed_domains pexels.com), скачать в `$W/photos/dl/<слово>_<номер>.jpg`:
   `curl -s -o $W/photos/dl/<слово>_<номер>.jpg "https://images.pexels.com/photos/<номер>/pexels-photo-<номер>.jpeg?auto=compress&cs=tinysrgb&w=1200"`
   Проверить кандидатов глазами: `python3 $T/contact_sheet.py $W $W/work/cands.jpg $W/photos/dl/*.jpg`
2. **Кроп.** Записать `crops.json` (`{"имя": [cx, cy, side]}`, пример — `examples/crops.json`), затем
   `python3 $T/crop.py $W crops.json` → `$W/photos/sq/`. Снова контакт-лист по `photos/sq/*.jpg`.
3. **Озвучка.** `words.json` (пример — `examples/words.json`; ключ `q` — вопрос «What is this called?»).
   Если фонемизация неверная, задать `{"text": ..., "phonemes": ...}`.
   `python3 $T/tts.py $W words.json` — печатает фонемы для сверки с МФА.
4. **Проверка хвостов.** `python3 $T/tail_check.py $W <ключи слов на m/n/l/r/b/d/g>` (как читать — в шапке скрипта).
5. **Обработка звука.** `python3 $T/proc_audio.py $W words.json --stop <слова на b/d/g с хвостом через запятую>`
6. **Конфиг видео** (пример — `examples/video_spices.json`): `topic`, `out` (`<WORK>/out/<имя>.mp4`) и `cards`:
   `word`, `ipa`, `photo` (имя в `photos/sq` без .jpg), `audio` (ключ из words.json).
7. **Превью:** `python3 $T/render.py $W video.json preview` → `<имя>_frames.jpg` и 2 крупных кадра; номер карточки для крупного кадра — поле `detail`.
8. **Рендер:** `python3 $T/render.py $W video.json` (~1 мин на видео из 10 карточек).

Карточка — 6 с: вопрос голосом (0,2 с), фото с «прыжком» (0,12 с), таймер 3-2-1 с бипами 440/440/880 Гц (1,5–4,5 с),
слово с пружинкой (4,55 с) и голосом (4,65 с), МФА (4,8 с); размытие 0,2 с на стыках карточек.
Первое фото видно с самого первого кадра (без «прыжка») — так оно становится обложкой рилса.
Последняя карточка: вместо названия — надпись и голос «Write in the comments» (ключ `cta` в words.json), без МФА;
в подписи к посту последнее слово не раскрывать (❓). Отключить — `"last_cta": ""` в конфиге видео.

**Видео-карточки (тест 24.12.2026).** Вместо `photo` у карточки можно задать `"video": "<имя>"` — квадратный клип
`<WORK>/clips/<имя>.mp4` 600×600, 30 fps, ~6 с (`ffmpeg -ss <старт> -i src.mp4 -t 6.2 -an -vf crop=S:S:X:Y,scale=600:600,fps=30`);
клип играет с начала карточки и зацикливается. Текст вопроса — `"question"`, ключ его озвучки — `"q_audio"` (по умолчанию `q`).
Клипы Pexels качаются с videos.pexels.com: `https://videos.pexels.com/video-files/<id>/<id>-hd_1280_720_25fps.mp4`
(размер и fps в имени подбираются перебором HEAD-запросов).

## Видео с глаголами «What am I doing?» (с 25.12.2026)

Живой клип Pexels 920×690 → фраза с пропуском («I am ___ the bread.») → таймер → слово в пропуске, крупно и в МФА, голос читает всю фразу.
8 карточек по 7 с = 56 с; на последней пропуск не раскрывается («Write in the comments»). Рабочие примеры: `examples/video_verbs.json`,
`clips_verbs.json`, `words_verbs.json` (ключ вопроса — `qv`, ключи слов — вся фраза целиком).

1. `python3 $T/get_clip.py $W dl washing=9462917 cutting=9020660 …` — находит ссылку по номеру видео, качает в `$W/clips/src/`, печатает путь к листу кадров.
2. `clips.json` (старт, центр, крупность) → `python3 $T/get_clip.py $W cut clips.json` → `$W/clips/<имя>.mp4`. Параметры — в шапке скрипта.
3. `tts.py`, `proc_audio.py`, `render.py … preview`, `render.py …` — как обычно (рендер ~40 с).

Необратимые действия (разбить яйцо, налить) не должны проигрываться назад: если клип короче 7,2 с, замедлить (`speed` 0.8–0.95), а не полагаться на «туда-обратно».
