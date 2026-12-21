const { chromium } = require("C:/Users/Alexg/AppData/Local/ms-playwright-go/1.57.0/package");

const base = "http://127.0.0.1:5174";
const output = "qa_artifacts/visual";
const password = process.env.WMS_QA_PASSWORD;
if (!password) throw new Error("Set WMS_QA_PASSWORD for the isolated QA users.");

async function login(page, username) {
  await page.goto(`${base}/acceso`);
  await page.locator("#identificador").fill(username);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: /Iniciar sesion/i }).click();
  await page.waitForURL((url) => url.pathname !== "/acceso", { timeout: 15000 });
  await page.waitForTimeout(500);
}

async function appNavigate(page, path) {
  await page.evaluate((nextPath) => {
    history.pushState({}, "", nextPath);
    dispatchEvent(new PopStateEvent("popstate"));
  }, path);
  await page.waitForTimeout(700);
}

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  });
  const browserErrors = { javascript: [], network: [], api: [] };
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  context.on("page", (page) => {
    page.on("pageerror", (error) => browserErrors.javascript.push(error.message));
    page.on("requestfailed", (request) => browserErrors.network.push(`${request.method()} ${request.url()} ${request.failure()?.errorText}`));
    page.on("response", (response) => {
      if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) browserErrors.api.push(`${response.status()} ${response.url()}`);
    });
  });
  const admin = await context.newPage();
  await login(admin, "qa_admin");
  await admin.locator('[href="/ordenes"]').first().click();
  await admin.getByRole("button", { name: "Nueva orden" }).click();
  await admin.getByRole("button", { name: "Nuevo", exact: true }).click();
  const suffix = String(Date.now()).slice(-7);
  const clientCode = `CLI-VIS-${suffix}`;
  const orderNumber = `PED-VIS-${suffix}`;
  await admin.locator("#codigo-cliente").fill(clientCode);
  await admin.locator("#nombre-cliente").fill(`Cliente QA ${suffix}`);
  await admin.locator("#correo-cliente").fill(`qa-${suffix}@example.test`);
  await admin.getByRole("button", { name: "Guardar cliente" }).click();
  await admin.waitForTimeout(700);
  await admin.locator("#numero-orden").fill(orderNumber);
  const warehouse = await admin.locator("#almacen-orden option").nth(1).getAttribute("value");
  const productOptions = await admin.locator("#producto-orden option").allTextContents();
  const productIndex = productOptions.findIndex((text) => text.includes("ELE001"));
  if (!warehouse || productIndex < 1) throw new Error(`Fixture lacks selectable warehouse/product: ${JSON.stringify({ productOptions })}`);
  await admin.locator("#almacen-orden").selectOption(warehouse);
  const product = await admin.locator("#producto-orden option").nth(productIndex).getAttribute("value");
  await admin.locator("#producto-orden").selectOption(product);
  await admin.locator("#cantidad-orden").fill("2.000");
  await admin.locator("#fecha-requerida").fill(new Date(Date.now() + 86400000).toISOString().slice(0, 10));
  await admin.screenshot({ path: `${output}/admin-orden-form.png`, fullPage: true });
  await admin.getByRole("button", { name: "Guardar orden" }).click();
  await admin.getByText(orderNumber, { exact: true }).waitFor({ timeout: 10000 });
  await admin.screenshot({ path: `${output}/admin-orden-creada.png`, fullPage: true });

  await admin.locator('[href="/picking"]').first().click();
  const orderOption = admin.locator("#picking-orden option").filter({ hasText: orderNumber }).first();
  const orderValue = await orderOption.getAttribute("value");
  if (!orderValue) throw new Error(`New order is missing from planning: ${orderNumber}`);
  await admin.locator("#picking-orden").selectOption(orderValue);
  const operarioSelect = admin.locator("#picking-operario");
  const operatorOptions = await operarioSelect.locator("option").allTextContents();
  const qaOperator = operarioSelect.locator("option").nth(1);
  const operatorValue = await qaOperator.getAttribute("value");
  const assignedOperatorUsername = (await qaOperator.innerText()).match(/qa_operario\d+/)?.[0];
  if (!operatorValue || !assignedOperatorUsername) throw new Error(`No QA operator available: ${operatorOptions.join(" | ")}`);
  await operarioSelect.selectOption(operatorValue);
  await admin.screenshot({ path: `${output}/admin-picking-planificar.png`, fullPage: true });
  await admin.getByRole("button", { name: "Asignar picking" }).click();
  await admin.getByText(orderNumber, { exact: true }).waitFor({ timeout: 10000 });
  await admin.screenshot({ path: `${output}/admin-picking-asignado.png`, fullPage: true });

  const supervisorContext = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  supervisorContext.on("page", (page) => {
    page.on("pageerror", (error) => browserErrors.javascript.push(error.message));
    page.on("response", (response) => {
      if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) browserErrors.api.push(`${response.status()} ${response.url()}`);
    });
  });
  const supervisor = await supervisorContext.newPage();
  await login(supervisor, "qa_supervisor");
  const supervisorChecks = [];
  for (const [name, path] of [["ordenes", "/ordenes"], ["picking", "/picking"], ["indicadores", "/indicadores"], ["reportes", "/reportes"]]) {
    await appNavigate(supervisor, path);
    supervisorChecks.push({ name, path: new URL(supervisor.url()).pathname, heading: (await supervisor.locator("h1").allTextContents()).join(" | ") });
    await supervisor.screenshot({ path: `${output}/supervisor-${name}.png`, fullPage: true });
  }
  await appNavigate(supervisor, "/usuarios");
  const supervisorDenied = await supervisor.getByText(/Acceso denegado/i).count();
  await supervisor.screenshot({ path: `${output}/supervisor-usuarios-denegado.png`, fullPage: true });

  const operatorContext = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  operatorContext.on("page", (page) => {
    page.on("pageerror", (error) => browserErrors.javascript.push(error.message));
    page.on("response", (response) => {
      if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) browserErrors.api.push(`${response.status()} ${response.url()}`);
    });
  });
  const operator = await operatorContext.newPage();
  await login(operator, assignedOperatorUsername);
  await operator.waitForURL((url) => url.pathname === "/operario/tarea-actual", { timeout: 10000 });
  const taskHeading = await operator.locator("h1").first().innerText();
  await operator.screenshot({ path: `${output}/operario-tarea-asignada.png`, fullPage: true });
  if (await operator.getByRole("button", { name: "Iniciar recorrido" }).count()) {
    await operator.getByRole("button", { name: "Iniciar recorrido" }).click();
  }
  await operator.getByRole("button", { name: "Confirmar" }).waitFor({ timeout: 10000 });
  const quantity = operator.getByLabel(/Cantidad real/).first();
  const assigned = Number(await quantity.getAttribute("max"));
  await quantity.fill(String(Math.max(0, assigned - 1)));
  await operator.locator('input[aria-label^="Observ"]').last().fill("Prueba visual QA: una unidad no localizada.");
  await operator.screenshot({ path: `${output}/operario-discrepancia-form.png`, fullPage: true });
  await operator.getByRole("button", { name: "Confirmar" }).click();
  await operator.waitForTimeout(1000);
  await operator.screenshot({ path: `${output}/operario-tarea-finalizada.png`, fullPage: true });
  await appNavigate(operator, "/operario/mis-tareas");
  await operator.screenshot({ path: `${output}/operario-historial.png`, fullPage: true });

  await appNavigate(admin, "/reportes");
  await admin.waitForTimeout(500);
  await admin.screenshot({ path: `${output}/admin-reportes-final.png`, fullPage: true });
  console.log(JSON.stringify({ orderNumber, clientCode, operatorOptions, taskHeading, supervisorChecks, supervisorDenied, browserErrors }, null, 2));
  await browser.close();
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
