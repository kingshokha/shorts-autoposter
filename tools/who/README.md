# «Who is …?» — мультвикторина про 5 персонажей

Ролик 1080×1920, ~60 с: сцена с 5 героями → «Who is <слово>?» → прожектор перебирает героев → наезд камеры → карточка
(простое слово → сложное слово → значение → пример с подсветкой по словам) → все с подписями → финал «Which … are you?».
Всё рисуется кодом (SVG → слои → сборка), озвучка Kokoro af_heart, звуки синтезируются. Внешних картинок нет.

```bash
export W=/path/to/work                                  # рабочая папка вне репозитория
bash tools/who/setup.sh $W                              # шрифты, модель голоса, пакеты
python3 tools/who/levels.py $W word1 word2 …            # уровни CEFR из открытых списков (Oxford 5000, CEFR-J, Octanove)
python3 tools/who/build.py $W $W/episode.py art         # слои + озвучка + лист из 20 кадров $W/<slug>/preview.jpg (~50 с)
python3 tools/who/build.py $W $W/episode.py look        # только картинка заново (после правки внешности/поз)
python3 tools/who/build.py $W $W/episode.py still 6.3 12  # отдельные кадры крупно -> $W/<slug>/s_<сек>.jpg
python3 tools/who/build.py $W $W/episode.py render      # готовый $W/<slug>/<slug>.mp4 (~4 мин, таймаут команды 600000)
```

Образец серии — `episodes/plane.py` (скопируй и поменяй). Файл серии — один словарь `EP`.

## EP
`slug` (латиницей), `title` («5 neighbors in every building»), `noun` (мн. ч.), `one` (ед. ч., для «Which … are you?»), `your` (для «5 words for …», по умолчанию «your <noun>»; коротко!),
`room` (см. rooms.py), `end` (индексы 3 героев на финале: левый, правый, центр), `src` (подпись источника уровней), `sprites` (свои частицы {имя: svg}), `phonemes` ({слово: фонемы}, если голос читает неверно), `rounds` — 5 героев.

Герой: `w` слово, `lv` уровень, `easy` [(уровень, простое слово)…1–2], `m` значение (до ~38 знаков — одна строка), `s` пример (одно-два коротких предложения, до ~45 знаков строка),
`slot` — BL BC BR (задний ряд) FL FR (передний), каждый один раз; `look`, `base`, `A` (до ответа — слабая эмоция), `B` (ответ — яркая), `alt` (сек B, сек A) — чередовать позы, `sfx`.
Вопрос по умолчанию «Who is <w>?»; для «feels …» задай `q` и `who`.

**look:** `skin` light fair tan olive brown dark deep; `hair` (стиль, цвет): messy tufts short buzz spiky bald bald_clean bun bob long ponytail pigtails curly afro hijab;
`outfit` (вид, цвет[, цвет2[, галстук]]): shirt shirt_tie polo sweater tshirt striped turtleneck hoodie cardigan blazer suit jacket dress tank overalls uniform; `fem=1`, `shape` oval round long square, `build` 0.9–1.15,
`beard` (stubble moustache full goatee, цвет), `glasses` (round big small sun, цвет), `pants`, `shoes`, `skirt` (цвет),
`extra`: freckles wrinkles earrings studs pearls necklace bowtie scarf badge apron backpack cap beanie party chef headband headphones bow — строкой или (имя, цвет).

**A/B:** `expr`: neutral happy joy proud sad crying angry furious grumpy scared petrified shocked surprised sleepy asleep bored smug shy nervous confused disgusted queasy sick love excited curious sneaky silly determined pain relaxed eating talking singing suspicious hungry
(можно точечно: `eyes`, `brows`, `mouth`, `look=(-1..1,-1..1)`, `fx=['tears','sweat','bags','redface','green','blush']` — детали лица);
`arms` одна или (левая, правая): rest down hip cheek ear up_open up_fist head chin clasp hold show near mouth cover heart wave point_up point_side point_self shrug hug armrest behind none; целиком: crossed, asleep (спит на столе, только base desk/table/counter);
`hold` (левая вещь, правая): phone coffee mug book letter paper magnifier fork knife burger pizza sandwich icecream popcorn money coins wallet gift balloon flowers mic trophy tissue bag shopping suitcase umbrella camera remote newspaper pillow teddy ball dumbbell clipboard cake — имя, (имя, цвет[, текст]) или свой svg;
`tilt` наклон головы, `legs` stand trip jump wide walk, `props` svg на столе, `top` svg поверх всего;
`fxs`: zzz hearts broken music steam smoke fire bubbles question dots confetti money snacks crumbs leaves petals snow sheets books anger sparkle huh exclaim idea lightning dizzy flies sweatdrops tearsplash rain coffee ring blah haha dust — имя или (имя, dict(x=,y=,sp=,n=,s=)); частицей может быть любая вещь: ('burst',dict(sp=['phone'],n=8));
`anim`: sway still nod sleep tremble shake bounce jump sob chat chew wobble trip dance lean laugh (сам подбирается по expr).

**base:** desk table counter stand seat armchair — имя или (имя, dict(c=, top=, front=, cloth=, chair=)). **sfx:** ключи SFX в sfx.py, имя или [(имя, сдвиг)].
**room:** kind indoor/outdoor/plane; стены, окна, view city hills night sea sky, пол, ковёр, лампы, back (credenza bookcase plant sofa counter lockers fridge piano treadmill rack shelves; на улице tree bench fence umbrella house), decor (poster clock frame shelf board sign bunting tv), extra — свой svg. Параметры — в шапке rooms.py.
Посмотреть всё сразу: `WHO_WORK=$W python3 tools/who/sheet.py faces|arms|items|outfits`.

Чего нет в наборе — дорисуй прямо в файле серии функциями из lib.py (`S` фигура с тенью, `L` линия, `crv` плавный контур, `tube` труба, `el` эллипс, `rr` прямоугольник, `G` сдвиг/поворот); своя поза целиком — `A=dict(layers=lambda:[('static',svg),('body',svg),('head',svg,None,(450,430)),('front',svg)])`.

## Проверка preview.jpg
Первый кадр — обложка (все глаза открыты, всё видно). Поза A и поза B заметно разные и сразу читаются; предмет в руке не закрывает лицо; карточка не налезает на лицо; значение и пример без ошибок; герои отличаются причёской, цветом одежды, полом и цветом кожи.
Персонажи только свои, придуманные: никаких героев мультфильмов, брендов, реальных людей.
