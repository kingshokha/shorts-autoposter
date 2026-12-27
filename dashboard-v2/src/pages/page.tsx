'use client';

import {useCallback, useEffect, useMemo, useState} from 'react';
import {VStack, HStack, Layout, LayoutContent} from '@astryxdesign/core/Layout';
import {Text, Heading} from '@astryxdesign/core/Text';
import {Card} from '@astryxdesign/core/Card';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {Banner} from '@astryxdesign/core/Banner';
import {Grid} from '@astryxdesign/core/Grid';
import {Divider} from '@astryxdesign/core/Divider';
import {Link} from '@astryxdesign/core/Link';
import {Icon} from '@astryxdesign/core/Icon';
import {ProgressBar} from '@astryxdesign/core/ProgressBar';
import {EmptyState} from '@astryxdesign/core/EmptyState';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {Table, proportional, pixel, useTableSortable} from '@astryxdesign/core/Table';
import type {TableColumn} from '@astryxdesign/core/Table';
import {useToast} from '@astryxdesign/core/Toast';
import {VisuallyHidden} from '@astryxdesign/core/VisuallyHidden';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import {ArrowPathIcon as RefreshIcon, KeyIcon} from '@heroicons/react/24/outline';
import {StopIcon} from '@heroicons/react/24/solid';

// ============= DATA TYPES =============

type NetKey = 'instagram' | 'facebook' | 'threads';
interface Post {
  views?: number | null;
  likes?: number | null;
  comments?: number | null;
  url?: string;
}
interface Network {
  error?: string;
  notes?: string[];
  account: {
    username?: string;
    followers?: number | null;
    posts?: number;
    url?: string;
    last_28d?: Record<string, number>;
    daily_reach?: [string, number][];
  };
  posts: Post[];
}
interface Video {
  slug: string;
  time: string;
  title: string;
  views: number;
  likes: number;
  nets: Partial<Record<NetKey, Post>>;
}
interface Data {
  updated: string;
  networks: Record<NetKey, Network>;
  videos: Video[];
}
type HistPoint = {date: string} & Partial<Record<NetKey, {followers?: number | null}>>;

const NETS: {key: NetKey; name: string; color: string; profile: string}[] = [
  {key: 'instagram', name: 'Instagram', color: 'var(--color-data-categorical-blue)', profile: 'https://www.instagram.com/machovee_eng/'},
  {key: 'facebook', name: 'Facebook', color: 'var(--color-data-categorical-orange)', profile: ''},
  {key: 'threads', name: 'Threads', color: 'var(--color-data-categorical-teal)', profile: 'https://www.threads.com/@machovee_eng'},
];

// ============= HELPERS =============

const fmt = (n?: number | null) =>
  n == null
    ? '—'
    : n >= 1e6
      ? `${(n / 1e6).toFixed(1).replace('.0', '')} млн`
      : n >= 1e4
        ? `${(n / 1e3).toFixed(1).replace('.0', '')} тыс`
        : Math.round(n).toLocaleString('ru-RU');
const sum = <T,>(a: T[], f: (x: T) => number | null | undefined) => a.reduce((s, x) => s + (f(x) || 0), 0);
const shortDate = (s: string) => new Date(s).toLocaleDateString('ru-RU', {day: 'numeric', month: 'short'});
const cleanTitle = (t: string) =>
  (t || '')
    .replace(/^[\p{Extended_Pictographic}\p{Emoji_Component}\s]+/u, '')
    .replace(/^What is this called\?\s*[—–-]?\s*/i, '') || t;

// ============= GITHUB (кнопка «Обновить») =============

const REPO = 'kingshokha/shorts-autoposter';
const WF = 'analytics.yml';
class TokenError extends Error {
  status: number;
  constructor(status: number) {
    super('token');
    this.status = status;
  }
}
async function gh<T>(path: string, opts: RequestInit = {}, raw = false): Promise<T> {
  const r = await fetch(`https://api.github.com/repos/${REPO}/${path}`, {
    ...opts,
    cache: 'no-store',
    headers: {
      Authorization: `Bearer ${localStorage.ghToken}`,
      'X-GitHub-Api-Version': '2022-11-28',
      Accept: raw ? 'application/vnd.github.raw+json' : 'application/vnd.github+json',
    },
  });
  if ([401, 403, 404].includes(r.status)) throw new TokenError(r.status);
  if (!r.ok) throw new Error(`GitHub ${r.status}`);
  return (r.status === 204 ? null : await r.json()) as T;
}
const repoData = () =>
  Promise.all([
    gh<Data>('contents/analytics/data.json?ref=main', {}, true),
    gh<HistPoint[]>('contents/analytics/history.json?ref=main', {}, true).catch(() => []),
  ]);
const sleep = (ms: number) => new Promise(r => setTimeout(r, ms));

// ============= CHART PARTS =============

const axisTick = {fontSize: 'var(--font-size-sm, 12px)', fill: 'var(--color-text-secondary)'};

function LegendItem({color, label}: {color: string; label: string}) {
  return (
    <HStack gap={2} vAlign="center">
      <Icon icon={StopIcon} size="xsm" style={{color}} />
      <Text type="supporting" color="secondary">
        {label}
      </Text>
    </HStack>
  );
}

function ChartTooltip({
  active,
  payload,
  title,
  showTotal,
}: {
  active?: boolean;
  payload?: Array<{name: string; value: number; color: string; payload: Record<string, unknown>}>;
  title: (p: Record<string, unknown>) => string;
  showTotal?: boolean;
}) {
  if (!active || !payload?.length) return null;
  const total = payload.reduce((s, e) => s + (e.value || 0), 0);
  return (
    <Card padding={3} elevation="med">
      <VStack gap={1}>
        <Text type="supporting" weight="semibold" maxLines={2}>
          {title(payload[0].payload)}
        </Text>
        {payload.map(e => (
          <HStack key={e.name} gap={4} hAlign="between" vAlign="center">
            <HStack gap={2} vAlign="center">
              <Icon icon={StopIcon} size="xsm" style={{color: e.color}} />
              <Text type="supporting" color="secondary">
                {e.name}
              </Text>
            </HStack>
            <Text type="supporting" hasTabularNumbers>
              {fmt(e.value)}
            </Text>
          </HStack>
        ))}
        {showTotal && payload.length > 1 && (
          <HStack gap={4} hAlign="between">
            <Text type="supporting" weight="semibold">
              Всего
            </Text>
            <Text type="supporting" weight="semibold" hasTabularNumbers>
              {fmt(total)}
            </Text>
          </HStack>
        )}
      </VStack>
    </Card>
  );
}

function ViewsChart({videos, range}: {videos: Video[]; range: number}) {
  const used = NETS.filter(n => videos.some(v => v.nets[n.key]?.views != null));
  const rows = (range ? videos.slice(-range) : videos).map(v => ({
    label: `${shortDate(v.time)} · ${cleanTitle(v.title)}`,
    date: shortDate(v.time),
    ...Object.fromEntries(used.map(n => [n.key, v.nets[n.key]?.views ?? 0])),
  }));
  if (!rows.length || !used.length)
    return <EmptyState title="Пока нет роликов со статистикой просмотров" isCompact />;
  return (
    <VStack gap={3}>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={rows} margin={{top: 5, right: 10, left: 0, bottom: 5}} barCategoryGap="20%">
          <CartesianGrid horizontal vertical={false} stroke="var(--color-border)" />
          <XAxis dataKey="date" tick={axisTick} axisLine={false} tickLine={false} minTickGap={24} />
          <YAxis tick={axisTick} axisLine={false} tickLine={false} width={68} tickFormatter={fmt} />
          <Tooltip
            content={<ChartTooltip title={p => String(p.label)} showTotal />}
            cursor={{fill: 'var(--color-background-muted)'}}
          />
          {used.map((n, i) => (
            <Bar
              key={n.key}
              dataKey={n.key}
              name={n.name}
              stackId="v"
              fill={n.color}
              stroke="var(--color-background-card)"
              strokeWidth={i ? 1 : 0}
              radius={i === used.length - 1 ? [4, 4, 0, 0] : 0}
              isAnimationActive={false}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
      <HStack gap={6} vAlign="center" wrap="wrap">
        {used.map(n => (
          <LegendItem key={n.key} color={n.color} label={n.name} />
        ))}
      </HStack>
    </VStack>
  );
}

function ReachChart({points}: {points: [string, number][]}) {
  if (points.length < 2) return <EmptyState title="Instagram пока не отдал охват по дням" isCompact />;
  const rows = points.map(([d, v]) => ({date: shortDate(d), reach: v}));
  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={rows} margin={{top: 5, right: 10, left: 0, bottom: 5}}>
        <CartesianGrid horizontal vertical={false} stroke="var(--color-border)" />
        <XAxis dataKey="date" tick={axisTick} axisLine={false} tickLine={false} minTickGap={32} />
        <YAxis tick={axisTick} axisLine={false} tickLine={false} width={68} tickFormatter={fmt} />
        <Tooltip
          content={<ChartTooltip title={p => String(p.date)} />}
          cursor={{stroke: 'var(--color-border-emphasized)'}}
        />
        <Area
          type="linear"
          dataKey="reach"
          name="Охват"
          stroke="var(--color-data-categorical-blue)"
          strokeWidth={2}
          fill="var(--color-data-categorical-blue)"
          fillOpacity={0.12}
          isAnimationActive={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}

function FollowersChart({hist, data}: {hist: HistPoint[]; data: Data}) {
  const used = NETS.filter(n => hist.some(h => h[n.key]?.followers != null));
  if (hist.length < 2 || !used.length) {
    const now = NETS.filter(n => data.networks[n.key]?.account?.followers != null)
      .map(n => `${n.name} ${fmt(data.networks[n.key].account.followers)}`)
      .join(' · ');
    return (
      <EmptyState
        title="График появится, когда накопится два дня данных"
        description={now ? `Сейчас: ${now}` : undefined}
        isCompact
      />
    );
  }
  const rows = hist.map(h => ({
    date: shortDate(h.date),
    ...Object.fromEntries(used.map(n => [n.key, h[n.key]?.followers ?? null])),
  }));
  return (
    <VStack gap={3}>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={rows} margin={{top: 5, right: 10, left: 0, bottom: 5}}>
          <CartesianGrid horizontal vertical={false} stroke="var(--color-border)" />
          <XAxis dataKey="date" tick={axisTick} axisLine={false} tickLine={false} minTickGap={32} />
          <YAxis tick={axisTick} axisLine={false} tickLine={false} width={68} tickFormatter={fmt} />
          <Tooltip
            content={<ChartTooltip title={p => String(p.date)} />}
            cursor={{stroke: 'var(--color-border-emphasized)'}}
          />
          {used.map(n => (
            <Line
              key={n.key}
              type="linear"
              dataKey={n.key}
              name={n.name}
              stroke={n.color}
              strokeWidth={2}
              dot={false}
              connectNulls
              isAnimationActive={false}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
      <HStack gap={6} vAlign="center" wrap="wrap">
        {used.map(n => (
          <LegendItem key={n.key} color={n.color} label={n.name} />
        ))}
      </HStack>
    </VStack>
  );
}

// ============= CARDS =============

function MetricCard({label, value, detail}: {label: string; value: string; detail: string}) {
  return (
    <Card>
      <VStack gap={2}>
        <Heading level={4} accessibilityLevel={3}>
          {label}
        </Heading>
        <Heading level={2} accessibilityLevel={4}>
          {value}
        </Heading>
        <Text type="supporting" color="secondary">
          {detail}
        </Text>
      </VStack>
    </Card>
  );
}

function Stat({label, value}: {label: string; value: number | null | undefined}) {
  return (
    <VStack gap={0.5}>
      <Text type="supporting" color="secondary">
        {label}
      </Text>
      <Text type="large" weight="semibold" hasTabularNumbers>
        {fmt(value)}
      </Text>
    </VStack>
  );
}

function NetworkCard({net, data}: {net: (typeof NETS)[number]; data?: Network}) {
  const d = data ?? {account: {}, posts: []};
  const a = d.account ?? {};
  const posts = d.posts ?? [];
  const withViews = posts.filter(p => p.views != null);
  const views = sum(posts, p => p.views);
  const status = d.error
    ? {label: d.error === 'не настроен' ? 'Не подключён' : 'Ошибка', variant: 'error' as const}
    : d.notes?.length
      ? {label: 'Частично', variant: 'warning' as const}
      : {label: 'Работает', variant: 'success' as const};
  const href = a.url || net.profile;
  return (
    <Card>
      <VStack gap={4}>
        <HStack gap={2} vAlign="center" hAlign="between">
          <HStack gap={2} vAlign="center">
            <Icon icon={StopIcon} size="sm" style={{color: net.color}} />
            <VStack gap={0}>
              <Heading level={4} accessibilityLevel={3}>
                {net.name}
              </Heading>
              {a.username &&
                (href ? (
                  <Link href={href} type="supporting" isExternalLink>
                    {a.username}
                  </Link>
                ) : (
                  <Text type="supporting" color="secondary">
                    {a.username}
                  </Text>
                ))}
            </VStack>
          </HStack>
          <Badge label={status.label} variant={status.variant} />
        </HStack>
        <Grid columns={2} gap={4}>
          <Stat label="Подписчики" value={a.followers} />
          <Stat label="Публикаций" value={a.posts ?? posts.length} />
          <Stat label="Просмотры роликов" value={withViews.length ? views : null} />
          <Stat label="В среднем на ролик" value={withViews.length ? views / withViews.length : null} />
          {a.last_28d?.views != null && <Stat label="Просмотры за 28 дней" value={a.last_28d.views} />}
          {a.last_28d?.reach != null && <Stat label="Охват за 28 дней" value={a.last_28d.reach} />}
        </Grid>
        {Boolean(d.error || d.notes?.length) && (
          <Text type="supporting" color="secondary">
            {d.error ?? d.notes?.join('; ')}
          </Text>
        )}
      </VStack>
    </Card>
  );
}

// ============= TABLE =============

interface Row extends Record<string, unknown> {
  id: string;
  time: string;
  title: string;
  instagram: number;
  facebook: number;
  threads: number;
  views: number;
  likes: number;
  video: Video;
}

function VideosTable({videos}: {videos: Video[]}) {
  const [sort, setSort] = useState<Array<{sortKey: string; direction: 'ascending' | 'descending'}>>([
    {sortKey: 'time', direction: 'descending'},
  ]);
  const sortPlugin = useTableSortable<Row>({sort, onSortChange: setSort});
  const maxViews = Math.max(1, ...videos.map(v => v.views));
  const rows = useMemo(() => {
    const r: Row[] = videos.map(v => ({
      id: `${v.time}-${v.slug}`,
      time: v.time,
      title: cleanTitle(v.title),
      instagram: v.nets.instagram?.views ?? -1,
      facebook: v.nets.facebook?.views ?? -1,
      threads: v.nets.threads?.views ?? -1,
      views: v.views,
      likes: v.likes,
      video: v,
    }));
    const s = sort[0];
    if (!s) return r;
    const dir = s.direction === 'ascending' ? 1 : -1;
    return r.slice().sort((a, b) => {
      const x = a[s.sortKey] as number | string, y = b[s.sortKey] as number | string;
      return (x > y ? 1 : x < y ? -1 : 0) * dir;
    });
  }, [videos, sort]);

  const netCell = (key: NetKey) => (r: Row) => {
    const p = r.video.nets[key];
    if (!p) return <Text color="disabled">—</Text>;
    return p.url ? (
      <Link href={p.url} isExternalLink>
        {fmt(p.views)}
      </Link>
    ) : (
      <Text hasTabularNumbers>{fmt(p.views)}</Text>
    );
  };

  const columns: TableColumn<Row>[] = [
    {key: 'time', header: 'Дата', width: pixel(96), sortable: true, renderCell: r => shortDate(r.time)},
    {key: 'title', header: 'Видео', width: proportional(2), sortable: true},
    ...NETS.map(n => ({
      key: n.key,
      header: n.name,
      width: pixel(112),
      align: 'end' as const,
      sortable: true,
      renderCell: netCell(n.key),
    })),
    {
      key: 'views',
      header: 'Всего просмотров',
      width: proportional(1),
      sortable: true,
      renderCell: r => (
        <VStack gap={1}>
          <ProgressBar value={r.views} max={maxViews} label={`${r.title}: просмотры`} isLabelHidden />
          <Text type="supporting" hasTabularNumbers>
            {fmt(r.views)}
          </Text>
        </VStack>
      ),
    },
    {
      key: 'likes',
      header: 'Лайки',
      width: pixel(88),
      align: 'end',
      sortable: true,
      renderCell: r => <Text hasTabularNumbers>{fmt(r.likes)}</Text>,
    },
  ];

  return (
    <Table<Row>
      data={rows}
      columns={columns}
      idKey="id"
      density="compact"
      dividers="rows"
      hasHover
      plugins={{sort: sortPlugin}}
      emptyState={<EmptyState title="Нет данных" isCompact />}
    />
  );
}

// ============= MAIN COMPONENT =============

export default function Dashboard() {
  const showToast = useToast();
  const [data, setData] = useState<Data | null>(null);
  const [hist, setHist] = useState<HistPoint[]>([]);
  const [failed, setFailed] = useState(false);
  const [range, setRange] = useState('30');
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState('');
  const [tokenOpen, setTokenOpen] = useState(false);
  const [token, setToken] = useState('');

  useEffect(() => {
    const load = () => {
    const bust = `?t=${Date.now()}`;
    Promise.all([
      fetch(`analytics/data.json${bust}`).then(r => {
        if (!r.ok) throw new Error(String(r.status));
        return r.json() as Promise<Data>;
      }),
      fetch(`analytics/history.json${bust}`)
        .then(r => (r.ok ? (r.json() as Promise<HistPoint[]>) : []))
        .catch(() => []),
    ])
      .then(async ([d, h]) => {
        // с ключом GitHub берём файлы прямо из репозитория, без задержки GitHub Pages
        if (localStorage.ghToken) {
          try {
            const [fd, fh] = await repoData();
            if (fd.updated > d.updated) [d, h] = [fd, fh];
          } catch {
            /* остаёмся на данных с сайта */
          }
        }
        setData(d);
        setHist(h);
      })
      .catch(() => setFailed(f => f || true));
    };
    load();
    // открытая страница сама подтягивает свежие данные раз в 10 минут
    const id = setInterval(load, 10 * 60e3);
    return () => clearInterval(id);
  }, []);

  const refresh = useCallback(async () => {
    setBusy(true);
    try {
      setProgress('Запускаю сбор…');
      const started = new Date(Date.now() - 5000).toISOString();
      await gh(`actions/workflows/${WF}/dispatches`, {method: 'POST', body: JSON.stringify({ref: 'main'})});
      const t0 = Date.now();
      let run: {status: string; conclusion: string | null} | undefined;
      while (Date.now() - t0 < 6 * 60e3) {
        await sleep(5000);
        const runs = await gh<{workflow_runs: {status: string; conclusion: string | null}[]}>(
          `actions/workflows/${WF}/runs?event=workflow_dispatch&per_page=5&created=${encodeURIComponent('>=' + started)}`,
        );
        run = runs.workflow_runs[0];
        const sec = Math.round((Date.now() - t0) / 1000);
        if (!run) setProgress(`Ждём запуска… ${sec} с`);
        else if (run.status !== 'completed') setProgress(`Собираю данные из API… ${sec} с`);
        else break;
      }
      if (!run || run.status !== 'completed') throw new Error('Сбор идёт дольше обычного, обновите страницу позже');
      if (run.conclusion !== 'success') throw new Error('Сбор завершился с ошибкой, подробности на GitHub');
      setProgress('Загружаю свежие данные…');
      const [d, h] = await repoData();
      setData(d);
      setHist(h);
      showToast({body: `Данные обновлены: ${d.updated}`, uniqueID: 'refresh'});
    } catch (e) {
      if (e instanceof TokenError) {
        delete localStorage.ghToken;
        showToast({
          body: e.status === 401 ? 'Ключ GitHub не подошёл' : 'У ключа нет прав на Actions этого репозитория',
          uniqueID: 'refresh',
        });
        setTokenOpen(true);
      } else {
        showToast({body: e instanceof Error ? e.message : 'Не удалось обновить', uniqueID: 'refresh'});
      }
    } finally {
      setBusy(false);
      setProgress('');
    }
  }, [showToast]);

  const onRefresh = () => (localStorage.ghToken ? refresh() : setTokenOpen(true));
  const saveToken = () => {
    if (!token.trim()) return;
    localStorage.ghToken = token.trim();
    setToken('');
    setTokenOpen(false);
    refresh();
  };

  const header = (
    <HStack hAlign="between" vAlign="center" wrap="wrap" gap={4}>
      <VStack gap={1}>
        <Heading level={1}>Аналитика соцсетей</Heading>
        <Text type="supporting" color="secondary">
          {data
            ? `machovee_eng · обновлено ${data.updated} по Душанбе`
            : failed
              ? 'Данных пока нет: сбор ещё не запускался'
              : 'Загрузка…'}
        </Text>
      </VStack>
      <HStack gap={3} vAlign="center">
        {progress && (
          <Text type="supporting" color="secondary">
            {progress}
          </Text>
        )}
        <Button
          label="Обновить"
          variant="primary"
          size="md"
          isLoading={busy}
          icon={<Icon icon={RefreshIcon} size="sm" />}
          onClick={onRefresh}
        />
      </HStack>
    </HStack>
  );

  const content = data ? <DashboardBody data={data} hist={hist} range={range} setRange={setRange} /> : null;

  return (
    <Layout
      height="fill"
      content={
        <LayoutContent role="main" padding={6}>
          <VisuallyHidden as="h1">Аналитика соцсетей</VisuallyHidden>
          <VStack gap={6}>
            {header}
            {content}
            <Divider />
            <HStack gap={4} hAlign="between" wrap="wrap">
              <Text type="supporting" color="secondary">
                Данные собирает analytics.py через официальные API Meta каждый час и по кнопке «Обновить».
              </Text>
              <Link
                href="#"
                type="supporting"
                onClick={e => {
                  e.preventDefault();
                  delete localStorage.ghToken;
                  showToast({body: 'Ключ GitHub удалён из этого браузера', uniqueID: 'forget'});
                }}>
                Забыть ключ GitHub
              </Link>
            </HStack>
          </VStack>
          <Dialog isOpen={tokenOpen} onOpenChange={setTokenOpen} width={520} purpose="form" padding={6}>
            <VStack gap={4}>
              <DialogHeader
                title="Ключ GitHub для кнопки «Обновить»"
                subtitle="Кнопка запускает сбор статистики в GitHub Actions. Ключ хранится только в этом браузере и уходит только в GitHub."
                onOpenChange={setTokenOpen}
              />
              <VStack gap={2}>
                <Text type="body">
                  1. Откройте{' '}
                  <Link href="https://github.com/settings/personal-access-tokens/new" isExternalLink>
                    создание ключа
                  </Link>{' '}
                  (Fine-grained token).
                </Text>
                <Text type="body">2. Repository access → Only select repositories → shorts-autoposter.</Text>
                <Text type="body">3. Repository permissions: Actions — Read and write, Contents — Read-only.</Text>
                <Text type="body">4. Нажмите Generate token и вставьте его ниже.</Text>
              </VStack>
              <TextInput
                label="Ключ GitHub"
                type="password"
                value={token}
                onChange={setToken}
                onEnter={saveToken}
                placeholder="github_pat_…"
                startIcon={<Icon icon={KeyIcon} size="sm" />}
                autoComplete="off"
              />
              <HStack gap={3} hAlign="between" vAlign="center" wrap="wrap">
                <Link href={`https://github.com/${REPO}/actions/workflows/${WF}`} type="supporting" isExternalLink>
                  или запустить вручную на GitHub
                </Link>
                <HStack gap={2}>
                  <Button label="Отмена" variant="secondary" onClick={() => setTokenOpen(false)} />
                  <Button label="Сохранить и обновить" variant="primary" isDisabled={!token.trim()} onClick={saveToken} />
                </HStack>
              </HStack>
            </VStack>
          </Dialog>
        </LayoutContent>
      }
    />
  );
}

function DashboardBody({
  data,
  hist,
  range,
  setRange,
}: {
  data: Data;
  hist: HistPoint[];
  range: string;
  setRange: (v: string) => void;
}) {
  const n = data.networks;
  const v = data.videos;
  const fol = NETS.map(x => n[x.key]?.account?.followers);
  const views = NETS.map(x => sum(n[x.key]?.posts ?? [], p => p.views));
  const likes = NETS.map(x => sum(n[x.key]?.posts ?? [], p => p.likes));
  const last7 = v.filter(x => Date.now() - new Date(x.time).getTime() < 7 * 864e5);
  const split = (arr: (number | null | undefined)[]) =>
    NETS.map((x, i) => (arr[i] == null ? '' : `${x.name} ${fmt(arr[i])}`))
      .filter(Boolean)
      .join(' · ');
  const problems = NETS.filter(x => n[x.key]?.error && n[x.key].error !== 'не настроен');

  return (
    <VStack gap={6}>
      {problems.length > 0 && (
        <Banner
          status="warning"
          title={`Не удалось собрать данные: ${problems.map(x => x.name).join(', ')}`}
          description={problems.map(x => n[x.key].error).join('; ')}
        />
      )}

      <Grid columns={{minWidth: 320, max: 2, repeat: 'fit'}} gap={4}>
        <Grid columns={{minWidth: 220, max: 2, repeat: 'fit'}} gap={4}>
          <MetricCard label="Подписчики" value={fmt(sum(fol, x => x))} detail={split(fol)} />
          <MetricCard label="Просмотры роликов" value={fmt(sum(views, x => x))} detail={split(views)} />
        </Grid>
        <Grid columns={{minWidth: 220, max: 2, repeat: 'fit'}} gap={4}>
          <MetricCard label="Лайки" value={fmt(sum(likes, x => x))} detail={split(likes)} />
          <MetricCard
            label="В среднем на ролик"
            value={fmt(v.length ? sum(v, x => x.views) / v.length : null)}
            detail={`${v.length} видео · за 7 дней ${last7.length}, ${fmt(sum(last7, x => x.views))} просмотров`}
          />
        </Grid>
      </Grid>

      <VStack gap={6}>
        <HStack hAlign="between" vAlign="center" wrap="wrap" gap={4}>
          <VStack gap={1}>
            <Heading level={3} accessibilityLevel={2}>
              Просмотры по роликам
            </Heading>
            <Text type="supporting" color="secondary">
              Каждый столбец — одно видео, просмотры во всех сетях сложены
            </Text>
          </VStack>
          <SegmentedControl value={range} onChange={setRange} label="Сколько роликов показать" size="sm">
            <SegmentedControlItem value="14" label="14" />
            <SegmentedControlItem value="30" label="30" />
            <SegmentedControlItem value="0" label="Все" />
          </SegmentedControl>
        </HStack>
        <ViewsChart videos={v} range={Number(range)} />
      </VStack>

      <Divider />

      <Heading level={3} accessibilityLevel={2}>
        Площадки
      </Heading>
      <Grid columns={{minWidth: 280, max: 3, repeat: 'fit'}} gap={4}>
        {NETS.map(x => (
          <NetworkCard key={x.key} net={x} data={n[x.key]} />
        ))}
      </Grid>

      <Grid columns={{minWidth: 320, max: 2, repeat: 'fit'}} gap={4}>
        <Card>
          <VStack gap={4}>
            <VStack gap={1}>
              <Heading level={4} accessibilityLevel={3}>
                Охват Instagram по дням
              </Heading>
              <Text type="supporting" color="secondary">
                Сколько разных людей увидели аккаунт, последние 30 дней
              </Text>
            </VStack>
            <ReachChart points={n.instagram?.account?.daily_reach ?? []} />
          </VStack>
        </Card>
        <Card>
          <VStack gap={4}>
            <VStack gap={1}>
              <Heading level={4} accessibilityLevel={3}>
                Подписчики
              </Heading>
              <Text type="supporting" color="secondary">
                Одна точка в день, копится с момента запуска сбора
              </Text>
            </VStack>
            <FollowersChart hist={hist} data={data} />
          </VStack>
        </Card>
      </Grid>

      <Divider />

      <Card>
        <HStack hAlign="between" vAlign="center" paddingBlockEnd={6}>
          <Heading level={4} accessibilityLevel={3}>
            Все ролики
          </Heading>
          <Text type="supporting" color="secondary">
            Нажмите на заголовок столбца, чтобы отсортировать
          </Text>
        </HStack>
        <VideosTable videos={v} />
      </Card>
    </VStack>
  );
}
