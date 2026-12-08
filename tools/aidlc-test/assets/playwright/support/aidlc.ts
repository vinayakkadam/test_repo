// AIDLC testing helpers for Playwright Test. Copied by: test_tools.py scripts --init WEB
// - tcId(title): the test case ID in a test title
// - loadDataSet(tdId): the SR's data set (JSON or CSV) with ${ENV_VAR} secrets resolved
// - test: Playwright's test with an `aidlc` fixture: aidlc.step(n, title, fn) and aidlc.api (logged API calls)
// Evidence follows tests/e2e/aidlc.config.json; aidlc-reporter.ts writes the evidence manifest.
import { test as base, expect, APIRequestContext, APIResponse, Page, TestInfo } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

export function repoRoot(): string {
  if (process.env.AIDLC_ROOT) return process.env.AIDLC_ROOT;
  let d = process.cwd();
  while (d !== path.dirname(d)) {
    if (fs.existsSync(path.join(d, 'docs', 'test'))) return d;
    d = path.dirname(d);
  }
  throw new Error('AIDLC: repository root not found (no docs/test above the current folder); set AIDLC_ROOT');
}

export type Policy = 'ALWAYS' | 'ON FAILURE' | 'NEVER';
export interface AidlcConfig {
  evidence: { screenshot: Policy; video: Policy; api: Policy; log: Policy; network: Policy };
  dataDir: string;
  resultsDir: string;
  maskKeys: string[];
}

export function config(): AidlcConfig {
  const f = path.join(repoRoot(), 'tests', 'e2e', 'aidlc.config.json');
  if (!fs.existsSync(f)) throw new Error(`AIDLC: ${f} not found; run: test_tools.py scripts --sync-config`);
  return JSON.parse(fs.readFileSync(f, 'utf-8'));
}

const TC = /[A-Z][A-Z0-9]*[-_]SR[-_]\d{2}[-_]\d{3}[-_]TC\d{2,}/;
export function tcId(title: string): string | null {
  const m = title.match(TC);
  return m ? m[0].replace(/_/g, '-') : null;
}

function resolveSecrets(v: unknown): unknown {
  if (typeof v === 'string') {
    return v.replace(/\$\{([A-Z0-9_]+)\}/g, (_, name) => {
      const val = process.env[name];
      if (val === undefined) throw new Error(`AIDLC: secret environment variable ${name} is not set`);
      return val;
    });
  }
  if (Array.isArray(v)) return v.map(resolveSecrets);
  if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, resolveSecrets(x)]));
  return v;
}

export interface DataSet {
  id: string;
  description?: string;
  records: Record<string, Record<string, unknown>[]>;
  inputs: { name: string; values: Record<string, unknown>; expect: 'VALID' | 'INVALID' }[];
  secrets?: string[];
}

export function loadDataSet(tdId: string): DataSet {
  const sr = tdId.replace(/-TD\d{2}$/, '');
  const dir = path.join(repoRoot(), config().dataDir, sr);
  const json = path.join(dir, `${tdId}.json`);
  const csv = path.join(dir, `${tdId}.csv`);
  if (fs.existsSync(json)) return resolveSecrets(JSON.parse(fs.readFileSync(json, 'utf-8'))) as DataSet;
  if (fs.existsSync(csv)) {
    const [head, ...lines] = fs.readFileSync(csv, 'utf-8').trim().split(/\r?\n/);
    const cols = head.split(',');
    const inputs = lines.map(l => {
      const cells = l.split(',');
      const values: Record<string, unknown> = {};
      cols.forEach((c, i) => {
        if (c !== 'name' && c !== 'expect') values[c] = cells[i] === '' ? null : isNaN(Number(cells[i])) ? cells[i] : Number(cells[i]);
      });
      return { name: cells[cols.indexOf('name')], expect: cells[cols.indexOf('expect')] as 'VALID' | 'INVALID', values };
    });
    return { id: tdId, records: {}, inputs };
  }
  throw new Error(`AIDLC: data set ${tdId} not found in ${dir}`);
}

function mask(obj: unknown, keys: string[]): unknown {
  if (Array.isArray(obj)) return obj.map(x => mask(x, keys));
  if (obj && typeof obj === 'object') {
    return Object.fromEntries(Object.entries(obj).map(([k, v]) =>
      [k, keys.some(m => k.toLowerCase().includes(m)) ? '***' : mask(v, keys)]));
  }
  return obj;
}

type Method = 'get' | 'post' | 'put' | 'patch' | 'delete';

export class Aidlc {
  private apiLog: unknown[] = [];
  constructor(private page: Page | undefined, private request: APIRequestContext, private info: TestInfo,
              private cfg: AidlcConfig) {
    if (!tcId(info.title)) throw new Error(`AIDLC: test title "${info.title}" must contain its test case ID`);
  }

  /** One step of the test case: "Step n: title". Screenshot after the step when the policy is ALWAYS. */
  async step(n: number, title: string, fn: () => Promise<void>): Promise<void> {
    await base.step(`Step ${n}: ${title}`, async () => {
      await fn();
      if (this.page && this.cfg.evidence.screenshot === 'ALWAYS') {
        await this.info.attach(`screenshot-step-${n}`, { body: await this.page.screenshot(), contentType: 'image/png' });
      }
    });
  }

  /** Logged API call. The request/response log is evidence per the policy (secrets masked). */
  async api(method: Method, url: string, options: { data?: unknown; headers?: Record<string, string> } = {}): Promise<APIResponse> {
    const res = await this.request[method](url, options);
    let body: unknown;
    try { body = await res.json(); } catch { body = await res.text(); }
    this.apiLog.push(mask({ method: method.toUpperCase(), url, requestHeaders: options.headers ?? {}, requestBody: options.data ?? null,
                            status: res.status(), responseBody: body }, this.cfg.maskKeys));
    return res;
  }

  async finish(): Promise<void> {
    const failed = this.info.status !== this.info.expectedStatus;
    const p = this.cfg.evidence.api;
    if (this.apiLog.length && (p === 'ALWAYS' || (p === 'ON FAILURE' && failed))) {
      await this.info.attach('api-log', { body: JSON.stringify(this.apiLog, null, 2), contentType: 'application/json' });
    }
  }
}

export const test = base.extend<{ aidlc: Aidlc }>({
  aidlc: async ({ page, request }, use, testInfo) => {
    const a = new Aidlc(page, request, testInfo, config());
    await use(a);
    await a.finish();
  },
});
export { expect };
