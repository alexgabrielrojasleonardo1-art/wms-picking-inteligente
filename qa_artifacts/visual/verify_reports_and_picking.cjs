const { chromium } = require("C:/Users/Alexg/AppData/Local/ms-playwright-go/1.57.0/package");
const password = process.env.WMS_QA_PASSWORD;
if (!password) throw new Error("Set WMS_QA_PASSWORD for the isolated QA user.");

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe" });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
  const errors = { javascript: [], api: [] };
  page.on("pageerror", (error) => errors.javascript.push(error.message));
  page.on("response", (response) => {
    if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) errors.api.push(`${response.status()} ${response.url()}`);
  });
  await page.goto("http://127.0.0.1:5174/acceso");
  await page.locator("#identificador").fill("qa_admin");
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: /Iniciar sesion/i }).click();
  await page.waitForURL((url) => url.pathname === "/", { timeout: 15000 });
  await page.evaluate(() => { history.pushState({}, "", "/picking"); dispatchEvent(new PopStateEvent("popstate")); });
  await page.waitForTimeout(900);
  await page.screenshot({ path: "qa_artifacts/visual/admin-picking-final.png", fullPage: true });
  const pickingText = await page.locator("body").innerText();

  await page.evaluate(() => { history.pushState({}, "", "/reportes"); dispatchEvent(new PopStateEvent("popstate")); });
  await page.waitForTimeout(900);
  const taskText = await page.locator("body").innerText();
  await page.screenshot({ path: "qa_artifacts/visual/admin-reportes-tareas.png", fullPage: true });
  await page.getByRole("button", { name: "Discrepancias de picking" }).click();
  await page.waitForTimeout(700);
  const discrepancyText = await page.locator("body").innerText();
  await page.screenshot({ path: "qa_artifacts/visual/admin-reportes-discrepancias.png", fullPage: true });
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Exportar CSV" }).click();
  const download = await downloadPromise;
  await download.saveAs("qa_artifacts/visual/reporte-discrepancias.csv");
  console.log(JSON.stringify({ pickingShowsTasks: pickingText.includes("PED-VIS-"), taskReportShowsOrders: taskText.includes("PED-VIS-"), discrepancyShowsObservation: discrepancyText.includes("Prueba visual QA: una unidad no localizada."), csvFilename: download.suggestedFilename(), errors }, null, 2));
  await browser.close();
})().catch((error) => { console.error(error); process.exit(1); });
