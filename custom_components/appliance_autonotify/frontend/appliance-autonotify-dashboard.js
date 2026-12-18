// Appliance AutoNotify's dashboard: a dashboard strategy, so it is listed under
// "Community dashboards" when adding a dashboard. The integration serves this
// file and loads it into the frontend (see strategy.py).
//
// It has a tab for each appliance, built each time the dashboard opens from
// what appliance_autonotify/appliances says there is: the appliance's own device
// and the Appliance AutoNotify device linked to it. A tab's path is the
// appliance's config entry, worked out in strategy.py, so a tap on a
// notification opens it and renaming the appliance doesn't break that.
//
// Each tab is meant as a version of the appliance's device page in Settings for
// the whole household, not only admins, with some tweaks for appliances.
//
// At the top of each tab, badges of what the appliance is doing, as near the same
// for every appliance as it has something to show (strategy.py's badges), and for
// a robot vacuum, Vacuum Card (denysdovhan/vacuum-card) as its main card where
// it's installed, or else a tile with its controls. Where a card made for the
// appliance's integration or type is installed, strategy.py's main_card, that
// is its main card instead.
//
// The integration never writes to a dashboard. "Take control" turns this into an
// ordinary dashboard with the same cards, which is then the user's, and which
// gets no tabs for appliances added after.

const DOMAIN = "appliance_autonotify";
const DOCS = "https://appliance-autonotify.rhizomatics.org.uk";
const TYPE = "appliance-autonotify";
const TITLE = "Appliances";
const ICON = "mdi:washing-machine";

const tile = (entity) => ({ type: "tile", entity, name: { type: "entity" }, vertical: false });

const section = (heading, cards) =>
  cards.length ? [{ type: "grid", cards: [{ type: "heading", heading, heading_style: "title" }, ...cards] }] : [];

const markdown = (content) => ({ type: "markdown", text_only: true, content });

const entityBadge = (entity) => ({
  type: "entity",
  entity,
  show_name: true,
  show_state: true,
  show_icon: true,
  name: { type: "entity" },
});

const VACUUM_CARD = "vacuum-card";
const VACUUM_COMMANDS = ["start_pause", "stop", "return_home", "locate", "clean_spot"];

/** A robot vacuum's main card, and the entities it shows, so they aren't shown again */
function vacuumCards(hass, vacuum, cards) {
  if (!vacuum || !hass.states[vacuum.entity]) return { cards: [], shown: [] };
  const shown = [vacuum.entity];
  const found = [];
  if (cards.includes(VACUUM_CARD) || customElements.get(VACUUM_CARD)) {
    found.push({
      type: `custom:${VACUUM_CARD}`,
      entity: vacuum.entity,
      ...(vacuum.battery ? { battery_entity: vacuum.battery } : {}),
      ...(vacuum.camera ? { map: vacuum.camera } : {}),
    });
    if (vacuum.camera) shown.push(vacuum.camera);
  } else {
    found.push({ ...tile(vacuum.entity), features: [{ type: "vacuum-commands", commands: VACUUM_COMMANDS }] });
  }
  // a map that's only an image, which Vacuum Card can't show
  if (vacuum.map && !vacuum.camera && hass.states[vacuum.map]) {
    found.push({ type: "picture-entity", entity: vacuum.map, show_state: false, show_name: false });
    shown.push(vacuum.map);
  }
  return { cards: found, shown };
}

// A card made for the appliance, from the integration, and for a robot vacuum its map below where the card doesn't
// show it already, as the Animated Appliance card doesn't
function mainCards(hass, appliance) {
  const found = [appliance.card.config];
  const shown = [...appliance.card.shown];
  const map = appliance.vacuum && (appliance.vacuum.camera || appliance.vacuum.map);
  if (map && hass.states[map] && !shown.includes(map)) {
    found.push({ type: "picture-entity", entity: map, show_state: false, show_name: false });
    shown.push(map);
  }
  return { cards: found, shown };
}

// Shown on every tab, so it is still there, and still true, once the user takes control
const NOTE = markdown(
  "<small>Built by Appliance AutoNotify each time it opens, so an appliance added gets its tab straight away. " +
    "Once you take control it's a copy for you to edit: appliances added later get no tab, removed ones keep " +
    "theirs, and later layouts don't reach it. To get them, add it again from <i>Community dashboards</i>. " +
    `<a href="${DOCS}/configuration/settings/#dashboard-to-open" target="_blank">More</a></small>`,
);

const helpBadge = {
  type: "shortcut",
  text: "Help",
  icon: "mdi:help-box",
  tap_action: { action: "url", url_path: `${DOCS}/configuration/settings/#dashboard-to-open` },
};

const navigateBadge = (text, icon, path) => ({
  type: "shortcut",
  text,
  icon,
  tap_action: { action: "navigate", navigation_path: path },
});

// Grouped as a device's page in Settings groups them (the frontend's
// computeDeviceEntityCategory, with its SENSOR_ENTITIES and ASSIST_ENTITIES),
// with its section names, in its order
const SENSOR_DOMAINS = ["sensor", "binary_sensor", "calendar", "camera", "device_tracker", "image", "weather"];
const ASSIST_DOMAINS = ["assist_satellite", "conversation", "stt", "tts"];
const SECTIONS = [
  ["control", "Controls"],
  ["sensor", "Sensors"],
  ["notify", "Notifiers"],
  ["event", "Events"],
  ["assist", "Assist"],
  ["config", "Configuration"],
  ["diagnostic", "Diagnostic"],
];

function entityCategory(entity) {
  const domain = entity.entity_id.split(".")[0];
  if (ASSIST_DOMAINS.includes(domain)) return "assist";
  if (domain === "event" || domain === "notify") return domain;
  if (entity.entity_category) return entity.entity_category;
  return SENSOR_DOMAINS.includes(domain) ? "sensor" : "control";
}

// The device page's Activity: the logbook of the devices, their own entries and
// their entities', over the last day, each named by its entity
const ACTIVITY_HOURS = 24;
const activity = (hass, deviceIds) =>
  deviceIds.length && (hass.config?.components || []).includes("logbook")
    ? [{ type: "logbook", target: { device_id: deviceIds }, hours_to_show: ACTIVITY_HOURS, name_detail: "entity" }]
    : [];

/** The entities of these devices that are shown, as the frontend's registry has them, by category */
function deviceEntities(hass, deviceIds) {
  const found = Object.fromEntries(SECTIONS.map(([category]) => [category, []]));
  for (const entity of Object.values(hass.entities || {})) {
    if (!deviceIds.includes(entity.device_id) || entity.hidden || !hass.states[entity.entity_id]) continue;
    (found[entityCategory(entity)] || found.control).push(entity.entity_id);
  }
  return found;
}

function applianceView(hass, appliance, maintenanceEntity, cards) {
  const deviceIds = [appliance.device_id, ...appliance.own_device_ids].filter(Boolean);
  const entities = deviceEntities(hass, deviceIds);
  const admin = Boolean(hass.user && hass.user.is_admin);
  const states = (appliance.badges || []).filter((id) => hass.states[id]);
  // a card of its own, chosen in strategy.py by its integration or type, or else a robot vacuum's
  const main = appliance.card
    ? mainCards(hass, appliance)
    : vacuumCards(hass, appliance.vacuum, cards);
  // what's in a badge or the main card isn't repeated as a tile
  const shown = new Set([...states, ...main.shown]);
  const tiles = (ids) => ids.filter((id) => !shown.has(id)).map(tile);
  // pages in Settings, which only an admin can open
  const links = admin
    ? [
        ...(appliance.device_id
          ? [navigateBadge("Device", "mdi:devices", `/config/devices/device/${appliance.device_id}`)]
          : []),
        navigateBadge(
          "Notifications",
          "mdi:bell-cog",
          `/config/integrations/integration/${DOMAIN}#config_entry=${appliance.entry_id}`,
        ),
        helpBadge,
      ]
    : [helpBadge];
  const badges = [...states.map(entityBadge), ...links];
  const maintenance =
    appliance.maintenance && maintenanceEntity && hass.states[maintenanceEntity]
      ? [{ type: "todo-list", entity: maintenanceEntity, hide_completed: true }]
      : [];
  const gone = deviceIds.length
    ? []
    : section("Status", [markdown("This appliance's device is no longer in Home Assistant.")]);
  return {
    type: "sections",
    title: appliance.name,
    path: appliance.path,
    icon: appliance.icon || ICON,
    badges,
    sections: [
      ...gone,
      ...(main.cards.length ? [{ type: "grid", column_span: 2, cards: main.cards }] : []),
      ...SECTIONS.flatMap(([category, heading]) => [
        ...section(heading, tiles(entities[category])),
        // the maintenance list with what the appliance reports, ahead of its settings
        ...(category === "sensor" ? section("Maintenance", maintenance) : []),
      ]),
      ...section("Activity", activity(hass, deviceIds)),
      { type: "grid", column_span: 4, cards: [NOTE] },
    ],
  };
}

function messageView(text) {
  return {
    type: "sections",
    title: TITLE,
    icon: ICON,
    badges: [helpBadge],
    sections: [{ type: "grid", cards: [markdown(text)] }],
  };
}

class ApplianceAutoNotifyDashboardStrategy extends HTMLElement {
  // Filled in for the new dashboard when it is picked from Community dashboards,
  // which a frontend from Home Assistant 2026.12 on asks for
  static getCreateSuggestions() {
    return { title: TITLE, icon: ICON };
  }

  static async generate(config, hass) {
    const title = config.title || TITLE;
    let found;
    try {
      found = await hass.callWS({ type: `${DOMAIN}/appliances` });
    } catch (err) {
      return { title, views: [messageView(`Appliance AutoNotify couldn't be asked for its appliances: ${err.message || err}`)] };
    }
    if (!found.appliances.length) {
      return {
        title,
        views: [
          messageView(
            `No appliances are set up in Appliance AutoNotify yet. See [Getting Started](${DOCS}/). ` +
              "Each one gets a tab here as soon as it's added.",
          ),
        ],
      };
    }
    const cards = found.cards || [];
    return { title, views: found.appliances.map((a) => applianceView(hass, a, found.maintenance_entity, cards)) };
  }
}

if (!customElements.get(`ll-strategy-dashboard-${TYPE}`)) {
  customElements.define(`ll-strategy-dashboard-${TYPE}`, ApplianceAutoNotifyDashboardStrategy);
}
window.customStrategies = window.customStrategies || [];
if (!window.customStrategies.some((s) => s && s.type === TYPE)) {
  window.customStrategies.push({
    type: TYPE,
    strategyType: "dashboard",
    name: "Appliance AutoNotify",
    description: "A tab for each appliance, opened when its notification is tapped.",
    documentationURL: `${DOCS}/configuration/settings/#dashboard-to-open`,
  });
}
