// Playwright config for AIDLC web tests. Copied by: test_tools.py scripts --init WEB
// Evidence settings come from tests/e2e/aidlc.config.json (the baselined test strategy).
import { defineConfig } from '@playwright/test';
import * as path from 'path';
import { config, repoRoot } from './support/aidlc';

const ev = config().evidence;
const out = path.join(repoRoot(), 'test-results', 'web');
const pick = (p: string, always: string, onFail: string) => (p === 'ALWAYS' ? always : p === 'ON FAILURE' ? onFail : 'off');

export default defineConfig({
  testDir: '.',
  testMatch: '**/*.spec.ts',
  retries: 1,                       // one retry tells a flaky failure from a real one (Part 7 reads both attempts)
  reporter: [
    ['junit', { outputFile: path.join(out, 'junit.xml') }],
    ['./support/aidlc-reporter.ts', { outputFolder: out }],
    ['list'],
  ],
  outputDir: path.join(out, 'artifacts'),
  use: {
    baseURL: process.env.AIDLC_BASE_URL,                       // the test environment from TEST-STRATEGY section 5
    screenshot: pick(ev.screenshot, 'on', 'only-on-failure') as 'on' | 'only-on-failure' | 'off',
    video: pick(ev.video, 'on', 'retain-on-failure') as 'on' | 'retain-on-failure' | 'off',
    trace: pick(ev.network, 'on', 'retain-on-failure') as 'on' | 'retain-on-failure' | 'off',
    channel: process.env.AIDLC_BROWSER_CHANNEL,                  // e.g. "chrome" to use an installed browser
  },
});
