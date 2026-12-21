const { chromium } = require("C:/Users/Alexg/AppData/Local/ms-playwright-go/1.57.0/package");
const password = process.env.WMS_QA_PASSWORD;
if (!password) throw new Error("Set WMS_QA_PASSWORD.");

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe" });
  const results = [];
  for (const item of [
    { name: "supervisor-picking", username: "qa_supervisor", path: "/picking" },
    { name: "operario-tarea", username: "qa_operario1", path: "/operario/tarea-actual" },
  ]) {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("response", (response) => {
      if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) errors.push(`${response.status()} ${response.url()}`);
    });
    await page.goto("http://127.0.0.1:5174/acceso");
    await page.locator("#identificador").fill(item.username);
    await page.locator("#password").fill(password);
    await page.getByRole("button", { name: /Iniciar sesion/i }).click();
    await page.waitForURL((url) => url.pathname !== "/acceso", { timeout: 20000 });
    await page.evaluate((path) => { history.pushState({}, "", path); dispatchEvent(new PopStateEvent("popstate")); }, item.path);
    await page.waitForTimeout(1200);
    const width = await page.evaluate(() => ({ viewport: innerWidth, document: document.documentElement.scrollWidth, body: document.body.scrollWidth }));
    await page.screenshot({ path: `qa_artifacts/visual/${item.name}-mobile.png`, fullPage: true });
    results.push({ ...item, actualPath: new URL(page.url()).pathname, heading: await page.locator("h1").allTextContents(), width, errors });
    await page.close();
  }
  console.log(JSON.stringify(results, null, 2));
  await browser.close();
})().catch((error) => { console.error(error); process.exit(1); });
