// Writes the AIDLC evidence manifest: one JSON line per evidence file (screenshots, videos, traces, API logs),
// with the test case ID and SHA-256. Copied by: test_tools.py scripts --init WEB
import type { Reporter, TestCase, TestResult } from '@playwright/test/reporter';
import * as crypto from 'crypto';
import * as fs from 'fs';
import * as path from 'path';
import { tcId } from './aidlc';

const TYPES: Record<string, string> = { 'image/png': 'SCREENSHOT', 'video/webm': 'VIDEO', 'application/zip': 'NETWORK CAPTURE',
                                         'application/json': 'API REQUEST AND RESPONSE', 'text/plain': 'APPLICATION LOG', 'text/markdown': 'APPLICATION LOG' };

export default class AidlcReporter implements Reporter {
  private out: string;
  private dir: string;
  constructor(options: { outputFolder?: string } = {}) {
    this.dir = options.outputFolder ?? 'test-results/web';
    this.out = path.join(this.dir, 'evidence-manifest.jsonl');
  }
  onBegin() {
    fs.mkdirSync(path.join(this.dir, 'evidence'), { recursive: true });
    fs.writeFileSync(this.out, '');
  }
  onTestEnd(test: TestCase, result: TestResult) {
    const tc = tcId(test.title);
    const evDir = path.join(this.dir, 'evidence');
    result.attachments.forEach((a, i) => {
      const base = `${tc ?? 'unknown'}-r${result.retry}-${i}-${a.name}`.replace(/[^A-Za-z0-9._-]/g, '_');
      let final: string;
      if (a.path && fs.existsSync(a.path)) {
        final = path.join(evDir, base + path.extname(a.path));
        fs.copyFileSync(a.path, final);
      } else if (a.body) {
        const ext = a.contentType === 'image/png' ? '.png' : a.contentType === 'application/json' ? '.json' : '.txt';
        final = path.join(evDir, base + ext);
        fs.writeFileSync(final, a.body);
      } else {
        return;
      }
      const buf = fs.readFileSync(final);
      fs.appendFileSync(this.out, JSON.stringify({
        tc, test: test.title, type: TYPES[a.contentType] ?? 'OTHER', file: path.relative(process.cwd(), final).split(path.sep).join('/'),
        sha256: crypto.createHash('sha256').update(buf).digest('hex'), bytes: buf.length,
        status: result.status, retry: result.retry,
      }) + '\n');
    });
  }
}
