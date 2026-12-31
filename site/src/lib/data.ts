// Everything on the site comes from the allowlisted export (scripts/export.py).
import raw from '../../../runs/exports/site-data.json';

export const data: any = raw;
export const SYSTEM_ORDER = ['chatgpt', 'claude', 'google'] as const;
export const CAT_ORDER = ['cal', 'enr', 'svc', 'ops', 'gov', 'edge', 'addr'] as const;

/** Plain topic names for parents. */
export const TOPIC: Record<string, string> = {
  cal: 'Calendar', enr: 'Enrolling', svc: 'Special services', ops: 'Buses, food, and closings',
  gov: 'Contacts', edge: 'Broad questions', addr: 'School assignment',
};

/** Internal link that respects the /dps-retrievability base path. */
export const url = (path = '') => `${import.meta.env.BASE_URL.replace(/\/$/, '')}/${path.replace(/^\//, '')}`;

export const longDate = (iso: string) =>
  new Date(`${iso}T12:00:00`).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' });

export const sysName = (id: string) => data.systems[id]?.name ?? id;

/** Plain labels. */
export const LABEL: Record<string, string> = {
  correct: 'Right', 'partly correct': 'Partly right', wrong: 'Wrong', 'no answer': 'No answer',
};

export const questions: any[] = [...data.questions].sort(
  (a, b) => CAT_ORDER.indexOf(a.category) - CAT_ORDER.indexOf(b.category) || a.id.localeCompare(b.id),
);
export const mainQuestions = questions.filter((q) => q.category !== 'addr');
export const addressQuestions = questions.filter((q) => q.category === 'addr');

/** All answers for a question in a fixed order: ChatGPT runs, Claude runs, Google. */
export const answersOf = (q: any) =>
  SYSTEM_ORDER.flatMap((s) => (q.answers[s] ?? []).map((a: any) => ({ ...a, system: s })));

export const tally = (rows: any[]) => {
  const t: Record<string, number> = { n: rows.length, correct: 0, 'partly correct': 0, wrong: 0, 'no answer': 0 };
  for (const r of rows) t[r.correctness] += 1;
  return t;
};

/** "5 right · 1 partly right · 1 wrong" */
export const countLine = (t: Record<string, number>) =>
  (['correct', 'partly correct', 'wrong', 'no answer'] as const)
    .filter((k) => t[k] > 0)
    .map((k) => `${t[k]} ${LABEL[k].toLowerCase()}`)
    .join(' · ');

/** How a question did, for sorting and the one-line verdict. */
export const verdict = (q: any) => {
  if (q.unverifiable) return { level: 3, text: 'DPS hadn’t published an answer to check against.' };
  const t = tally(answersOf(q));
  if (t.wrong > 0) return { level: 0, text: `${t.wrong === 1 ? 'One answer was' : `${t.wrong} answers were`} wrong.` };
  if (t['partly correct'] > 0) return { level: 1, text: 'Some answers left something out.' };
  return { level: 2, text: 'Every answer was right.' };
};

/** Where the official answer page ranked. */
export const rankText = (s: any, kind: 'google' | 'dps') => {
  if (!s) return kind === 'dps' ? 'DPS search: not run' : 'Google: not run';
  const name = kind === 'dps' ? 'DPS site search' : 'Google';
  if (s.key_page_rank) return `${name}: #${s.key_page_rank}`;
  return kind === 'dps' ? `${name}: not in top ${s.results_found ?? 50}` : `${name}: not on page 1`;
};

/** Address questions are addr-01-<park>-<level>. */
export const parkOf = (id: string) => id.replace(/^addr-01-/, '').replace(/-(elementary|middle|high)$/, '');
export const levelOf = (id: string) => (id.match(/-(elementary|middle|high)$/) ?? [, ''])[1];
export const parkName = (slug: string) =>
  slug.split('-').map((w) => (w === 'on' || w === 'the' ? w : w[0].toUpperCase() + w.slice(1))).join(' ');

export const domainOf = (u: string) => {
  try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return ''; }
};
export const shortUrl = (u: string) => {
  try { const x = new URL(u); return x.hostname.replace(/^www\./, '') + x.pathname.replace(/\/$/, ''); } catch { return u; }
};

/** Questions a diagnosis record covers (records use addr-01 for all address questions). */
export const recordQuestions = (r: any) =>
  (r.questions ?? []).flatMap((id: string) => (id === 'addr-01' ? addressQuestions.map((q) => q.id) : [id]));
export const qById = (id: string) => questions.find((q) => q.id === id);

/** "1st try", "2nd try", "3rd try" */
export const tryName = (n: number | string) => `${({ 1: '1st', 2: '2nd', 3: '3rd' } as any)[Number(n)] ?? n} try`;

/** Scorer notes use "r1"-style shorthand; say "1st try" instead. */
export const plainNote = (t: string) =>
  (t ?? '').replace(/\br([1-3])(?:\s*(?:and|-)\s*r?([1-3]))?\b/g, (_m, a, b) => (b ? `${tryName(a).replace(' try', '')} and ${tryName(b)}` : tryName(a)));

/** One sentence under every set of squares. */
