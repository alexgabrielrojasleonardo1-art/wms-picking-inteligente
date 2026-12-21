const { chromium } = require("C:/Users/Alexg/AppData/Local/ms-playwright-go/1.57.0/package");
const password = process.env.WMS_QA_PASSWORD;
if (!password) throw new Error("Set WMS_QA_PASSWORD for the isolated QA users.");
const base = "http://127.0.0.1:5174";

async function login(page, username) {
  await page.goto(`${base}/acceso`);
  await page.locator("#identificador").fill(username);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: /Iniciar sesion/i }).click();
  await page.waitForURL((url) => url.pathname !== "/acceso", { timeout: 20000 });
}

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe" });
  const supervisor = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const errors = [];
  supervisor.on("pageerror", (error) => errors.push(error.message));
  supervisor.on("response", (response) => {
    if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) errors.push(`${response.status()} ${response.url()}`);
  });
  await login(supervisor, "qa_supervisor");
  await supervisor.evaluate(() => { history.pushState({}, "", "/picking"); dispatchEvent(new PopStateEvent("popstate")); });
  await supervisor.locator("#picking-orden option").nth(1).waitFor({ state: "attached", timeout: 15000 });
  const orders = await supervisor.locator("#picking-orden option").allTextContents();
  const orderValue = await supervisor.locator("#picking-orden option").nth(1).getAttribute("value");
  const operator = supervisor.locator("#picking-operario option").filter({ hasText: "qa_operario2" }).first();
  const operatorValue = await operator.getAttribute("value");
  if (!orderValue || !operatorValue) throw new Error(`No pending order/free supervisor operator: ${JSON.stringify({ orders })}`);
  const selectedOrder = await supervisor.locator("#picking-orden option").nth(1).innerText();
  await supervisor.locator("#picking-orden").selectOption(orderValue);
  await supervisor.locator("#picking-operario").selectOption(operatorValue);
  await supervisor.screenshot({ path: "qa_artifacts/visual/supervisor-picking-planificar.png", fullPage: true });
  await supervisor.getByRole("button", { name: "Asignar picking" }).click();
  await supervisor.getByRole("status").filter({ hasText: "Ruta planificada" }).waitFor({ timeout: 15000 });
  await supervisor.screenshot({ path: "qa_artifacts/visual/supervisor-picking-asignado.png", fullPage: true });

  const operatorPage = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  operatorPage.on("pageerror", (error) => errors.push(error.message));
  operatorPage.on("response", (response) => {
    if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) errors.push(`${response.status()} ${response.url()}`);
  });
  await login(operatorPage, "qa_operario2");
  await operatorPage.waitForURL((url) => url.pathname === "/operario/tarea-actual", { timeout: 10000 });
  const startButton = operatorPage.getByRole("button", { name: "Iniciar recorrido" });
  if (await startButton.count()) await startButton.click();
  await operatorPage.locator('input[aria-label^="Cantidad"]').waitFor({ timeout: 15000 });
  await operatorPage.screenshot({ path: "qa_artifacts/visual/operario-ruta-segunda-tarea.png", fullPage: true });
  await operatorPage.getByRole("button", { name: "Confirmar" }).click();
  await operatorPage.waitForTimeout(1000);
  await operatorPage.screenshot({ path: "qa_artifacts/visual/operario-orden-completada.png", fullPage: true });
  console.log(JSON.stringify({ selectedOrder, operator: await operator.innerText(), errors }, null, 2));
  await browser.close();
})().catch((error) => { console.error(error); process.exit(1); });
