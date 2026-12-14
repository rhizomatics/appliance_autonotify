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

/** The entities of these devices that are shown, as the frontend's registry has them, by category */
function deviceEntities(hass, deviceIds) {
  const found = { primary: [], config: [], diagnostic: [] };
  for (const entity of Object.values(hass.entities || {})) {
    if (!deviceIds.includes(entity.device_id) || entity.hidden || !hass.states[entity.entity_id]) continue;
    (found[entity.entity_category] || found.primary).push(entity.entity_id);
  }
  return found;
}

function applianceView(hass, appliance, maintenanceEntity) {
  const deviceIds = [appliance.device_id, ...appliance.own_device_ids].filter(Boolean);
  const entities = deviceEntities(hass, deviceIds);
  const admin = Boolean(hass.user && hass.user.is_admin);
  // pages in Settings, which only an admin can open
  const badges = admin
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
      ...section("Status", entities.primary.map(tile)),
      ...section("Maintenance", maintenance),
      ...section("Settings", entities.config.map(tile)),
      ...section("Diagnostics", entities.diagnostic.map(tile)),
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
    return { title, views: found.appliances.map((a) => applianceView(hass, a, found.maintenance_entity)) };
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
