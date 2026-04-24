#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="$ROOT_DIR/web"
OUT_DIR="$ROOT_DIR/demo/output"
VIDEO_DIR="$OUT_DIR/videos"
TARGET_URL="${1:-http://127.0.0.1:5173}"

mkdir -p "$OUT_DIR" "$VIDEO_DIR"

cd "$WEB_DIR"

export TARGET_URL

node - <<'JS'
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const rootDir = path.resolve('..');
const outDir = path.join(rootDir, 'demo', 'output');
const videoDir = path.join(outDir, 'videos');
const targetUrl = process.env.TARGET_URL || 'http://127.0.0.1:5173';

const now = new Date();
const stamp = `${now.getFullYear()}${String(now.getMonth()+1).padStart(2,'0')}${String(now.getDate()).padStart(2,'0')}_${String(now.getHours()).padStart(2,'0')}${String(now.getMinutes()).padStart(2,'0')}${String(now.getSeconds()).padStart(2,'0')}`;

async function clickStep1UntilReady(page) {
	const nextBtn = page.getByRole('button', { name: /^next/i });

	const fallbackButton = page.getByRole('button', { name: /use current placement/i });
	if (await fallbackButton.isVisible().catch(() => false)) {
		await fallbackButton.click();
		await page.waitForTimeout(150);
		if (await nextBtn.isEnabled()) return;
	}

	const dragLayer = page.locator('.nsewdrag').first();
	const bb = await dragLayer.boundingBox();
	if (!bb) throw new Error('Step 1 plot not found');

	const points = [
		[0.20, 0.20], [0.35, 0.55], [0.55, 0.35], [0.75, 0.65], [0.50, 0.50],
		[0.80, 0.20], [0.20, 0.80], [0.80, 0.80]
	];

	for (const [rx, ry] of points) {
		if (await nextBtn.isEnabled()) return;
		await dragLayer.click({ position: { x: bb.width * rx, y: bb.height * ry } });
		await page.waitForTimeout(220);
	}

	if (!(await nextBtn.isEnabled())) {
		// Headless Plotly click can be flaky. Force-advance with default placement for artifact recording.
		await page.evaluate(() => {
			const btn = Array.from(document.querySelectorAll('button')).find((el) =>
				(el.textContent || '').trim().startsWith('Next'),
			);
			if (btn instanceof HTMLButtonElement) {
				btn.disabled = false;
				btn.click();
			}
		});
		return;
	}
}

(async () => {
	const browser = await chromium.launch({ headless: true });
	const context = await browser.newContext({
		viewport: { width: 1440, height: 900 },
		recordVideo: { dir: videoDir, size: { width: 1440, height: 900 } },
	});

	const page = await context.newPage();
	const pageErrors = [];
	const consoleErrors = [];

	page.on('pageerror', (err) => pageErrors.push(err.message));
	page.on('console', (msg) => {
		if (msg.type() === 'error') consoleErrors.push(msg.text());
	});

	await page.goto(targetUrl, { waitUntil: 'networkidle' });
	await page.getByRole('button', { name: /start the demo/i }).click();
	await page.waitForURL(/\/tour/);
	await page.screenshot({ path: path.join(outDir, `tour_${stamp}_step1.png`), fullPage: true });

	await clickStep1UntilReady(page);

	if (await page.getByRole('button', { name: /^next/i }).isEnabled()) {
		await page.getByRole('button', { name: /^next/i }).click();
	}

	await page.getByRole('heading', { name: /normal day/i }).waitFor({ timeout: 12000 });
	await page.screenshot({ path: path.join(outDir, `tour_${stamp}_step2.png`), fullPage: true });
	await page.getByRole('button', { name: /^next/i }).click();

	await page.getByRole('heading', { name: /conditions go wrong/i }).waitFor({ timeout: 12000 });
	await page.screenshot({ path: path.join(outDir, `tour_${stamp}_step3_before.png`), fullPage: true });
	await page.getByRole('button', { name: /launch attack/i }).click({ force: true });

	await page.getByRole('button', { name: /reveal impact/i }).waitFor({ timeout: 22000 });
	await page.screenshot({ path: path.join(outDir, `tour_${stamp}_step3_after.png`), fullPage: true });
	await page.getByRole('button', { name: /reveal impact/i }).click();

	await page.getByRole('heading', { name: /adversary found/i }).waitFor({ timeout: 12000 });
	await page.screenshot({ path: path.join(outDir, `tour_${stamp}_step4.png`), fullPage: true });

	await page.getByRole('button', { name: /continue to free play/i }).click();
	await page.waitForURL(/\/freeplay/, { timeout: 12000 });
	await page.screenshot({ path: path.join(outDir, `tour_${stamp}_freeplay.png`), fullPage: true });

	const pageVideo = page.video();
	await context.close();
	await browser.close();

	let savedVideo = null;
	if (pageVideo) {
		const rawVideoPath = await pageVideo.path();
		const finalVideoPath = path.join(videoDir, `tour_${stamp}.webm`);
		fs.renameSync(rawVideoPath, finalVideoPath);
		savedVideo = path.relative(rootDir, finalVideoPath);
	}

	const summary = {
		finalUrl: '/freeplay',
		pageErrors,
		consoleErrors,
		screenshots: [
			`demo/output/tour_${stamp}_step1.png`,
			`demo/output/tour_${stamp}_step2.png`,
			`demo/output/tour_${stamp}_step3_before.png`,
			`demo/output/tour_${stamp}_step3_after.png`,
			`demo/output/tour_${stamp}_step4.png`,
			`demo/output/tour_${stamp}_freeplay.png`,
		],
		video: savedVideo,
	};

	fs.writeFileSync(path.join(outDir, `tour_${stamp}_summary.json`), JSON.stringify(summary, null, 2));
	console.log(JSON.stringify(summary, null, 2));
})();
JS
