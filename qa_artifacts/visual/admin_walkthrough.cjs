const { chromium } = require("C:/Users/Alexg/AppData/Local/ms-playwright-go/1.57.0/package");

const base = "http://127.0.0.1:5174";
const outDir = "qa_artifacts/visual";
const password = process.env.WMS_QA_PASSWORD;
if (!password) throw new Error("Set WMS_QA_PASSWORD for the isolated QA user.");

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const javascriptErrors = [];
  const networkErrors = [];
  const apiErrors = [];
  page.on("pageerror", (error) => javascriptErrors.push(error.message));
  page.on("requestfailed", (request) => {
    networkErrors.push(`${request.method()} ${request.url()} ${request.failure()?.errorText}`);
  });
  page.on("response", (response) => {
    if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) {
      apiErrors.push(`${response.status()} ${response.url()}`);
    }
  });

  await page.goto(`${base}/acceso`);
  await page.locator("#identificador").fill("qa_admin");
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: /Iniciar sesion/i }).click();
  await page.waitForURL((url) => url.pathname === "/", { timeout: 15000 });
  await page.waitForTimeout(700);

  const routes = [
    ["dashboard", "/"],
    ["usuarios", "/usuarios"],
    ["almacenes", "/almacenes"],
    ["ubicaciones", "/almacenes/mapa"],
    ["productos", "/inventario/productos"],
    ["inventario", "/inventario"],
    ["ordenes", "/ordenes"],
    ["picking", "/picking"],
    ["operarios", "/operarios"],
    ["indicadores", "/indicadores"],
    ["reportes", "/reportes"],
  ];
  const screens = [];
  for (const [name, path] of routes) {
    if (path !== "/") {
      const link = page.locator(`[href="${path}"]`).first();
      if (await link.count()) {
        await link.click();
      } else {
        await page.evaluate((nextPath) => {
          history.pushState({}, "", nextPath);
          dispatchEvent(new PopStateEvent("popstate"));
        }, path);
      }
    }
    await page.waitForTimeout(700);
    const screen = {
      name,
      path,
      actualPath: new URL(page.url()).pathname,
      heading: (await page.locator("h1").allTextContents()).join(" | "),
      stayedSignedIn: (await page.locator("#identificador").count()) === 0,
      emptyStates: await page.locator("[data-empty-state], [role=status]").allTextContents(),
    };
    screens.push(screen);
    await page.screenshot({ path: `${outDir}/admin-${name}.png`, fullPage: true });
  }

  await page.setViewportSize({ width: 390, height: 844 });
  await page.evaluate(() => {
    history.pushState({}, "", "/ordenes");
    dispatchEvent(new PopStateEvent("popstate"));
  });
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${outDir}/admin-ordenes-mobile.png`, fullPage: true });
  console.log(JSON.stringify({ screens, javascriptErrors, networkErrors, apiErrors }, null, 2));
  await browser.close();
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
