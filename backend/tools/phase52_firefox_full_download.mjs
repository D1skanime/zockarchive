/* Execute the existing Firefox standard-download UI against a disposable Phase 34 app. */
import fs from "node:fs/promises";
import process from "node:process";
import { firefox } from "playwright";

const baseUrl = process.env.PHASE52_BASE_URL ?? "http://127.0.0.1:3345";
const romId = process.env.PHASE52_ROM_ID;
const destination = process.env.PHASE52_FULL_ZIP;
const password = process.env.PHASE34_RUN_TOKEN;
const expectedBytes = Number(process.env.PHASE52_EXPECTED_ZIP_BYTES);
if (!romId || !destination || !password)
  throw new Error("missing isolated download inputs");
if (!Number.isSafeInteger(expectedBytes) || expectedBytes < 1) {
  throw new Error("missing expected ZIP size");
}

const downloadDirectory = "/phase34/evidence";

async function waitForCompletedFirefoxFile(before) {
  const deadline = Date.now() + 900_000;
  while (Date.now() < deadline) {
    const entries = await fs.readdir(downloadDirectory);
    for (const name of entries) {
      if (before.has(name)) continue;
      const candidate = `${downloadDirectory}/${name}`;
      const details = await fs.stat(candidate).catch(() => null);
      if (details?.isFile() && details.size === expectedBytes) return candidate;
    }
    await new Promise((resolve) => setTimeout(resolve, 2_000));
  }
  throw new Error("firefox_download_did_not_reach_expected_size");
}

const browser = await firefox.launch({
  headless: true,
  // This is the host-mounted evidence directory of the isolated harness.
  // Keeping Firefox's temporary download here avoids a second 4 GiB copy in
  // Docker's overlay while the app-owned cache remains available for serving.
  downloadsPath: downloadDirectory,
});
try {
  const page = await browser.newPage({
    acceptDownloads: true,
    viewport: { width: 1440, height: 900 },
  });
  await page.goto(`${baseUrl}/login`, { waitUntil: "networkidle" });
  await page.locator('input[name="username"]').fill("phase35-admin");
  await page.locator('input[name="password"]').fill(password);
  await page.getByRole("button", { name: "Login", exact: true }).click();
  await page.waitForURL((url) => !url.pathname.endsWith("/login"), {
    timeout: 30_000,
  });
  await page.goto(`${baseUrl}/rom/${romId}`, { waitUntil: "networkidle" });
  await page.screenshot({
    path: destination.replace(/\.zip$/, ".detail.png"),
    fullPage: true,
  });
  await page.getByRole("tab", { name: "Game downloads", exact: true }).click();
  await page.screenshot({
    path: destination.replace(/\.zip$/, ".downloads.png"),
    fullPage: true,
  });
  await page
    .getByRole("button", { name: "Download game", exact: true })
    .click();
  const start = page
    .locator('[role="dialog"] button')
    .filter({ hasText: /start/i })
    .last();
  await start.waitFor({ state: "visible", timeout: 30_000 });
  const existingFiles = new Set(await fs.readdir(downloadDirectory));
  const downloadPromise = page.waitForEvent("download", { timeout: 900_000 });
  await start.click();
  await page.waitForTimeout(1_000);
  await page.screenshot({
    path: destination.replace(/\.zip$/, ".after-start.png"),
    fullPage: true,
  });
  const download = await downloadPromise;
  const completedPath = await waitForCompletedFirefoxFile(existingFiles);
  await fs.rename(completedPath, destination);
  await page.screenshot({
    path: destination.replace(/\.zip$/, ".png"),
    fullPage: true,
  });
  await fs.writeFile(
    destination.replace(/\.zip$/, ".browser.json"),
    JSON.stringify(
      {
        browser: "Firefox",
        delivery: "standard UI download event",
        suggested_filename: download.suggestedFilename(),
      },
      null,
      2,
    ) + "\n",
  );
} finally {
  await browser.close();
}
