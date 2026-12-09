import { createServer } from "node:http";
import { mkdirSync, readFileSync, existsSync } from "node:fs";
import { extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { tmpdir } from "node:os";
import { chromium } from "playwright";

const root = resolve(fileURLToPath(new URL("../..", import.meta.url)));
const outDir = process.env.SHOT_DIR || join(tmpdir(), "ovenbird-card-shots");
const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript" };

const server = createServer((request, response) => {
  const path = normalize(decodeURIComponent(new URL(request.url, "http://x").pathname));
  const file = join(root, path);
  if (!file.startsWith(root) || !existsSync(file)) {
    response.writeHead(404).end();
    return;
  }
  response.writeHead(200, { "content-type": types[extname(file)] || "text/plain" });
  response.end(readFileSync(file));
});
await new Promise((done) => server.listen(0, "127.0.0.1", done));
const base = `http://127.0.0.1:${server.address().port}/card/harness/index.html`;

mkdirSync(outDir, { recursive: true });
const { scenarios } = await import("./scenarios.js");
const browser = await chromium.launch();
try {
  for (const theme of ["light", "dark"]) {
    for (const width of [300, 500]) {
      const context = await browser.newContext({
        viewport: { width: Math.max(width + 40, 400), height: 900 },
        timezoneId: "UTC",
        reducedMotion: "reduce",
      });
      const page = await context.newPage();
      await page.clock.setFixedTime(new Date("2026-12-09T12:00:00Z"));
      page.on("pageerror", (error) => console.error("page error:", error.message));
      page.on(
        "console",
        (message) => message.type() === "error" && console.error("console:", message.text()),
      );
      for (const scenario of scenarios) {
        await page.goto(`${base}?scenario=${scenario.id}&width=${width}&theme=${theme}`);
        await page.waitForSelector("body[data-ready]");
        await page
          .locator(".cell")
          .screenshot({ path: join(outDir, `${scenario.id}-${width}-${theme}.png`) });
        const overflow = await page.evaluate((id) => {
          const card = document.getElementById(`card-${id}`);
          const inner = card.shadowRoot.querySelector(".card");
          return inner.scrollWidth > inner.clientWidth + 1
            ? `overflow ${inner.scrollWidth} > ${inner.clientWidth}`
            : "";
        }, scenario.id);
        if (overflow) console.error(`${scenario.id} ${width} ${theme}: ${overflow}`);
      }
      await context.close();
    }
  }
} finally {
  await browser.close();
  server.close();
}
console.log(`screenshots in ${outDir}`);
