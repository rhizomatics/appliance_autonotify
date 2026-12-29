// The checks themselves. run.sh starts Home Assistant with the integration's files in place, then runs this.
import { execSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { chromium } from "playwright-core";

const { DOMAIN, OUT, VERSION, CONFIG } = process.env;
const HA = "http://127.0.0.1:8123", CLIENT = `${HA}/`, PASSWORD = "made-up-password";
const shipped = (file) => JSON.parse(readFileSync(`${CONFIG}/custom_components/${DOMAIN}/${file}`));
const texts = shipped("translations/en.json"), NAME = shipped("manifest.json").name, SETTINGS = texts.options.step.settings;
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
const ok = (condition, message) => { if (!condition) throw new Error(message); };
const results = [];
let page, token, ws, form; // the browser's page, Home Assistant's API, and the last step of a flow the browser was sent

async function until(what, test, seconds = 15) {
  for (const end = Date.now() + seconds * 1000; ; await sleep(250)) {
    const found = await test();
    if (found) return found;
    ok(Date.now() < end, `not within ${seconds}s: ${what}`);
  }
}
async function check(name, test) {
  const start = Date.now();
  let error = "";
  const tooLong = sleep(90000).then(() => { throw new Error("still going after 90s"); });
  try { await Promise.race([test(), tooLong]); } catch (e) { error = `\n${e.message}`.split("\n").filter((l, i, all) => i < 5 || i > all.length - 5).join("\n      "); }
  results.push(!error);
  console.log(`${error ? "FAIL" : "pass"}  ${name}  (${((Date.now() - start) / 1000).toFixed(1)}s)${error}`);
  if (error) await page?.screenshot({ path: `${OUT}/failed-${results.length}.png` }).catch(() => {});
}

// --- Home Assistant's API ---
async function http(path, body, { auth = token, method = body ? "POST" : "GET" } = {}) {
  const headers = { ...(auth && { Authorization: `Bearer ${auth}` }), ...(body?.constructor === Object && { "Content-Type": "application/json" }) };
  const response = await fetch(HA + path, { method, headers, body: headers["Content-Type"] ? JSON.stringify(body) : body });
  const text = await response.text();
  ok(response.ok, `${path}: ${response.status} ${text.slice(0, 300)}`);
  return text && JSON.parse(text);
}
const NOBODY = { auth: null };
const tokens = (code) => http("/auth/token", new URLSearchParams({ grant_type: "authorization_code", code, client_id: CLIENT }), NOBODY);
async function connect() {
  const socket = new WebSocket(`${HA.replace("http", "ws")}/api/websocket`), waiting = new Map();
  let id = 0;
  await new Promise((done, fail) => {
    socket.onclose = () => { fail(new Error("disconnected")); waiting.forEach((reply) => reply({ error: { message: "disconnected" } })); };
    socket.onmessage = ({ data }) => {
      const message = JSON.parse(data);
      if (message.type === "auth_required") socket.send(JSON.stringify({ type: "auth", access_token: token }));
      else if (message.type === "auth_ok") done();
      else {
        const reply = waiting.get(message.id);
        if (typeof reply === "function") reply(message);
      }
    };
  });
  ws = (type, data = {}) => new Promise((done, fail) => {
    waiting.set(++id, (m) => (m.success ? done(m.result) : fail(new Error(`${type}: ${m.error.message}`))));
    socket.send(JSON.stringify({ id, type, ...data }));
  });
  return (await ws("get_config")).state === "RUNNING";
}
const started = () => until("Home Assistant to start", () => connect().catch(() => false), 120);
const act = (name, service_data = {}, entity_id) =>
  ws("call_service", { domain: name.split(".")[0], service: name.split(".")[1], service_data, ...(entity_id && { target: { entity_id } }) });
const state = async (id) => (await ws("get_states")).find((s) => s.entity_id === id)?.state;
const becomes = (id, value, seconds) => until(`${id} ${value}`, async () => (await state(id)) === value, seconds);
const entries = () => ws("config_entries/get", { domain: DOMAIN });
/** An appliance's entry, titled with its integration as well where it's watched through one, such as Jill - Roborock */
const named = (title) => (e) => e.title === title || e.title.startsWith(`${title} - `);
const entry = (title) => until(`${title} set up`, async () => (await entries()).filter((e) => e.state === "loaded").find(named(title)));
/** A config or options flow without the browser, answering each step in turn */
async function flow(kind, handler, ...answers) {
  let step = await http(`/api/config/config_entries/${kind}`, { handler });
  for (const answer of answers) step = await http(`/api/config/config_entries/${kind}/${step.flow_id}`, answer);
  return step;
}
/** What a form is filled in with to begin with, by field */
const filled = (fields) => Object.fromEntries(fields.map((f) => [f.name, f.schema ? filled(f.schema) : f.description?.suggested_value ?? f.default]));
const saved = async ({ entry_id }) => filled((await flow("options/flow", entry_id)).data_schema);

// --- a pretend phone, smart plug and robot vacuum, through the API the Home Assistant app uses ---
const pushes = [];
createServer((request, response) => {
  let body = "";
  request.on("data", (d) => (body += d)).on("end", () => {
    pushes.push({ at: Date.now(), ...JSON.parse(body) });
    response.writeHead(201, { "Content-Type": "application/json" }).end("{}");
  });
}).listen(8999, "127.0.0.1");
const pushed = (what, since, test) => until(`${what} on the phone, sent ${JSON.stringify(pushes.map((p) => p.message))}`,
  () => pushes.find((p) => p.at >= since && test(p)));
const register = async (name, app_data = {}) => (await http("/api/mobile_app/registrations", {
  device_id: name, app_id: "e2e", app_name: "e2e", app_version: "1", device_name: name, manufacturer: "Google",
  model: "Pretend", os_name: "Android", os_version: "16", supports_encryption: false, app_data })).webhook_id;
let plug;
const power = (watts, kwh) => http(`/api/webhook/${plug}`, { type: "update_sensor_states", // the meter first, for the cycle to start from
  data: [{ type: "sensor", unique_id: "energy", state: kwh }, { type: "sensor", unique_id: "power", state: watts }] });

// --- the browser ---
const browser = await chromium.launch({ channel: "chrome" }), consoleLines = [];
async function browse(login, options) {
  const context = await browser.newContext(options);
  await context.addInitScript(([t, hassUrl, clientId]) => localStorage.setItem("hassTokens",
    JSON.stringify({ ...t, hassUrl, clientId, expires: Date.now() + 1.7e6 })), [login, HA, CLIENT]);
  const tab = await context.newPage();
  tab.on("console", (m) => consoleLines.push(`${m.type()} ${m.text()} ${m.location().url}`));
  tab.on("pageerror", (e) => consoleLines.push(`error ${e.stack}`));
  tab.on("response", async (r) => { if (/config_entries\/(options\/)?flow/.test(r.url())) form = await r.json().catch(() => form); });
  return tab;
}
async function visit(path) {
  await page.goto(HA + path);
  await page.locator("#ha-launch-screen").waitFor({ state: "detached", timeout: 15000 });
}
const see = (text, exact = true) => page.getByText(text, { exact }).first().waitFor({ timeout: 10000 });
const press = (name) => page.getByRole("button", { name, exact: true }).last().click({ timeout: 10000 });
const fill = (role, name, value) => page.getByRole(role, { name }).last().fill(value, { timeout: 10000 });
/** Open an appliance's settings from the integration's page, with every section open */
async function settings(title) {
  await visit(`/config/integrations/integration/${DOMAIN}`);
  form = undefined;
  await page.locator("ha-config-entry-row").filter({ hasText: title }).getByRole("button", { name: "Configure" }).click({ timeout: 10000 });
  await until("the form", () => form?.data_schema);
  await page.locator("ha-form").first().waitFor({ timeout: 10000 });
  for (const { name, schema } of form.data_schema) if (schema) await page.getByText(SETTINGS.sections[name].name, { exact: true }).last().click();
}
/** A screenshot, and a check of what a script can tell of whether the screen looks right, in any release */
async function look(name, isForm = false) {
  await page.waitForLoadState("networkidle").catch(() => {});
  await sleep(700); // animations
  await page.screenshot({ path: `${OUT}/${name}.png` });
  await check(`Screen ${name} looks right`, async () => {
    const { text, problems } = await page.evaluate(() => {
      const text = [], problems = [];
      const walk = (node) => [...node.children].forEach((el) => {
        if (["STYLE", "SCRIPT", "HA-SIDEBAR"].includes(el.tagName)) return;
        if (/^HUI-(ERROR|WARNING)/.test(el.tagName)) problems.push(`error card: ${el.shadowRoot?.textContent.trim()}`);
        if (el.tagName === "IMG" && el.complete && !el.naturalWidth) problems.push(`broken image: ${el.src}`);
        if (el.checkVisibility()) text.push(el.label ?? "", ...[...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.data.trim()));
        walk(el);
        if (el.shadowRoot) walk(el.shadowRoot);
      });
      walk(document.body);
      if (document.documentElement.scrollWidth > innerWidth + 1) problems.push("wider than the window");
      return { text, problems };
    });
    // never filled in, translated or formatted, but for the placeholders the settings explain
    const keys = new Set(JSON.stringify(texts).match(/(?<=")\w+_\w+(?=":)/g));
    const raw = /undefined|\[object |\bNaN\b|\b(component|ui)\.\w+\.\w+|\{(?!program|start_time|duration|energy|cost)\w*\}|\*\*\S|^#+ /;
    problems.push(...text.filter((t) => raw.test(t) || keys.has(t)).map((t) => `raw text: ${t.slice(0, 120)}`));
    // every field of a form labelled, in the words of the component's own translations
    const step = isForm && (form.handler === DOMAIN ? texts.config : texts.options).step[form.step_id];
    for (const field of isForm ? form.data_schema.flatMap((f) => [f, ...(f.schema ?? []).map((s) => ({ ...s, in: f.name }))]) : []) {
      const label = field.in ? step.sections[field.in].data?.[field.name] : step.data?.[field.name] ?? step.sections?.[field.name]?.name;
      if (!label || !text.some((t) => t.startsWith(label))) problems.push(`no label for ${field.name}`);
    }
    ok(!problems.length, [...new Set(problems)].join("\n"));
  });
}

// --- the checks ---
let login, dishwasher, robot, dashboard, end, since;
const END = /^Dishwasher ran for \d.* and used \d\.\d+ kWh$/, tab = (e) => `/${dashboard}/${e.entry_id.toLowerCase()}`;

await check(`The release's files say they're ${VERSION}`, () => ok(`v${shipped("manifest.json").version}` === VERSION, "another version"));
await check("Home Assistant starts with a pretend phone, smart plug and robot vacuum", async () => {
  await until("the web server", () => http("/api/onboarding").catch(() => false), 120);
  login = await tokens((await http("/api/onboarding/users",
    { name: "Robin", username: "robin", password: PASSWORD, client_id: CLIENT, language: "en" })).auth_code);
  token = login.access_token;
  for (const step of ["core_config", "analytics"]) await http(`/api/onboarding/${step}`, {});
  await http("/api/onboarding/integration", { client_id: CLIENT, redirect_uri: CLIENT });
  await started();
  page = await browse(login, { viewport: { width: 1280, height: 2900 } }); // tall enough for a whole form
  await register("Phone", { push_token: "made-up", push_url: "http://127.0.0.1:8999/push" });
  plug = await register("Dishwasher");
  for (const [id, unit, state_class] of [["power", "W", "measurement"], ["energy", "kWh", "total_increasing"]])
    await http(`/api/webhook/${plug}`, { type: "register_sensor", data: { type: "sensor", unique_id: id, name: id === "power" ? "Power" : "Energy",
      device_class: id, unit_of_measurement: unit, state_class, state: 0 } });
  await register("Dusty");
  const device = async (name) => (await ws("config/device_registry/list")).find((d) => d.name === name).id;
  const go = (option) => [{ action: "input_select.select_option", target: { entity_id: "input_select.robot" }, data: { option } }];
  const turn = (to) => [{ action: `input_boolean.turn_${to}`, target: { entity_id: "input_boolean.plug" } }];
  await flow("flow", "template", { next_step_id: "switch" }, { name: "Dishwasher plug", device_id: await device("Dishwasher"),
    value_template: "{{ is_state('input_boolean.plug', 'on') }}", turn_on: turn("on"), turn_off: turn("off") });
  await flow("flow", "template", { next_step_id: "vacuum" }, { name: "Dusty", device_id: await device("Dusty"),
    state: "{{ states('input_select.robot') }}", start: go("cleaning"), return_to_base: go("returning") });
  await becomes("vacuum.dusty", "docked");
});
await check("It's added from the list of integrations, and sets up the robot vacuum by itself", async () => {
  await visit("/config/integrations/dashboard");
  await press("Add integration");
  await fill("textbox", "", NAME);
  await look("01-list-of-integrations");
  await page.getByText(NAME, { exact: true }).last().click();
  await see(texts.config.step.user.title);
  await look("02-first-setup", true);
  await press("Submit");
  await entry("Automatic discovery");
  robot = await entry("Dusty");
});
await check("The dishwasher is offered, its sensor and plug filled in, and is added", async () => {
  await visit("/config/integrations/dashboard");
  await see("Dishwasher");
  await look("03-discovered");
  await press("Add");
  await see(texts.config.step.power.title);
  await look("04-power-monitor", true);
  const { power_entity, switch_entity } = filled(form.data_schema);
  ok(power_entity === "sensor.dishwasher_power" && switch_entity === "switch.dishwasher_plug", `filled in: ${power_entity}, ${switch_entity}`);
  await fill("spinbutton", texts.config.step.power.data.threshold, "5");
  await fill("spinbutton", texts.config.step.power.data.grace_period, "2");
  await press("Submit");
  dishwasher = await entry("Dishwasher");
});
await check("Settings are changed, and kept", async () => {
  await visit(`/config/integrations/integration/${DOMAIN}`);
  for (const { title } of await entries()) await see(title);
  await look("05-integration");
  await settings("Dishwasher");
  await look("06-settings", true);
  for (const name of ["notify_start", "maintenance"]) await page.getByRole("switch", { name: SETTINGS.data[name] }).press("Space");
  await fill("textbox", SETTINGS.sections.end.data.end_message, "{name} ran for {duration} and used {energy}");
  await press("Submit");
  await see(texts.options.step.power.title.replace("{name}", "Dishwasher"));
  await look("07-settings-power", true);
  await press("Submit");
  await until("the settings kept", async () => (await saved(dishwasher)).notify_start);
});
await check("The settings of the robot vacuum and discovery open", async () => {
  await settings("Dusty");
  await look("08-settings-robot", true);
  await settings("Automatic discovery");
  await look("09-settings-discovery", true);
});
await check("The dashboard is added from Community dashboards, with a tab for each appliance", async () => {
  await visit("/config/lovelace/dashboards");
  await press("Add dashboard");
  await see("Appliance AutoNotify");
  await look("10-community-dashboards");
  await page.getByText("Appliance AutoNotify", { exact: true }).click();
  await look("11-new-dashboard");
  await press("Create");
  dashboard = (await until("the dashboard", async () => (await ws("lovelace/dashboards/list")).find((d) => d.title === "Appliances"))).url_path;
  await until("it saved", () => ws("lovelace/config", { url_path: dashboard }).catch(() => false));
  await visit(`/${dashboard}`);
  for (const [name, badge] of [["Dishwasher", "0 W"], ["Dusty", "Docked"]]) {
    await page.getByRole("tab", { name }).click({ timeout: 10000 });
    await see(badge);
    await look(`12-dashboard-${name}`);
  }
});
await check("A dishwasher's cycle is told of, start and end, and shown as it happens", async () => {
  await act(`${DOMAIN}.reset_maintenance`, { config_entry_id: dishwasher.entry_id, item: "filter", cycles: 29 });
  await visit(tab(dishwasher));
  since = Date.now();
  await power(800, 1);
  await pushed("the start", since, (p) => p.title === "Dishwasher" && p.message === "Dishwasher started");
  await see("800 W");
  await look("13-dashboard-running");
  await power(2, 1.5); // under the threshold, though not off
  await pushed("the end", since, (p) => END.test(p.message) && p.message.includes("0.5"));
});
await check("That cycle makes a filter clean due, until it's ticked off", async () => {
  await becomes("todo.appliance_maintenance", "1", 5);
  await pushed("the filter clean", since, (p) => p.message.startsWith("Filter clean"));
  await visit(tab(dishwasher));
  await see("Dishwasher: Filter clean");
  await look("14-dashboard-maintenance");
  await act("todo.update_item", { item: "Dishwasher: Filter clean", status: "completed" }, "todo.appliance_maintenance");
  await becomes("todo.appliance_maintenance", "0", 5);
});
await check("A robot vacuum's cleaning is told of at its end, and is in its Activity", async () => {
  const { end: usual } = await saved(robot);
  await flow("options/flow", robot.entry_id, { notify_start: false, notify_end: true, offline_after: 0, start: {}, notify: {}, end: { ...usual, grace_period: 1 } });
  await entry("Dusty");
  since = Date.now();
  await act("vacuum.start", {}, "vacuum.dusty");
  await sleep(6000); // back any sooner is taken for a slip
  await act("vacuum.return_to_base", {}, "vacuum.dusty");
  await sleep(500);
  await act("input_select.select_option", { option: "docked" }, "input_select.robot");
  await pushed("the end", since, (p) => p.message.startsWith("Dusty is finished"));
  ok(!pushes.some((p) => p.message === "Dusty started"), "told of its start, which is off unless chosen");
  await visit(tab(robot));
  await look("15-dashboard-activity");
  await see(/returning/i);
});
await check("A repair asks how a robot vacuum of a make not known did", async () => {
  await visit("/config/repairs");
  await page.locator("ha-list-item-button").filter({ hasText: texts.issues.best_effort_feedback.title.replace("{name}", "Dusty") }).click({ timeout: 10000 });
  await see(/Its first cycle is over/);
  await look("16-repair");
});
await check("After a restart part way through a cycle, all is as it was, and only its end is told", async () => {
  since = Date.now();
  await power(900, 2);
  await pushed("the start", since, (p) => p.message === "Dishwasher started");
  since = Date.now();
  await act("homeassistant.restart").catch(() => {});
  await until("Home Assistant to stop", () => http("/api/").then(() => false, () => true), 60);
  await started();
  for (const title of ["Automatic discovery", "Dishwasher", "Dusty"]) await entry(title);
  await becomes("sensor.dishwasher_notification_support", "supported");
  ok((await saved(dishwasher)).notify_start, "its settings were lost");
  await power(0, 2.4);
  await pushed("the end", since, (p) => END.test(p.message) && p.message.includes("0.4"));
  ok(!pushes.some((p) => p.at > since && p.message === "Dishwasher started"), "its start was told again");
  await visit(tab(dishwasher));
  await see("0 W");
  await look("17-dashboard-restarted");
});
await check("With Supernotify there's a Live Activity, and buttons that work", async () => {
  await flow("flow", "supernotify", {});
  await until("Supernotify", async () => (await ws("get_services")).supernotify?.notify);
  since = Date.now();
  await power(700, 2.5);
  await pushed("a Live Activity", since, (p) => p.data?.live_update);
  await power(0, 3);
  end = await pushed("the end", since, (p) => END.test(p.message));
  await pushed("its Live Activity closed", since, (p) => p.message === "clear_notification");
  const button = end.data?.actions?.find((a) => a.title === "Switch Off");
  ok(button, `no Switch Off button: ${JSON.stringify(end.data)}`);
  await http("/api/events/mobile_app_notification_action", { action: button.action });
  await becomes("switch.dishwasher_plug", "off", 5);
  await settings("Dishwasher");
  await look("18-settings-supernotify", true);
});
await check("A tap opens its tab, on a phone, for someone who isn't an admin", async () => {
  ok(end?.data?.clickAction === tab(dishwasher), `a tap goes to ${end?.data?.clickAction}`);
  const { user } = await ws("config/auth/create", { name: "Sam", group_ids: ["system-users"] });
  await ws("config/auth_provider/homeassistant/create", { user_id: user.id, username: "sam", password: PASSWORD });
  const { flow_id } = await http("/auth/login_flow", { client_id: CLIENT, handler: ["homeassistant", null], redirect_uri: CLIENT }, NOBODY);
  const { result } = await http(`/auth/login_flow/${flow_id}`, { client_id: CLIENT, username: "sam", password: PASSWORD }, NOBODY);
  page = await browse(await tokens(result), { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  await visit(end.data.clickAction);
  await see("0 W");
  await look("19-phone");
});
await check("Diagnostics download, and there are no repairs but the one expected", async () => {
  for (const { entry_id } of await entries()) ok((await http(`/api/diagnostics/config_entry/${entry_id}`)).data, "no diagnostics");
  const found = (await ws("repairs/list_issues")).issues.filter((i) => i.domain === DOMAIN && i.translation_key !== "best_effort_feedback");
  ok(!found.length, JSON.stringify(found));
});
await check("Removing it leaves nothing behind", async () => { // discovery first, as the docs say, or the others are found again
  for (const { entry_id } of (await entries()).sort((a) => (a.title === "Automatic discovery" ? -1 : 1)))
    await http(`/api/config/config_entries/entry/${entry_id}`, undefined, { method: "DELETE" });
  await sleep(1500);
  const left = [...(await entries()), ...(await ws("config/entity_registry/list")).filter((e) => e.platform === DOMAIN),
    ...(await ws("config/device_registry/list")).filter((d) => d.identifiers.some(([domain]) => domain === DOMAIN)),
    ...(await ws("repairs/list_issues")).issues.filter((i) => i.domain === DOMAIN)];
  ok(!left.length, JSON.stringify(left).slice(0, 500));
});
const OURS = /appliance.?autonotify/i;
await check("Nothing from it in Home Assistant's log", () => {
  const records = execSync("docker logs ha 2>&1", { maxBuffer: 1e8 }).toString().replace(/\x1b\[\d*m/g, "").split(/^(?=\d{4}-\d\d-\d\d )/m);
  const found = records.filter((r) => /^\S+ \S+ (WARNING|ERROR|CRITICAL)/.test(r) && OURS.test(r) && !r.includes("We found a custom integration"));
  ok(!found.length, found.map((r) => r.slice(0, 600)).join("\n"));
});
await check("Nothing from it in the browser's console", () => {
  const found = consoleLines.filter((l) => /^(error|warning)/.test(l) && OURS.test(l));
  ok(!found.length, [...new Set(found)].join("\n"));
});

console.log(`${results.filter(Boolean).length} of ${results.length} checks passed`);
writeFileSync(`${OUT}/console.log`, consoleLines.join("\n"));
writeFileSync(`${OUT}/pushes.json`, JSON.stringify(pushes, null, 1));
await browser.close();
process.exit(results.every(Boolean) ? 0 : 1);
