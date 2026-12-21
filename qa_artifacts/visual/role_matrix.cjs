const { chromium } = require("C:/Users/Alexg/AppData/Local/ms-playwright-go/1.57.0/package");
const password = process.env.WMS_QA_PASSWORD;
if (!password) throw new Error("Set WMS_QA_PASSWORD for isolated QA users.");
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
  const errors = [];
  const results = [];
  for (const role of [
    { username: "qa_admin", routes: [["operarios", "/operarios"], ["picking", "/picking"]] },
    { username: "qa_supervisor", routes: [["ordenes", "/ordenes"], ["picking", "/picking"], ["operarios", "/operarios"], ["indicadores", "/indicadores"], ["reportes", "/reportes"], ["usuarios-denegado", "/usuarios"]] },
    { username: "qa_operario1", routes: [["tarea-actual", "/operario/tarea-actual"], ["mis-tareas", "/operario/mis-tareas"], ["productividad", "/operario/productividad"], ["picking-denegado", "/picking"]] },
  ]) {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    page.on("pageerror", (error) => errors.push(`${role.username}: ${error.message}`));
    page.on("response", (response) => {
      if (response.status() >= 400 && !response.url().includes("/auth/token/refresh/")) errors.push(`${role.username}: ${response.status()} ${response.url()}`);
    });
    await login(page, role.username);
    for (const [name, path] of role.routes) {
      await page.evaluate((next) => { history.pushState({}, "", next); dispatchEvent(new PopStateEvent("popstate")); }, path);
      await page.waitForTimeout(1000);
      const denied = await page.getByText(/Acceso denegado/i).count() > 0;
      const heading = (await page.locator("h1").allTextContents()).join(" | ");
      const screen = { role: role.username, name, path: new URL(page.url()).pathname, heading, denied };
      results.push(screen);
      await page.screenshot({ path: `qa_artifacts/visual/${role.username}-${name}.png`, fullPage: true });
    }
    await page.close();
  }
  console.log(JSON.stringify({ results, errors }, null, 2));
  await browser.close();
})().catch((error) => { console.error(error); process.exit(1); });
