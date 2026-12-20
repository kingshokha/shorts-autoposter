# Дашборд v2 (Astryx)

Исходники `../dashboard-v2.html`: React + дизайн-система Astryx, тема neutral.
Данные те же, что у `dashboard.html`: `analytics/data.json` и `analytics/history.json`.

Пересобрать:

```bash
cd dashboard-v2
npm ci
npx vite build && cp dist/index.html ../dashboard-v2.html
```
