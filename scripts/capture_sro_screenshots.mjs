import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const sro11 = JSON.parse(await readFile(resolve(root, 'sro11/results/summary.json'), 'utf8'));
const sro12 = JSON.parse(await readFile(resolve(root, 'sro12/results/summary.json'), 'utf8'));
const esc = (value) => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

function pageShell(title, subtitle, content) {
  return `<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>${esc(title)}</title>
  <style>
    *{box-sizing:border-box}body{margin:0;background:#edf2f8;color:#17243b;font:17px/1.45 Inter,Arial,sans-serif}
    main{width:1500px;margin:0 auto;padding:54px 64px 60px}.hero{background:linear-gradient(120deg,#10284a,#245c8e);border-radius:24px;color:white;padding:34px 42px;margin-bottom:26px}
    h1{font-size:36px;margin:0 0 8px}h2{font-size:23px;margin:0 0 18px}.muted{opacity:.82;margin:0}
    .cards{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:22px 0}.card,.panel{background:white;border:1px solid #d9e2ed;border-radius:18px;padding:22px 26px;box-shadow:0 8px 24px #18304b0a}
    .label{font-size:14px;color:#65748b;text-transform:uppercase;letter-spacing:.08em}.value{font-size:27px;font-weight:700;margin-top:4px}
    .ok{color:#087443}.warn{color:#b54708}.panel{margin-top:22px}.panel h2{margin-bottom:14px}
    table{width:100%;border-collapse:collapse;background:white}th,td{text-align:left;padding:13px 14px;border-bottom:1px solid #e6ebf1}th{color:#54647a;font-size:14px;background:#f6f8fb}tr:last-child td{border-bottom:0}
    .tag{display:inline-block;border-radius:99px;padding:4px 10px;font-size:13px;font-weight:700;background:#e7f6ee;color:#087443}.bad{background:#fff0ed;color:#b42318}.chart-row{display:grid;grid-template-columns:90px 1fr;gap:14px;align-items:center;margin:13px 0}.bars{display:grid;gap:6px}.bar{height:21px;border-radius:5px;min-width:4px}.bar.before{background:#e97b67}.bar.after{background:#41a87c}.bar-label{display:flex;justify-content:space-between;font-size:13px;color:#5e6c81;margin:0 2px}.legend{display:flex;gap:18px;color:#64748b;font-size:14px;margin-bottom:12px}.dot{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px}.footer{margin-top:20px;color:#637187;font-size:14px}
  </style></head><body><main>${content}</main></body></html>`;
}

function performanceHtml(summary) {
  const fixed50 = summary.profiles.find((row) => row.variant === 'after' && row.users === 50);
  const before50 = summary.profiles.find((row) => row.variant === 'before' && row.users === 50);
  const rows = summary.profiles.map((row) => `<tr><td>${esc(row.variant)}</td><td>${row.users}</td><td>${row.requests}</td><td>${row.error_rate_percent}%</td><td>${row.average_ms}</td><td><b>${row.p95_ms}</b></td><td>${row.throughput_rps}</td></tr>`).join('');
  const maxP95 = Math.max(...summary.profiles.map((row) => row.p95_ms));
  const chart = [10, 50, 100, 200].map((users) => {
    const before = summary.profiles.find((row) => row.variant === 'before' && row.users === users);
    const after = summary.profiles.find((row) => row.variant === 'after' && row.users === users);
    const widthBefore = Math.max(1, Math.round(before.p95_ms / maxP95 * 100));
    const widthAfter = Math.max(1, Math.round(after.p95_ms / maxP95 * 100));
    return `<div class="chart-row"><b>${users} VU</b><div class="bars"><div class="bar-label"><span>before · ${before.p95_ms} ms</span></div><div class="bar before" style="width:${widthBefore}%"></div><div class="bar-label"><span>after · ${after.p95_ms} ms</span></div><div class="bar after" style="width:${widthAfter}%"></div></div></div>`;
  }).join('');
  const content = `<section class="hero"><h1>СРО 11 · Нагрузочное тестирование</h1><p class="muted">Локальный reverse proxy · Locust · 10 / 50 / 100 / 200 виртуальных пользователей</p></section>
    <section class="cards"><div class="card"><div class="label">Профиль приемки</div><div class="value">50 VU · ${esc(summary.target_profile_result)}</div></div>
    <div class="card"><div class="label">p95 на 50 VU</div><div class="value">${before50.p95_ms} → ${fixed50.p95_ms} мс</div></div>
    <div class="card"><div class="label">Ошибки исправленной версии</div><div class="value ok">${fixed50.error_rate_percent}%</div></div></section>
    <section class="panel"><h2>p95 до и после исправления</h2><div class="legend"><span><i class="dot" style="background:#e97b67"></i>ошибочный before</span><span><i class="dot" style="background:#41a87c"></i>исправленный after</span></div>${chart}</section>
    <section class="panel"><h2>Фактические результаты</h2><table><thead><tr><th>Вариант</th><th>VU</th><th>Запросы</th><th>Ошибки</th><th>Average, мс</th><th>p95, мс</th><th>RPS</th></tr></thead><tbody>${rows}</tbody></table></section>
    <p class="footer">6 секунд на профиль, только localhost. p95/RPS зависят от хоста; 100 и 200 VU — стресс-профили.</p>`;
  return pageShell('СРО 11 — результаты нагрузочного тестирования', 'Локальный тест reverse proxy', content);
}

function securityHtml(summary) {
  const zap = summary.zap_baseline;
  const checks = summary.checks.map((check) => `<tr><td><b>${esc(check.id)}</b></td><td>${esc(check.name)}</td><td><span class="tag bad">${esc(check.before)}</span></td><td><span class="tag">${esc(check.after)}</span></td><td><span class="tag">${check.pass ? 'PASS' : 'FAIL'}</span></td></tr>`).join('');
  const content = `<section class="hero"><h1>СРО 12 · Безопасность прокси</h1><p class="muted">OWASP ZAP · DAST / intercepting proxy · цель сканирования — исправленный local proxy</p></section>
    <section class="cards"><div class="card"><div class="label">Сравнительные проверки</div><div class="value">${summary.passed} / ${summary.checks.length} PASS</div></div>
    <div class="card"><div class="label">Ошибочный вариант</div><div class="value warn">SSRF · утечка headers · XFF</div></div>
    <div class="card"><div class="label">OWASP ZAP Baseline</div><div class="value ok">${zap ? `${zap.pass_rules} PASS · ${zap.fail_new} FAIL` : 'нет результата'}</div></div></section>
    <section class="panel"><h2>Результаты до и после исправления</h2><table><thead><tr><th>ID</th><th>Проверка</th><th>before</th><th>after</th><th>Результат</th></tr></thead><tbody>${checks}</tbody></table></section>
    <p class="footer">Синтетический backend в localhost Docker-сети. Тестовый секрет и Authorization значения вымышленные. ${zap ? `ZAP сообщил ${zap.warn_new} WARN-NEW и ${zap.alert_instances} alert instances.` : 'ZAP JSON еще не создан.'}</p>`;
  return pageShell('СРО 12 — результаты проверки безопасности', 'OWASP ZAP baseline и локальные checks', content);
}

const targets = [
  { name: 'sro11', html: performanceHtml(sro11), out: resolve(root, 'sro11/results') },
  { name: 'sro12', html: securityHtml(sro12), out: resolve(root, 'sro12/results') },
];

const browser = await chromium.launch({ headless: true });
try {
  for (const target of targets) {
    const screenshotDir = resolve(target.out, 'screenshots');
    await mkdir(screenshotDir, { recursive: true });
    await writeFile(resolve(target.out, 'report.html'), target.html, 'utf8');
    const page = await browser.newPage({ viewport: { width: 1600, height: 1200 }, deviceScaleFactor: 1 });
    await page.setContent(target.html, { waitUntil: 'domcontentloaded' });
    await page.screenshot({ path: resolve(screenshotDir, `${target.name}-report.png`), fullPage: true });
    await page.close();
    console.log(`Captured ${target.name}: ${resolve(screenshotDir, `${target.name}-report.png`)}`);
  }
} finally {
  await browser.close();
}

