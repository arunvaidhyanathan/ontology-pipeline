// End-to-end: drives the real UI in headless Chrome as manager, counsel and reviewer.
// Needs the stack running (make dev or make up) and a migrated database with the dev users.
// Run: E2E_BASE=http://localhost:5173 npm run e2e      (uses your installed Chrome)
import { chromium } from "playwright-core";
const BASE = process.env.E2E_BASE || "http://localhost:5173";
const results = [];
const check = (name, ok, detail = "") => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? "  (" + detail + ")" : ""}`); };
const browser = await chromium.launch({ channel: "chrome" });

async function session(user) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await page.goto(BASE + "/login");
  await page.fill('input[name="username"]', user);
  await page.fill('input[name="password"]', "Passw0rd!");
  await page.click("form button");
  await page.waitForURL("**/cases", { timeout: 10000 });
  return { page, errors };
}
import { mkdirSync } from "node:fs";
mkdirSync("e2e/shots", { recursive: true });
const shot = (page, n) => page.screenshot({ path: `e2e/shots/${n}.png` });

// 0. wrong password is refused
{
  const page = await browser.newPage();
  await page.goto(BASE + "/login");
  await page.fill('input[name="username"]', "manager"); await page.fill('input[name="password"]', "wrong");
  await page.click("form button");
  const alert = await page.locator('[role="alert"]').textContent({ timeout: 5000 }).catch(() => "");
  check("Wrong password is refused with a message", /wrong username or password/i.test(alert), alert.trim());
  await page.close();
}

// 1. reviewer cannot create cases
{
  const { page } = await session("reviewer");
  check("Reviewer does not see New case", (await page.getByRole("button", { name: "New case" }).count()) === 0);
  await page.close();
}

// 2. manager: create case, approve legal basis, ingest
const { page: m, errors: mErr } = await session("manager");
await m.getByRole("button", { name: "New case" }).click();
await m.fill('input[name="name"]', "E2E Skilling review");
await m.fill('input[name="legalBasisRef"]', "E2E-SUBPOENA-001");
await m.fill('textarea[name="description"]', "Automated end-to-end test");
await m.getByRole("button", { name: "Create case" }).click();
await m.waitForURL(/\/cases\/[0-9a-f-]{36}$/, { timeout: 10000 });
const caseUrl = m.url();
check("Case created and opened", true, caseUrl.split("/").pop());
await m.getByRole("button", { name: "Approve", exact: true }).click();
await m.waitForTimeout(1500);
const status1 = await m.locator(".case-title .status").textContent();
check("Approving legal basis opens the case", /open/i.test(status1), status1.trim());

await m.locator(".box", { hasText: "skilling-j" }).click();
await m.fill('input[name="max"]', "1500");
await m.getByRole("button", { name: "Start ingest" }).click();
let done = false, runText = "";
for (let i = 0; i < 90 && !done; i++) {
  await m.waitForTimeout(2000);
  runText = (await m.locator(".run").first().textContent().catch(() => "")) || "";
  done = (await m.locator('.run[data-status="DONE"]').count()) > 0 || (await m.locator('.run[data-status="FAILED"]').count()) > 0;
}
const runOk = (await m.locator('.run[data-status="DONE"]').count()) > 0;
const msgs = await m.locator(".run").first().locator(".run-counts dd").first().textContent().catch(() => "?");
check("Ingest run finishes", runOk, `messages ${msgs}`);
await m.reload(); await m.waitForTimeout(2000);
const task = await m.locator(".task h3").first().textContent().catch(() => "");
check("Workflow asks to confirm collection after ingest", /confirm collection/i.test(task), task);
const hist = await m.locator(".history").textContent();
check("History shows ingest started and finished", /Ingest started/.test(hist) && /Ingest finished/.test(hist));
await shot(m, "1-overview");

// 3. graph drill-down
await m.getByRole("link", { name: "Graph", exact: true }).click();
await m.waitForTimeout(4000);
const orgs = await m.locator(".rung").first().locator(".num").textContent();
check("Graph loads organizations", Number(orgs) > 0, `${orgs} organizations`);
await m.getByPlaceholder("Find a person, firm or entity").fill("skilling");
await m.waitForTimeout(1500);
await m.locator(".find-results li").first().getByRole("button", { name: "Show" }).click();
await m.waitForTimeout(2000);
const insp = await m.locator(".insp-head h2").textContent();
check("Find reveals Jeff Skilling in the inspector", /skilling/i.test(insp), insp);
await m.locator(".drill").getByRole("button", { name: "Entities named", exact: true }).click();
await m.waitForTimeout(3000);
const ents = await m.locator(".rung").nth(3).locator(".num").textContent();
check("Drill to entities he names", Number(ents) > 0, `${ents} entities on canvas`);
await m.locator(".drill").getByRole("button", { name: "Messages", exact: true }).click();
await m.waitForTimeout(3000);
await m.locator(".recent-item").first().click();
await m.waitForTimeout(2500);
const body = await m.locator(".mail-body").textContent().catch(() => "");
check("Opening a message shows its body", body.length > 20, `${body.length} chars`);
await shot(m, "2-graph");

// 4. search
await m.getByRole("link", { name: "Search", exact: true }).click();
await m.fill("#search-q", "california power");
await m.getByRole("button", { name: "Search", exact: true }).click();
await m.waitForTimeout(2500);
const total = await m.locator(".search-count strong").textContent().catch(() => "0");
const marks = await m.locator(".hit mark").count();
check("Search finds and highlights matches", Number(total.replace(/,/g, "")) > 0 && marks > 0, `${total} hits, ${marks} marks`);
const sender = m.locator(".facet").first();
await sender.click(); await m.waitForTimeout(2000);
check("Sender facet narrows results", /from/.test(await m.locator(".search-count").textContent()));
await shot(m, "3-search");

// 5. ontology
await m.getByRole("link", { name: "Ontology", exact: true }).click();
await m.waitForTimeout(2500);
const msgCount = await m.locator(".cls", { hasText: "Message" }).locator(".cls-count").textContent();
check("Ontology shows live counts", Number(msgCount.replace(/,/g, "")) > 0, `Message ${msgCount}`);
await shot(m, "4-ontology");

// 6. manager confirms collection -> review; counsel signs off
await m.goto(caseUrl); await m.waitForTimeout(1500);
await m.getByRole("button", { name: "Collection complete", exact: true }).click();
await m.waitForTimeout(1500);
check("Collection complete moves case to review", /review/i.test(await m.locator(".case-title .status").textContent()));
check("No browser errors for manager", mErr.length === 0, mErr.slice(0, 2).join(" | "));

const { page: c, errors: cErr } = await session("counsel");
await c.goto(caseUrl); await c.waitForTimeout(2000);
await c.getByRole("button", { name: "Reopen collection", exact: true }).click();
const reasonShown = await c.locator('textarea[name="reason"]').isVisible();
check("Reopen asks for a reason first", reasonShown);
await c.reload(); await c.waitForTimeout(1500);
await c.getByRole("button", { name: "Sign off", exact: true }).click();
await c.waitForTimeout(1500);
const task2 = await c.locator(".task h3").first().textContent().catch(() => "");
check("Counsel sign-off hands the case to Close case", /close case/i.test(task2), task2);
const canAct = await c.locator(".task-role").count();
check("Counsel cannot act on the case manager's task", canAct === 1);
check("No browser errors for counsel", cErr.length === 0, cErr.slice(0, 2).join(" | "));
await shot(c, "5-counsel");

await browser.close();
const failed = results.filter((r) => !r.ok);
console.log(`\n${results.length - failed.length}/${results.length} passed`);
process.exit(failed.length ? 1 : 0);
