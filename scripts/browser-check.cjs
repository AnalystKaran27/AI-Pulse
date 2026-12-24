// Clicks through the main flow in a real browser. Needs Playwright, which is not a
// project dependency. Start the app first with an empty data folder, then run:
//   node scripts/browser-check.cjs http://127.0.0.1:8765 [screenshot-folder]
const assert = require("node:assert/strict");
const { chromium } = require("playwright");

const [url = "http://127.0.0.1:8765", shots] = process.argv.slice(2);

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1360, height: 860 }, deviceScaleFactor: 2 });
  page.setDefaultTimeout(10_000);
  const problems = [];
  page.on("pageerror", (e) => problems.push(String(e)));
  page.on("console", (m) => m.type() === "error" && problems.push(m.text()));
  const shot = (name) => shots && page.screenshot({ path: `${shots}/${name}.png` });

  await page.goto(url);
  await page.getByText("Press the button to see what's new").waitFor();
  await page.waitForTimeout(500);
  await shot("1-first-open");

  // Start with the keyboard only, then reload halfway: the run must carry on.
  await page.getByRole("button", { name: "Catch me up" }).focus();
  await page.keyboard.press("Enter");
  await page.getByText(/[3-6] of 8/).waitFor();
  await shot("2-catching-up");
  await page.reload();
  await page.getByText("Checking your sources…").waitFor();

  await page.getByText("Busy day: 25 new stories, 5 worth your time.").waitFor();
  await page.getByText("Couldn't reach GitHub today. Everything else is up to date.").waitFor();
  assert.equal(await page.getByRole("article").count(), 5);
  await page.waitForTimeout(1200);
  await shot("3-brief");

  const card = page.getByRole("button", { name: /Larkspur Labs releases/ });
  await card.focus();
  await page.keyboard.press("Enter");
  assert.equal(await card.getAttribute("aria-expanded"), "true");
  await page.getByText("What people are saying").waitFor();
  await page.waitForTimeout(500);
  await shot("4-card-open");

  await page.getByRole("button", { name: "Light theme" }).click();
  await page.getByRole("button", { name: "Dark theme" }).waitFor();
  await page.waitForTimeout(500);
  await page.reload();
  assert.equal(await page.locator("html").getAttribute("data-theme"), "light");
  await page.getByRole("article").first().waitFor();
  await page.waitForTimeout(1000);
  await shot("5-light");

  await page.getByRole("button", { name: "Catch me up" }).click();
  await page.getByText("Nothing new since last time").waitFor();
  assert.equal(await page.getByRole("article").count(), 5);

  for (const width of [320, 390, 768, 1024]) {
    await page.setViewportSize({ width, height: 800 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    assert.ok(overflow <= 0, `page scrolls sideways at ${width}px`);
    if (width === 390) await shot("6-phone");
  }

  await page.getByRole("button", { name: /start over/ }).click();
  await page.getByText("Press the button to see what's new").waitFor();
  assert.equal(await page.getByRole("article").count(), 0);

  assert.deepEqual(problems, []);
  await browser.close();
  console.log("Browser check passed");
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
