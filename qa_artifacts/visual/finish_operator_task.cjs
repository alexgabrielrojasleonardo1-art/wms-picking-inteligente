const { chromium } = require("C:/Users/Alexg/AppData/Local/ms-playwright-go/1.57.0/package");
const password = process.env.WMS_QA_PASSWORD;
if (!password) throw new Error("Set WMS_QA_PASSWORD for the isolated QA user.");

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe" });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const apiErrors = [];
  const javascriptErrors = [];
  page.on("pageerror", (error) => javascriptErrors.push(error.message));
  page.on("response", (response) => {
    if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) apiErrors.push(`${response.status()} ${response.url()}`);
  });
  await page.goto("http://127.0.0.1:5174/acceso");
  await page.locator("#identificador").fill("qa_operario2");
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: /Iniciar sesion/i }).click();
  await page.waitForURL((url) => url.pathname === "/operario/tarea-actual", { timeout: 20000 });
  await page.getByText(/PED-VIS-/).first().waitFor({ timeout: 15000 });
  const start = page.getByRole("button", { name: "Iniciar recorrido" });
  if (await start.count()) await start.click();
  await page.locator('input[type="number"]').waitFor({ timeout: 15000 });
  const quantity = page.locator('input[type="number"]').first();
  const assigned = Number(await quantity.getAttribute("max"));
  const completar = process.env.WMS_QA_COMPLETE === "1";
  if (!completar) {
    await quantity.fill(String(Math.max(0, assigned - 1)));
    const note = page.locator('input[aria-label^="Observ"]').last();
    await note.waitFor({ timeout: 10000 });
    await note.fill("Prueba visual QA: una unidad no localizada.");
    await page.screenshot({ path: "qa_artifacts/visual/operario-discrepancia-form.png", fullPage: true });
  } else {
    await quantity.fill(String(assigned));
    await page.screenshot({ path: "qa_artifacts/visual/operario-confirmacion-completa-form.png", fullPage: true });
  }
  await page.getByRole("button", { name: "Confirmar" }).click();
  await page.waitForTimeout(1200);
  await page.screenshot({ path: "qa_artifacts/visual/operario-tarea-finalizada.png", fullPage: true });
  await page.locator('[href="/operario/mis-tareas"]').click();
  await page.waitForTimeout(500);
  await page.screenshot({ path: "qa_artifacts/visual/operario-historial.png", fullPage: true });
  console.log(JSON.stringify({ url: page.url(), heading: await page.locator("h1").allTextContents(), apiErrors, javascriptErrors }, null, 2));
  await browser.close();
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
