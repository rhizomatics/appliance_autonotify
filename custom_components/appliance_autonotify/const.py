"""Constants for Appliance AutoNotify"""

from typing import Any, Final

DOMAIN: Final[str] = "appliance_autonotify"
SUPERNOTIFY_DOMAIN: Final[str] = "supernotify"

CONF_START_TITLE: Final[str] = "start_title"
CONF_START_MESSAGE: Final[str] = "start_message"
CONF_END_TITLE: Final[str] = "end_title"
CONF_END_MESSAGE: Final[str] = "end_message"
# notify entities, used only without Supernotify
CONF_TARGETS: Final[str] = "targets"
# as the `target` and `custom_target` of supernotify.notify
CONF_TARGET: Final[str] = "target"
CONF_CUSTOM_TARGET: Final[str] = "custom_target"
CONF_DELIVERIES: Final[str] = "deliveries"
# whether progress is told with ordinary notifications, the Live Activity is kept up to date regardless
CONF_NOTIFY_PROGRESS: Final[str] = "notify_progress"
# whether the start and the end are told with ordinary notifications, the Live Activity is opened and closed regardless
CONF_NOTIFY_START: Final[str] = "notify_start"
CONF_NOTIFY_END: Final[str] = "notify_end"
# whether the end of a phase, such as an oven getting up to heat, is told with an ordinary notification
CONF_NOTIFY_PHASE: Final[str] = "notify_phase"
# whether a fault a robot vacuum or its dock reports, such as a full dustbin, is told
CONF_NOTIFY_FAULT: Final[str] = "notify_fault"
# whether a Live Activity counts down the time left, where the appliance reports when it will finish, which on an
# iPhone's Lock Screen takes the place of the message, so that what's shown goes in the title instead
CONF_LIVE_TIMER: Final[str] = "live_timer"
# what a Live Activity shows of what the appliance is doing, each where the appliance reports it: its program, the
# phase of the cycle it's in, such as a pre-rinse or a robot vacuum returning to its dock, and its state where that
# says more than that it's running, such as paused or waiting for something to be done
CONF_LIVE_SHOW: Final[str] = "live_show"
LIVE_SHOW_PROGRAM: Final[str] = "program"
LIVE_SHOW_PHASE: Final[str] = "phase"
LIVE_SHOW_STATE: Final[str] = "state"
LIVE_SHOWS: Final[tuple[str, ...]] = (LIVE_SHOW_PROGRAM, LIVE_SHOW_PHASE, LIVE_SHOW_STATE)
# early access: the Live Activity through Supernotify's live actions, which own opening, updating and closing it, in
# place of mobile push data on its notifications, see Supernotify RFC0005
CONF_LIVE_ACTIONS: Final[str] = "live_actions"
# percentage points between updates of the progress on a Live Activity, coarser for fewer pushes, each counting
# against the daily limit of the phone, or finer for a bar closer to the appliance, as one of the choices
CONF_LIVE_STEP: Final[str] = "live_step"
LIVE_STEPS: Final[tuple[str, ...]] = ("2", "5", "10", "20")
LIVE_DEFAULTS: Final[dict[str, Any]] = {
    CONF_LIVE_TIMER: True,
    CONF_LIVE_SHOW: list(LIVE_SHOWS),
    CONF_LIVE_ACTIONS: True,
    CONF_LIVE_STEP: "5",
}
# the choices these took over from, the title and what was shown in place of the time left
CONF_LIVE_TITLE: Final[str] = "live_title"
CONF_LIVE_DETAIL: Final[str] = "live_detail"
# the longest title with all that's shown in it, past which the program and then the phase are left out, the
# state being the least often there and the most worth knowing when it is
LIVE_TITLE_ROOM: Final[int] = 40
# the switch the title choice took over from, off being the name only
CONF_PROGRAM_IN_TITLE: Final[str] = "program_in_title"
# path of the dashboard opened by a tap on a notification, the app is opened where it was last if there's none
CONF_DASHBOARD: Final[str] = "dashboard"
# path of the tab, or view, of that dashboard to open, its first if there's none or it's gone
CONF_DASHBOARD_TAB: Final[str] = "dashboard_tab"
# whether the dashboard to open has been set or cleared in the settings, after which it's never chosen for the user
CONF_DASHBOARD_CHOSEN: Final[str] = "dashboard_chosen"
# whether a dashboard named for the appliance has been looked for, which is done once, as it's first set up, so
# whatever is chosen after is left alone
CONF_DASHBOARD_FOUND: Final[str] = "dashboard_found"
# the title last given to an appliance's entry, to tell it from one the user has given it since
CONF_TITLE: Final[str] = "title"
# between a dashboard's path and its tab's in the choice of where a tap goes, neither path having one of its own
TAB_SEPARATOR: Final[str] = "/"
LOVELACE_DOMAIN: Final[str] = "lovelace"
# the dashboard strategy, offered under Community dashboards, which builds a tab for each appliance as it opens
STRATEGY_TYPE: Final[str] = "appliance-autonotify"
# as a saved dashboard names it
STRATEGY: Final[str] = f"custom:{STRATEGY_TYPE}"
# the dashboard of Supernotify Cards (lollox80/supernotify-cards), whose Appliances tab, from its 0.91.0, has a card of
# every appliance, shown while there's one, and opened by its path, as English names it in every language
SUPERNOTIFY_CARDS_STRATEGY: Final[str] = "custom:supernotify"
SUPERNOTIFY_CARDS_TAB: Final[str] = "appliances"
SUPERNOTIFY_CARDS_TAB_TITLE: Final[str] = "Appliances"
# the dashboard Home Assistant starts with has no path of its own in the list of them
DEFAULT_DASHBOARD: Final[str] = "lovelace"
DEFAULT_DASHBOARD_TITLE: Final[str] = "Overview"
# the one entry that isn't an appliance, holding whether appliances found are set up without asking
TYPE_DISCOVERY: Final[str] = "discovery"
CONF_AUTO_DISCOVER: Final[str] = "auto_discover"
# an appliance with no integration of its own, known only by the power it draws
TYPE_POWER: Final[str] = "power"
CONF_POWER_ENTITY: Final[str] = "power_entity"
# a robot vacuum, of any make, whose cleaning is a cycle
TYPE_VACUUM: Final[str] = "vacuum"
CONF_THRESHOLD: Final[str] = "threshold"
CONF_GRACE_PERIOD: Final[str] = "grace_period"
CONF_MIN_DURATION: Final[str] = "min_duration"
# the smart plug the appliance is on, offered as a button to switch off once it has finished
CONF_SWITCH_ENTITY: Final[str] = "switch_entity"
# whether that button is offered, for a plug chosen but better left on
CONF_SWITCH_OFF_BUTTON: Final[str] = "switch_off_button"
# watts above which the appliance is running
DEFAULT_THRESHOLD: Final[float] = 1
# seconds at or below the threshold before the cycle is over, so short drop outs are ignored
DEFAULT_GRACE_PERIOD: Final[float] = 60
# seconds above the threshold before it counts as a cycle, so a door opened or a button pressed isn't one
DEFAULT_MIN_DURATION: Final[float] = 0

# English only for the MVP
DISCOVERY_TITLE: Final[str] = "Automatic discovery"
NAME_PLACEHOLDER: Final[str] = "{name}"
# the program under way, as Home Assistant shows it, and nothing at all for an appliance that reports none
PROGRAM_PLACEHOLDER: Final[str] = "{program}"
# the time of day the cycle began, as it runs and once it's over
START_TIME_PLACEHOLDER: Final[str] = "{start_time}"
# what the cycle came to, as it ends, and nothing at all where that isn't known
DURATION_PLACEHOLDER: Final[str] = "{duration}"
ENERGY_PLACEHOLDER: Final[str] = "{energy}"
COST_PLACEHOLDER: Final[str] = "{cost}"
# the area a robot vacuum cleaned, as its integration reports it
AREA_PLACEHOLDER: Final[str] = "{area}"
SUMMARY_PLACEHOLDERS: Final[tuple[str, ...]] = (
    DURATION_PLACEHOLDER,
    AREA_PLACEHOLDER,
    ENERGY_PLACEHOLDER,
    COST_PLACEHOLDER,
)
# what separates the parts of a line of the end message, any of which goes where there's nothing to say, with the
# placeholder and the emoji before it
SUMMARY_SEPARATOR: Final[str] = " · "
# the summary line of the end message as it comes, the same in every language, each part left out where it isn't known
END_SUMMARY: Final[str] = "\n⏱ {duration} · 📐 {area} · ⚡ {energy} · 💰 {cost}"
DEFAULT_TITLE: Final[str] = "{name}"
# the texts of notifications, by the language of Home Assistant as for the buttons, English for any other, worded
# so as not to depend on whether the appliance's name is masculine or feminine
TEXT_START: Final[str] = "start"
TEXT_END: Final[str] = "end"
TEXT_PROGRESS: Final[str] = "progress"
TEXT_PREHEAT: Final[str] = "preheat"
TEXT_FAST_PREHEAT: Final[str] = "fast_preheat"
TEXT_PREHEATING: Final[str] = "preheating"
TEXT_PREHEATED: Final[str] = "preheated"
# the appliance unavailable for longer than chosen, since when, and back, after how long
TEXT_OFFLINE: Final[str] = "offline"
TEXT_ONLINE: Final[str] = "online"
NOTIFICATION_TEXTS: Final[dict[str, dict[str, str]]] = {
    "en": {
        TEXT_START: "{name} started",
        TEXT_END: "{name} is finished" + END_SUMMARY,
        TEXT_PROGRESS: "{progress}% complete",
        TEXT_PREHEAT: "Pre-heating",
        TEXT_FAST_PREHEAT: "Fast pre-heat",
        TEXT_PREHEATING: "{phase}, {current} of {target}{unit}",
        TEXT_PREHEATED: "{name} is pre-heated",
        TEXT_OFFLINE: "{name} is offline since {since}",
        TEXT_ONLINE: "{name} is back online after {duration}",
    },
    # every language but English, which codespell knows nothing of: codespell:ignore-begin
    "it": {
        TEXT_START: "{name}: ciclo avviato",
        TEXT_END: "{name}: ciclo terminato" + END_SUMMARY,
        TEXT_PROGRESS: "{progress}% completato",
        TEXT_PREHEAT: "Preriscaldamento",
        TEXT_FAST_PREHEAT: "Preriscaldamento rapido",
        TEXT_PREHEATING: "{phase}, {current} di {target}{unit}",
        TEXT_PREHEATED: "{name}: preriscaldamento completato",
        TEXT_OFFLINE: "{name}: offline dalle {since}",
        TEXT_ONLINE: "{name}: di nuovo online dopo {duration}",
    },
    "de": {
        TEXT_START: "{name} gestartet",
        TEXT_END: "{name} ist fertig" + END_SUMMARY,
        TEXT_PROGRESS: "{progress} % erledigt",
        TEXT_PREHEAT: "Vorheizen",
        TEXT_FAST_PREHEAT: "Schnellaufheizen",
        TEXT_PREHEATING: "{phase}, {current} von {target}{unit}",
        TEXT_PREHEATED: "{name} ist vorgeheizt",
        TEXT_OFFLINE: "{name} ist seit {since} offline",
        TEXT_ONLINE: "{name} ist nach {duration} wieder online",
    },
    "nl": {
        TEXT_START: "{name} gestart",
        TEXT_END: "{name} is klaar" + END_SUMMARY,
        TEXT_PROGRESS: "{progress}% voltooid",
        TEXT_PREHEAT: "Voorverwarmen",
        TEXT_FAST_PREHEAT: "Snel voorverwarmen",
        TEXT_PREHEATING: "{phase}, {current} van {target}{unit}",
        TEXT_PREHEATED: "{name} is voorverwarmd",
        TEXT_OFFLINE: "{name} is offline sinds {since}",
        TEXT_ONLINE: "{name} is na {duration} weer online",
    },
    "es": {
        TEXT_START: "{name}: ciclo iniciado",
        TEXT_END: "{name}: ciclo terminado" + END_SUMMARY,
        TEXT_PROGRESS: "{progress} % completado",
        TEXT_PREHEAT: "Precalentando",
        TEXT_FAST_PREHEAT: "Precalentamiento rápido",
        TEXT_PREHEATING: "{phase}, {current} de {target}{unit}",
        TEXT_PREHEATED: "{name}: precalentamiento completado",
        TEXT_OFFLINE: "{name}: sin conexión desde las {since}",
        TEXT_ONLINE: "{name}: conexión restablecida tras {duration}",
    },
    "fr": {
        TEXT_START: "{name} : cycle démarré",
        TEXT_END: "{name} : cycle terminé" + END_SUMMARY,
        TEXT_PROGRESS: "{progress} % terminé",
        TEXT_PREHEAT: "Préchauffage",
        TEXT_FAST_PREHEAT: "Préchauffage rapide",
        TEXT_PREHEATING: "{phase}, {current} sur {target}{unit}",
        TEXT_PREHEATED: "{name} : préchauffage terminé",
        TEXT_OFFLINE: "{name} : hors ligne depuis {since}",
        TEXT_ONLINE: "{name} : de nouveau en ligne après {duration}",
    },
    "pl": {
        TEXT_START: "{name}: cykl rozpoczęty",
        TEXT_END: "{name}: cykl zakończony" + END_SUMMARY,
        TEXT_PROGRESS: "Ukończono {progress}%",
        TEXT_PREHEAT: "Nagrzewanie",
        TEXT_FAST_PREHEAT: "Szybkie nagrzewanie",
        TEXT_PREHEATING: "{phase}, {current} z {target}{unit}",
        TEXT_PREHEATED: "{name}: nagrzewanie zakończone",
        TEXT_OFFLINE: "{name}: offline od {since}",
        TEXT_ONLINE: "{name}: znów online po {duration}",
    },
    "zh": {
        TEXT_START: "{name} 已启动",
        TEXT_END: "{name} 已完成" + END_SUMMARY,
        TEXT_PROGRESS: "已完成 {progress}%",
        TEXT_PREHEAT: "预热中",
        TEXT_FAST_PREHEAT: "快速预热",
        TEXT_PREHEATING: "{phase}，{current}/{target}{unit}",
        TEXT_PREHEATED: "{name} 已预热",
        TEXT_OFFLINE: "{name} 自 {since} 起离线",
        TEXT_ONLINE: "{name} 离线 {duration} 后已恢复在线",
    },
    "hi": {
        TEXT_START: "{name} शुरू हो गया",
        TEXT_END: "{name} पूरा हो गया" + END_SUMMARY,
        TEXT_PROGRESS: "{progress}% पूरा",
        TEXT_PREHEAT: "प्रीहीटिंग",
        TEXT_FAST_PREHEAT: "तेज़ प्रीहीट",
        TEXT_PREHEATING: "{phase}, {target}{unit} में से {current}",
        TEXT_PREHEATED: "{name} प्रीहीट हो गया",
        TEXT_OFFLINE: "{name} {since} से ऑफ़लाइन है",
        TEXT_ONLINE: "{name} {duration} बाद फिर से ऑनलाइन है",
    },
    # codespell:ignore-end
}

# minutes an appliance must be unavailable, as when its integration can't reach it, before it's told of as offline,
# and then again as it's back, none unless chosen, since one switched off at the wall is offline too
CONF_OFFLINE_AFTER: Final[str] = "offline_after"
# minutes after which the end is told again, for as long as nobody says the appliance has been seen to
CONF_REMINDER: Final[str] = "reminder"
# how many times it's told again
CONF_REMINDER_REPEATS: Final[str] = "reminder_repeats"
DEFAULT_REMINDER_REPEATS: Final[int] = 3
# minutes for Remind Later, when no reminder is set
DEFAULT_SNOOZE: Final[int] = 30
# buttons on the end notification, each followed by the entry id of the appliance
ACTION_FINISHED: Final[str] = "APPLIANCE_FINISHED_"
ACTION_REMIND: Final[str] = "APPLIANCE_REMIND_"
ACTION_SWITCH_OFF: Final[str] = "APPLIANCE_SWITCH_OFF_"
# by the language of Home Assistant, English for any other
ACTION_TITLES: Final[dict[str, dict[str, str]]] = {
    "en": {ACTION_FINISHED: "Finished", ACTION_REMIND: "Remind Later", ACTION_SWITCH_OFF: "Switch Off"},
    # every language but English, which codespell knows nothing of: codespell:ignore-begin
    "it": {ACTION_FINISHED: "Finito", ACTION_REMIND: "Ricordamelo dopo", ACTION_SWITCH_OFF: "Spegni presa"},
    "de": {ACTION_FINISHED: "Erledigt", ACTION_REMIND: "Später erinnern", ACTION_SWITCH_OFF: "Steckdose aus"},
    "nl": {ACTION_FINISHED: "Klaar", ACTION_REMIND: "Later herinneren", ACTION_SWITCH_OFF: "Stekker uit"},
    "es": {ACTION_FINISHED: "Terminado", ACTION_REMIND: "Recordar más tarde", ACTION_SWITCH_OFF: "Apagar enchufe"},
    "fr": {ACTION_FINISHED: "Terminé", ACTION_REMIND: "Me rappeler plus tard", ACTION_SWITCH_OFF: "Éteindre la prise"},
    "pl": {ACTION_FINISHED: "Gotowe", ACTION_REMIND: "Przypomnij później", ACTION_SWITCH_OFF: "Wyłącz gniazdko"},
    "zh": {ACTION_FINISHED: "已完成", ACTION_REMIND: "稍后提醒", ACTION_SWITCH_OFF: "关闭插座"},
    "hi": {ACTION_FINISHED: "पूरा हुआ", ACTION_REMIND: "बाद में याद दिलाएं", ACTION_SWITCH_OFF: "प्लग बंद करें"},
    # codespell:ignore-end
}
MOBILE_ACTION_EVENT: Final[str] = "mobile_app_notification_action"
# action buttons Android shows on a notification, any after those being left out
ANDROID_BUTTONS: Final[int] = 3

# whether maintenance is tracked for the appliance, unset until it's been asked for or turned down, so it's offered
# once, on the first end notification, rather than left for someone to go looking for
CONF_MAINTENANCE: Final[str] = "maintenance"
# the cycles between each item of maintenance, by item, as `maintenance_drum_clean`, 0 leaving the item out
CONF_MAINTENANCE_PREFIX: Final[str] = "maintenance_"
# the items each type of appliance starts with, and how many cycles apart, generous since vendors are keen to sell
# cleaning tablets and spares, all to be changed or taken out in its settings
MAINTENANCE_ITEMS: Final[dict[str, dict[str, int]]] = {
    "washer": {"drum_clean": 30, "filter": 50},
    "washer_dryer": {"drum_clean": 30, "filter": 50, "lint_filter": 20},
    "dishwasher": {"filter": 30, "machine_clean": 60},
    "dryer": {"condenser": 30},
}
# an entity of the appliance's own that says how much life a part has left, as a robot vacuum's brushes and filters,
# which is the item instead of a count of cycles, due once it's this low
LIFESPAN_KEY: Final[str] = "lifespan"
LIFESPAN_DUE: Final[float] = 10
# the button the same integration has to reset that part, by the translation key, as Ecovacs has it
LIFESPAN_RESET_PREFIX: Final[str] = "reset_"
# days that later is, for one item or all of an appliance's, after which it's due again
MAINTENANCE_SNOOZE_DAYS: Final[int] = 30
# buttons on the notification of an item due, followed by the entry id and the item, and on the first end
# notification of an appliance whose maintenance isn't tracked, followed by the entry id
ACTION_MAINTAINED: Final[str] = "APPLIANCE_MAINTAINED_"
ACTION_MAINTENANCE_LATER: Final[str] = "APPLIANCE_MAINTENANCE_LATER_"
ACTION_TRACK_MAINTENANCE: Final[str] = "APPLIANCE_TRACK_MAINTENANCE_"
MAINTENANCE_ACTION_TITLES: Final[dict[str, dict[str, str]]] = {
    "en": {
        ACTION_MAINTAINED: "Done",
        ACTION_MAINTENANCE_LATER: "In a Month",
        ACTION_TRACK_MAINTENANCE: "Track Maintenance",
    },
    # every language but English, which codespell knows nothing of: codespell:ignore-begin
    "it": {
        ACTION_MAINTAINED: "Fatto",
        ACTION_MAINTENANCE_LATER: "Tra un mese",
        ACTION_TRACK_MAINTENANCE: "Segui manutenzione",
    },
    "de": {
        ACTION_MAINTAINED: "Erledigt",
        ACTION_MAINTENANCE_LATER: "In einem Monat",
        ACTION_TRACK_MAINTENANCE: "Wartung verfolgen",
    },
    "nl": {
        ACTION_MAINTAINED: "Gedaan",
        ACTION_MAINTENANCE_LATER: "Over een maand",
        ACTION_TRACK_MAINTENANCE: "Onderhoud bijhouden",
    },
    "es": {
        ACTION_MAINTAINED: "Hecho",
        ACTION_MAINTENANCE_LATER: "En un mes",
        ACTION_TRACK_MAINTENANCE: "Seguir mantenimiento",
    },
    "fr": {
        ACTION_MAINTAINED: "Fait",
        ACTION_MAINTENANCE_LATER: "Dans un mois",
        ACTION_TRACK_MAINTENANCE: "Suivre l'entretien",
    },
    "pl": {
        ACTION_MAINTAINED: "Zrobione",
        ACTION_MAINTENANCE_LATER: "Za miesiąc",
        ACTION_TRACK_MAINTENANCE: "Śledź konserwację",
    },
    "zh": {ACTION_MAINTAINED: "已完成", ACTION_MAINTENANCE_LATER: "一个月后", ACTION_TRACK_MAINTENANCE: "跟踪维护"},
    "hi": {
        ACTION_MAINTAINED: "हो गया",
        ACTION_MAINTENANCE_LATER: "एक महीने में",
        ACTION_TRACK_MAINTENANCE: "रखरखाव ट्रैक करें",
    },
    # codespell:ignore-end
}
# the name of each item, and what its notification says, by the language of Home Assistant as for the buttons
MAINTENANCE_NAMES: Final[dict[str, dict[str, str]]] = {
    "en": {
        "drum_clean": "Drum clean",
        "filter": "Filter clean",
        "lint_filter": "Lint filter clean",
        "machine_clean": "Machine clean",
        "condenser": "Condenser clean",
    },
    # every language but English, which codespell knows nothing of: codespell:ignore-begin
    "it": {
        "drum_clean": "Pulizia del cestello",
        "filter": "Pulizia del filtro",
        "lint_filter": "Pulizia del filtro lanugine",
        "machine_clean": "Pulizia della macchina",
        "condenser": "Pulizia del condensatore",
    },
    "de": {
        "drum_clean": "Trommelreinigung",
        "filter": "Filterreinigung",
        "lint_filter": "Flusensiebreinigung",
        "machine_clean": "Maschinenreinigung",
        "condenser": "Kondensatorreinigung",
    },
    "nl": {
        "drum_clean": "Trommel reinigen",
        "filter": "Filter reinigen",
        "lint_filter": "Pluizenfilter reinigen",
        "machine_clean": "Machine reinigen",
        "condenser": "Condensor reinigen",
    },
    "es": {
        "drum_clean": "Limpieza del tambor",
        "filter": "Limpieza del filtro",
        "lint_filter": "Limpieza del filtro de pelusa",
        "machine_clean": "Limpieza de la máquina",
        "condenser": "Limpieza del condensador",
    },
    "fr": {
        "drum_clean": "Nettoyage du tambour",
        "filter": "Nettoyage du filtre",
        "lint_filter": "Nettoyage du filtre à peluches",
        "machine_clean": "Nettoyage de la machine",
        "condenser": "Nettoyage du condenseur",
    },
    "pl": {
        "drum_clean": "Czyszczenie bębna",
        "filter": "Czyszczenie filtra",
        "lint_filter": "Czyszczenie filtra kłaczków",
        "machine_clean": "Czyszczenie urządzenia",
        "condenser": "Czyszczenie skraplacza",
    },
    "zh": {
        "drum_clean": "滚筒清洁",
        "filter": "过滤器清洁",
        "lint_filter": "绒毛过滤器清洁",
        "machine_clean": "机器清洁",
        "condenser": "冷凝器清洁",
    },
    "hi": {
        "drum_clean": "ड्रम की सफ़ाई",
        "filter": "फ़िल्टर की सफ़ाई",
        "lint_filter": "लिंट फ़िल्टर की सफ़ाई",
        "machine_clean": "मशीन की सफ़ाई",
        "condenser": "कंडेंसर की सफ़ाई",
    },
    # codespell:ignore-end
}
MAINTENANCE_MESSAGES: Final[dict[str, dict[str, str]]] = {
    "en": {
        "cycle": "{item}, 1 cycle since the last one",
        "cycles": "{item}, {cycles} cycles since the last one",
        "lifespan": "{item} at {value}%",
    },
    # every language but English, which codespell knows nothing of: codespell:ignore-begin
    "it": {
        "cycle": "{item}, 1 ciclo dall'ultima",
        "cycles": "{item}, {cycles} cicli dall'ultima",
        "lifespan": "{item} al {value}%",
    },
    "de": {
        "cycle": "{item}, 1 Zyklus seit dem letzten Mal",
        "cycles": "{item}, {cycles} Zyklen seit dem letzten Mal",
        "lifespan": "{item} bei {value}%",
    },
    "nl": {
        "cycle": "{item}, 1 cyclus sinds de vorige keer",
        "cycles": "{item}, {cycles} cycli sinds de vorige keer",
        "lifespan": "{item} op {value}%",
    },
    "es": {
        "cycle": "{item}, 1 ciclo desde la última vez",
        "cycles": "{item}, {cycles} ciclos desde la última vez",
        "lifespan": "{item} al {value}%",
    },
    "fr": {
        "cycle": "{item}, 1 cycle depuis la dernière fois",
        "cycles": "{item}, {cycles} cycles depuis la dernière fois",
        "lifespan": "{item} à {value} %",
    },
    "pl": {
        "cycle": "{item}, 1 cykl od ostatniego razu",
        "cycles": "{item}, liczba cykli od ostatniego razu: {cycles}",
        "lifespan": "{item}: {value}%",
    },
    "zh": {
        "cycle": "{item}，距上次已 1 个周期",
        "cycles": "{item}，距上次已 {cycles} 个周期",
        "lifespan": "{item} 剩余 {value}%",
    },
    "hi": {
        "cycle": "{item}, पिछली बार से 1 चक्र",
        "cycles": "{item}, पिछली बार से {cycles} चक्र",
        "lifespan": "{item} {value}% पर",
    },
    # codespell:ignore-end
}

# the text of the Android status bar chip, which shows it in full only up to about 7 characters
PROGRESS_CHIP: Final[str] = "{progress}%"
# a robot vacuum that has stopped where it is, stuck or lifted, and won't go on by itself, by the language of Home
# Assistant as for the buttons, English for any other
# what's known of an appliance and taken of it, in the Capabilities section of its settings, by language: its make and
# model, how well it's supported, and what it goes by and what it does without, so the settings can be chosen knowing
# why. Plain text, as Home Assistant shows a section's description, each line a sentence ended by "next" or "stop"
ABOUT_TEXTS: Final[dict[str, dict[str, str]]] = {
    "en": {
        "next": ". ",
        "stop": ".",
        "header": "{device} through {integration}: {support}",
        "header_plain": "{device}: {support}",
        "supported": "Supported",
        "partial": "Known with gaps",
        "best_effort": "Best effort",
        "partway_on": "Given 30 minutes on its dock to set off again, since it may go back part way through",
        "partway_off": "Over {wait} after it's back on its dock, since it isn't expected to go back part way through",
        "job_on": "“{entity}” says whether it's still cleaning, as through a recharge",
        "job_off": "No sensor of whether it's still cleaning, so a recharge part way through can look like the end",
        "progress_on": "Progress from “{entity}”",
        "progress_off": "No progress reported, so the Live Activity has no bar",
        "faults_on": "Faults from {entities}",
        "faults_off": "No sensors of faults, so none are notified",
        "finish_on": "Time left from “{entity}”",
        "finish_off": "No finish time reported, so no countdown",
        "power": "Running while “{entity}” is above {threshold} W",
    },
    # every language but English, which codespell knows nothing of: codespell:ignore-begin
    "de": {
        "next": ". ",
        "stop": ".",
        "header": "{device} über {integration}: {support}",
        "header_plain": "{device}: {support}",
        "supported": "Unterstützt",
        "partial": "Bekannt, mit Lücken",
        "best_effort": "Nach bestem Bemühen",
        "partway_on": "Hat 30 Minuten an der Station, um wieder loszufahren, da er zwischendurch zurückkehren kann",
        "partway_off": "Fertig {wait} nach der Rückkehr zur Station, da er nicht zwischendurch zurückkehren soll",
        "job_on": "„{entity}“ sagt, ob er noch reinigt, etwa während des Ladens",
        "job_off": "Kein Sensor dafür, ob er noch reinigt, daher kann Laden zwischendurch wie das Ende aussehen",
        "progress_on": "Fortschritt von „{entity}“",
        "progress_off": "Kein Fortschritt gemeldet, daher hat die Live-Aktivität keinen Balken",
        "faults_on": "Störungen von {entities}",
        "faults_off": "Keine Sensoren für Störungen, daher wird keine gemeldet",
        "finish_on": "Restzeit von „{entity}“",
        "finish_off": "Keine Endzeit gemeldet, daher kein Countdown",
        "power": "Läuft, solange „{entity}“ über {threshold} W liegt",
    },
    "fr": {
        "next": ". ",
        "stop": ".",
        "header": "{device} via {integration} : {support}",
        "header_plain": "{device} : {support}",
        "supported": "Pris en charge",
        "partial": "Connu, avec des lacunes",
        "best_effort": "Au mieux",
        "partway_on": "30 minutes sur sa base pour repartir, car il peut y retourner en cours de route",
        "partway_off": "Terminé {wait} après son retour sur la base, car il n'est pas censé y retourner en cours de route",
        "job_on": "« {entity} » indique s'il nettoie encore, par exemple pendant une recharge",
        "job_off": "Aucun capteur indiquant s'il nettoie encore, donc une recharge en cours de route peut ressembler à la fin",
        "progress_on": "Progression d'après « {entity} »",
        "progress_off": "Aucune progression indiquée, donc l'Activité en direct n'a pas de barre",
        "faults_on": "Pannes d'après {entities}",
        "faults_off": "Aucun capteur de panne, donc aucune n'est notifiée",
        "finish_on": "Temps restant d'après « {entity} »",
        "finish_off": "Aucune heure de fin indiquée, donc pas de compte à rebours",
        "power": "En marche tant que « {entity} » dépasse {threshold} W",
    },
    "it": {
        "next": ". ",
        "stop": ".",
        "header": "{device} tramite {integration}: {support}",
        "header_plain": "{device}: {support}",
        "supported": "Supportato",
        "partial": "Noto, con lacune",
        "best_effort": "Al meglio",
        "partway_on": "Ha 30 minuti alla base per ripartire, perché può rientrare a metà pulizia",
        "partway_off": "Finito {wait} dopo il rientro alla base, perché non dovrebbe rientrare a metà pulizia",
        "job_on": "«{entity}» indica se sta ancora pulendo, come durante una ricarica",
        "job_off": "Nessun sensore che indichi se sta ancora pulendo, quindi una ricarica a metà può sembrare la fine",
        "progress_on": "Avanzamento da «{entity}»",
        "progress_off": "Nessun avanzamento indicato, quindi la Live Activity non ha barra",
        "faults_on": "Guasti da {entities}",
        "faults_off": "Nessun sensore di guasti, quindi nessuno viene notificato",
        "finish_on": "Tempo rimanente da «{entity}»",
        "finish_off": "Nessun orario di fine indicato, quindi nessun conto alla rovescia",
        "power": "In funzione finché «{entity}» supera {threshold} W",
    },
    "pl": {
        "next": ". ",
        "stop": ".",
        "header": "{device} przez {integration}: {support}",
        "header_plain": "{device}: {support}",
        "supported": "Obsługiwane",
        "partial": "Znane, z lukami",
        "best_effort": "Na miarę możliwości",
        "partway_on": "Ma 30 minut w stacji, aby znów ruszyć, bo może wracać w trakcie sprzątania",
        "partway_off": "Koniec {wait} po powrocie do stacji, bo nie powinien wracać w trakcie sprzątania",
        "job_on": "„{entity}” mówi, czy wciąż sprząta, np. podczas ładowania",
        "job_off": "Brak czujnika, czy wciąż sprząta, więc ładowanie w trakcie może wyglądać jak koniec",
        "progress_on": "Postęp z „{entity}”",
        "progress_off": "Brak postępu, więc Aktywność na żywo nie ma paska",
        "faults_on": "Usterki z {entities}",
        "faults_off": "Brak czujników usterek, więc żadne nie są zgłaszane",
        "finish_on": "Pozostały czas z „{entity}”",
        "finish_off": "Brak czasu zakończenia, więc brak odliczania",
        "power": "Działa, gdy „{entity}” przekracza {threshold} W",
    },
    "es": {
        "next": ". ",
        "stop": ".",
        "header": "{device} a través de {integration}: {support}",
        "header_plain": "{device}: {support}",
        "supported": "Compatible",
        "partial": "Conocido, con carencias",
        "best_effort": "Lo mejor posible",
        "partway_on": "Tiene 30 minutos en la base para salir de nuevo, ya que puede volver a mitad de la limpieza",
        "partway_off": "Termina {wait} después de volver a la base, ya que no se espera que vuelva a mitad de la limpieza",
        "job_on": "«{entity}» indica si sigue limpiando, como durante una recarga",
        "job_off": "Ningún sensor indica si sigue limpiando, así que una recarga a mitad puede parecer el final",
        "progress_on": "Progreso de «{entity}»",
        "progress_off": "Sin progreso indicado, así que la Actividad en vivo no tiene barra",
        "faults_on": "Averías de {entities}",
        "faults_off": "Sin sensores de averías, así que no se notifica ninguna",
        "finish_on": "Tiempo restante de «{entity}»",
        "finish_off": "Sin hora de fin indicada, así que no hay cuenta atrás",
        "power": "En marcha mientras «{entity}» supera {threshold} W",
    },
    "nl": {
        "next": ". ",
        "stop": ".",
        "header": "{device} via {integration}: {support}",
        "header_plain": "{device}: {support}",
        "supported": "Ondersteund",
        "partial": "Bekend, met hiaten",
        "best_effort": "Naar beste vermogen",
        "partway_on": "Krijgt 30 minuten op het dock om weer te vertrekken, omdat hij tussendoor terug kan gaan",
        "partway_off": "Klaar {wait} na terugkomst op het dock, omdat hij niet tussendoor terug hoort te gaan",
        "job_on": "“{entity}” zegt of hij nog schoonmaakt, zoals tijdens opladen",
        "job_off": "Geen sensor die zegt of hij nog schoonmaakt, dus tussendoor opladen kan op het einde lijken",
        "progress_on": "Voortgang van “{entity}”",
        "progress_off": "Geen voortgang gemeld, dus de Live Activity heeft geen balk",
        "faults_on": "Storingen van {entities}",
        "faults_off": "Geen storingssensoren, dus er worden geen storingen gemeld",
        "finish_on": "Resterende tijd van “{entity}”",
        "finish_off": "Geen eindtijd gemeld, dus geen aftelling",
        "power": "Bezig zolang “{entity}” boven {threshold} W is",
    },
    "hi": {
        "next": "। ",
        "stop": "।",
        "header": "{device}, {integration} के ज़रिए: {support}",
        "header_plain": "{device}: {support}",
        "supported": "समर्थित",
        "partial": "ज्ञात, कुछ कमियों के साथ",
        "best_effort": "यथासंभव",
        "partway_on": "फिर निकलने के लिए डॉक पर 30 मिनट मिलते हैं, क्योंकि यह बीच में लौट सकता है",
        "partway_off": "डॉक पर लौटने के {wait} बाद पूरा, क्योंकि इसके बीच में लौटने की उम्मीद नहीं है",
        "job_on": "“{entity}” बताता है कि यह अभी भी सफ़ाई कर रहा है या नहीं, जैसे चार्जिंग के दौरान",
        "job_off": "यह बताने वाला कोई सेंसर नहीं कि सफ़ाई जारी है, इसलिए बीच में चार्जिंग अंत जैसी लग सकती है",
        "progress_on": "प्रगति “{entity}” से",
        "progress_off": "कोई प्रगति नहीं बताई जाती, इसलिए Live Activity में पट्टी नहीं है",
        "faults_on": "खराबियाँ {entities} से",
        "faults_off": "खराबी का कोई सेंसर नहीं, इसलिए कोई सूचना नहीं भेजी जाती",
        "finish_on": "बचा हुआ समय “{entity}” से",
        "finish_off": "कोई समाप्ति समय नहीं बताया जाता, इसलिए उल्टी गिनती नहीं",
        "power": "जब तक “{entity}” {threshold} W से ऊपर है, चल रहा है",
    },
    "zh": {
        "next": "。",
        "stop": "。",
        "header": "{device}，通过 {integration}：{support}",
        "header_plain": "{device}：{support}",
        "supported": "已支持",
        "partial": "已知，但有缺口",
        "best_effort": "尽力而为",
        "partway_on": "回到基座后有 30 分钟可以再次出发，因为它可能在清扫中途回基座",
        "partway_off": "回到基座 {wait} 后结束，因为预计它不会在清扫中途回基座",
        "job_on": "“{entity}” 表示它是否仍在清扫，例如充电期间",
        "job_off": "没有表示是否仍在清扫的传感器，因此中途充电可能看起来像结束",
        "progress_on": "进度来自 “{entity}”",
        "progress_off": "未报告进度，因此实时活动没有进度条",
        "faults_on": "故障来自 {entities}",
        "faults_off": "没有故障传感器，因此不会通知故障",
        "finish_on": "剩余时间来自 “{entity}”",
        "finish_off": "未报告完成时间，因此没有倒计时",
        "power": "“{entity}” 高于 {threshold} W 时视为运行中",
    },
    # codespell:ignore-end
}

STUCK_MESSAGES: Final[dict[str, str]] = {
    "en": "{name} needs help",
    # every language but English, which codespell knows nothing of: codespell:ignore-begin
    "it": "{name} ha bisogno di aiuto",
    "de": "{name} braucht Hilfe",
    "nl": "{name} heeft hulp nodig",
    "es": "{name} necesita ayuda",
    "fr": "{name} a besoin d'aide",
    "pl": "{name} potrzebuje pomocy",
    "zh": "{name} 需要帮助",
    "hi": "{name} को मदद चाहिए",
    # codespell:ignore-end
}
# the title of a Live Activity with a timer, which iOS shows on the Lock Screen in place of the message
LIVE_TITLE: Final[str] = "{title} · {phase}"
# how long a cycle ran, in hours and minutes, by the language of Home Assistant as for the buttons, English for any
# other
DURATION_HOURS_MINUTES: Final[str] = "hours_minutes"
DURATION_HOURS: Final[str] = "hours"
DURATION_MINUTES: Final[str] = "minutes"
DURATION_FORMATS: Final[dict[str, dict[str, str]]] = {
    "en": {
        DURATION_HOURS_MINUTES: "{hours} h {minutes} min",
        DURATION_HOURS: "{hours} h",
        DURATION_MINUTES: "{minutes} min",
    },
    # every language but English, which codespell knows nothing of: codespell:ignore-begin
    "it": {
        DURATION_HOURS_MINUTES: "{hours} h {minutes} min",
        DURATION_HOURS: "{hours} h",
        DURATION_MINUTES: "{minutes} min",
    },
    "de": {
        DURATION_HOURS_MINUTES: "{hours} Std. {minutes} Min.",
        DURATION_HOURS: "{hours} Std.",
        DURATION_MINUTES: "{minutes} Min.",
    },
    "nl": {
        DURATION_HOURS_MINUTES: "{hours} u {minutes} min",
        DURATION_HOURS: "{hours} u",
        DURATION_MINUTES: "{minutes} min",
    },
    "es": {
        DURATION_HOURS_MINUTES: "{hours} h {minutes} min",
        DURATION_HOURS: "{hours} h",
        DURATION_MINUTES: "{minutes} min",
    },
    "fr": {
        DURATION_HOURS_MINUTES: "{hours} h {minutes} min",
        DURATION_HOURS: "{hours} h",
        DURATION_MINUTES: "{minutes} min",
    },
    "pl": {
        DURATION_HOURS_MINUTES: "{hours} godz. {minutes} min",
        DURATION_HOURS: "{hours} godz.",
        DURATION_MINUTES: "{minutes} min",
    },
    "zh": {
        DURATION_HOURS_MINUTES: "{hours}小时{minutes}分钟",
        DURATION_HOURS: "{hours}小时",
        DURATION_MINUTES: "{minutes}分钟",
    },
    "hi": {
        DURATION_HOURS_MINUTES: "{hours} घंटे {minutes} मिनट",
        DURATION_HOURS: "{hours} घंटे",
        DURATION_MINUTES: "{minutes} मिनट",
    },
    # codespell:ignore-end
}
# between each of the things shown, in the title or the message
LIVE_SEPARATOR: Final[str] = " · "
# what an oven up to heat is doing, and how hot it is
OVEN_MESSAGE: Final[str] = "{program}, {current}{unit}"
SUPERNOTIFY_PRESENT: Final[str] = "Supernotify is installed, so mobile apps will show a Live Activity for each cycle."
SUPERNOTIFY_MISSING: Final[str] = (
    "**Supernotify is not installed.** Only a plain start and end notification can be sent, to every phone with the "
    "Home Assistant app, with no Live Activity. Install Supernotify from Marketplace for the full experience."
)
# an appliance of an integration not yet tried on a real appliance, as it's confirmed to be added
BETA_NOTICE: Final[str] = (
    "\n\n**Support for this appliance through {integration} is in beta**, written from the integration's source "
    "but not yet tried with a real appliance, so notifications may come at the wrong time or not at all. Once its first "
    "cycle is over you'll be asked how it went."
)
# after the name of one wherever it's found or listed, in its entry's title too
BETA_LABEL: Final[str] = " (beta)"
# what the label means, under the appliances found on the first screen, as those are set up with no more asked
BETA_MEANING: Final[str] = (
    "\n\nSupport for an appliance labelled *(beta)* hasn't yet been tried with a real one, so its notifications may come "
    "at the wrong time or not at all. Once its first cycle is over you'll be asked how it went."
)

# activities of a robot vacuum, as Home Assistant has them for every make
VACUUM_CLEANING: Final[str] = "cleaning"
VACUUM_PAUSED: Final[str] = "paused"
VACUUM_RETURNING: Final[str] = "returning"
# back where it started, or stopped by itself, the cleaning being over
VACUUM_DONE: Final[tuple[str, ...]] = ("docked", "idle")
VACUUM_ERROR: Final[str] = "error"
# how long a robot vacuum stays on its dock, having said it was on its way back, before its cleaning is over
VACUUM_SETTLE: Final[int] = 600
# how long one stays on its dock having gone straight there from cleaning, as one does part way through to wash its
# mop or fill its tank, which can take over ten minutes, before its cleaning is over
VACUUM_MIDWAY_SETTLE: Final[int] = 30 * 60
VACUUM_MIDWAY_KIND: Final[str] = "midway"
# seconds after setting off within which being back is taken for an integration that reports a vacuum docked as it
# leaves, as Ecovacs does each time one sets off again after washing its mop, and keeps to that while it cleans
VACUUM_BLIP: Final[float] = 5
VACUUM_BLIP_KIND: Final[str] = "blip"
# how long such a report is left before the cleaning is taken to be over, with nothing else heard from the vacuum
VACUUM_BLIP_SETTLE: Final[int] = 3 * 3600
# how long one stays on its dock once its own progress has reached the end of the cleaning, as Roborock reports it,
# before its cleaning is over, there being no more to set off again for
VACUUM_COMPLETE_SETTLE: Final[int] = 30
VACUUM_COMPLETE_KIND: Final[str] = "complete"
# seconds either side of setting off within which a running sensor of the vacuum's coming on is taken for its cleaning,
# as Roborock's Cleaning is, which stays on through a recharge part way through and goes off only once it's over, where
# its mop drying, also a running sensor, only comes on after
VACUUM_JOB_LEAD: Final[float] = 60
# how long one stays on its dock with that still on, recharging to carry on, before its cleaning is over regardless
VACUUM_HELD_SETTLE: Final[int] = 6 * 3600
VACUUM_HELD_KIND: Final[str] = "held"
# translation keys of the enum sensor that says what a vacuum is doing, as Roborock's Status does, sweeping or
# relocating, which the Live Activity says as it goes as an appliance's stage
VACUUM_STATUS_KEYS: Final[tuple[str, ...]] = ("status",)
# translation keys of the select of how a vacuum cleans, as Roborock's Cleaning mode is, vacuuming or mopping or both,
# which is its program
VACUUM_PROGRAM_KEYS: Final[tuple[str, ...]] = ("cleaning_mode",)
# translation keys of a vacuum's progress, as Roborock's Cleaning progress is, which it leaves at 100 from the cleaning
# before till a moment after setting off
VACUUM_PROGRESS_KEYS: Final[tuple[str, ...]] = ("clean_percent",)
# translation keys of how long a vacuum's cleaning has taken, the area it has cleaned and the room it's in, as Roborock
# has them, shown on its tab of the appliance dashboard
VACUUM_CLEANING_TIME_KEYS: Final[tuple[str, ...]] = ("cleaning_time",)
VACUUM_AREA_KEYS: Final[tuple[str, ...]] = ("cleaning_area",)
VACUUM_ROOM_KEYS: Final[tuple[str, ...]] = ("current_room",)
# translation keys of an image of a vacuum's map, as Roborock's is
VACUUM_MAP_KEYS: Final[tuple[str, ...]] = ("map",)
# cards from the Marketplace the appliance dashboard makes use of where they're installed, by the file each is loaded
# from as a dashboard resource, which is how they're told apart from others of the same element name:
# - Vacuum Card (denysdovhan/vacuum-card) as a vacuum's main card
# - Dreame Vacuum Map Card (noambergauz/dreame-vacuum-map-card) as a Dreame vacuum's, ahead of Vacuum Card
# - Animated Appliance & Energy Cards (skyrotter/ha-appliance-electromenager-cards) as a washer's, dryer's,
#   washer-dryer's, dishwasher's or oven's, whether known by its power or through its integration
CARD_VACUUM: Final[str] = "vacuum-card"
CARD_DREAME: Final[str] = "dreame-vacuum-map-card"
CARD_ELECTROMENAGER: Final[str] = "electromenager-cards"
CUSTOM_CARDS: Final[dict[str, str]] = {
    CARD_VACUUM: "vacuum-card.js",
    CARD_DREAME: "dreame-vacuum-map-card.js",
    CARD_ELECTROMENAGER: "ha-appliance-electromenager-cards.js",
}
# the integration of Dreame's robot vacuums (Tasshack/dreame-vacuum), whose map the Dreame card shows
DREAME_PLATFORM: Final[str] = "dreame_vacuum"
# the Animated Appliance card of each type of appliance it draws
# its robot vacuum, first choice for every vacuum where the cards are installed, so the tabs look and work alike, ahead
# of the Dreame card and Vacuum Card
ELECTROMENAGER_VACUUM_CARD: Final[str] = "appliance-robot-vacuum-solo-card"
ELECTROMENAGER_CARDS: Final[dict[str, str]] = {
    "washer": "appliance-washer-card",
    "dryer": "appliance-dryer-card",
    "washer_dryer": "appliance-washer-dryer-card",
    "dishwasher": "appliance-dishwasher-card",
    "oven": "appliance-oven-card",
}
# the types whose cards take an appliance's Running as `entity` and its To unload as `unload_entity`, and find both on
# its device by their translation keys, an oven's having nothing to unload (skyrotter/ha-appliance-electromenager-cards#1006)
UNLOAD_CARD_TYPES: Final[tuple[str, ...]] = ("washer", "dryer", "washer_dryer", "dishwasher")
# sensors of what's wrong with the vacuum or its dock, by translation key, as Roborock has them
VACUUM_FAULT_KEYS: Final[tuple[str, ...]] = ("vacuum_error", "dock_error")
# or a problem binary sensor whose translation key says it's an error, on while there is one, as the Narwal's Error,
# which can't say what's wrong, so is told by its name. Not one for maintenance due, as the Narwal's Maintenance
# required, which has its reminders, nor one of the dock's own state, as Roborock's Water shortage (#123)
VACUUM_PROBLEM_FAULT_KEY: Final[str] = "error"
# added to the identifier of a vacuum for that of its dock, where that's a device of its own, as Roborock has it
VACUUM_DOCK_SUFFIX: Final[str] = "_dock"
# whether a robot vacuum goes back to its dock part way through a cleaning, to wash its mop, fill or empty a tank,
# empty its bin or recharge, so that back on its dock straight from cleaning may not be the end, unless chosen
# otherwise taken to by its having a dock of its own as a device, or entities whose keys say it has a mop or a water
# tank, as Roborock's clean and dirty water boxes, which are what send one back part way through. Not a dustbin its
# dock empties, as Roborock's Dust collection and Empty dustbin say, which is done once the cleaning is over
CONF_RETURNS_PARTWAY: Final[str] = "returns_partway"
VACUUM_PARTWAY_SIGNS: Final[tuple[str, ...]] = ("mop", "water", "wash", "box")
# statuses of a vacuum going back, or back, part way through, by its status sensor's own keys, as Roborock's, and
# Roomba+'s going back to recharge and carry on
VACUUM_PARTWAY_STATUSES: Final[tuple[str, ...]] = (
    "going_to_wash_the_mop",
    "washing_the_mop",
    "docking_mid_mission",
    "charging_mid_mission",
)
# statuses that say no more than that it's cleaning, as Roomba+'s running, so not shown as what it's doing
VACUUM_STATUSES_NONE: Final[tuple[str, ...]] = ("running",)
# what a robot vacuum can be seen to have from its entities, each making it better told: a running sensor that stays on
# through a recharge part way through, as Roborock's Cleaning, a status that says why it went back, as Roborock's mop
# wash, its own progress, when it will be done, sensors of what's wrong, and a mop, water tank or dock of its own, which
# make it likely to go back part way through. An integration known here expects some of them, and a vacuum without one
# it expects, as a Roborock Q7 or Q10 without Cleaning, is known with gaps
CAPABILITY_RUNNING: Final[str] = "running_sensor"
CAPABILITY_PARTWAY_STATUS: Final[str] = "partway_status"
CAPABILITY_PROGRESS: Final[str] = "progress"
CAPABILITY_FINISH: Final[str] = "finish_time"
CAPABILITY_FAULTS: Final[str] = "faults"
CAPABILITY_PARTWAY_SIGNS: Final[str] = "partway_signs"
VACUUM_CAPABILITIES: Final[tuple[str, ...]] = (
    CAPABILITY_RUNNING,
    CAPABILITY_PARTWAY_STATUS,
    CAPABILITY_PROGRESS,
    CAPABILITY_FINISH,
    CAPABILITY_FAULTS,
    CAPABILITY_PARTWAY_SIGNS,
)
# what a robot vacuum's integration does that can't be seen from its entities, each allowed for unless switched off,
# its integration's profile saying which it has, and all allowed for where nothing is known: reporting it docked for a
# moment as it sets off, as Ecovacs does, keeping its progress at 100 from the cleaning before till a moment after it
# sets off, as Roborock does, and reporting a past error again on reconnecting while it carries on
QUIRK_DOCKED_ON_LEAVING: Final[str] = "docked_on_leaving"
QUIRK_PROGRESS_HELD: Final[str] = "progress_held"
QUIRK_ERROR_REPLAYED: Final[str] = "error_replayed"
VACUUM_QUIRKS: Final[tuple[str, ...]] = (QUIRK_DOCKED_ON_LEAVING, QUIRK_PROGRESS_HELD, QUIRK_ERROR_REPLAYED)
# each quirk's setting, stored only where it's been changed from what its integration has
CONF_QUIRK_PREFIX: Final[str] = "quirk_"
# seconds in error before a vacuum whose integration doesn't report past errors again is stuck, long enough for one
# that reports an error for a moment as it sorts itself out
VACUUM_ERROR_SETTLE: Final[float] = 30

# how well an appliance is supported: its integration, and type of appliance through it, seen to work with a real one,
# known but not yet seen to work, or not known at all and handled as well as can be from what it reports, the last two
# keeping what it does through its first cycles and asking how it went
SUPPORT_SUPPORTED: Final[str] = "supported"
SUPPORT_PARTIAL: Final[str] = "partial"
SUPPORT_BEST_EFFORT: Final[str] = "best_effort"
SUPPORT_LEVELS: Final[tuple[str, ...]] = (SUPPORT_SUPPORTED, SUPPORT_PARTIAL, SUPPORT_BEST_EFFORT)
# nothing wrong, or nothing anyone need do, a low battery being seen to by the vacuum itself
FAULTS_NONE: Final[tuple[str, ...]] = ("none", "ok", "low_battery")
# seconds a fault lasts before it's told, longer than the four minutes a real vacuum reported a past one on reconnecting
FAULT_SETTLE: Final[float] = 300
# what each entity made use of does, by its translation key as Home Connect has it: the state of the cycle, how far
# along it is, when it will finish, and the program
CYCLE_KEY: Final[str] = "operation_state"
PROGRESS_KEY: Final[str] = "program_progress"
FINISH_TIME_KEY: Final[str] = "program_finish_time"
# selects, unlike the others, of the program under way, and of the one chosen, which is all an oven reports
PROGRAM_KEYS: Final[tuple[str, ...]] = ("active_program", "selected_program")
# how long is left, as a duration, for an integration that reports no finish time
REMAINING_TIME_KEY: Final[str] = "remaining_time"
# how long the cycle takes in all, as a duration, from which its progress is worked out where it reports none
TOTAL_TIME_KEY: Final[str] = "total_time"
# or how long it has been going, which with the time left is the same
ELAPSED_TIME_KEY: Final[str] = "elapsed_time"
# seconds between updates of progress worked out from the time, there being no change of the appliance's to go by
PROGRESS_TICK: Final[float] = 60
# what the appliance is doing within its cycle, such as drying then cooling, which Home Connect doesn't report
STAGE_KEY: Final[str] = "stage"
# the same entities as other integrations name them, whichever integration they come from, since it's what an
# entity does that matters, and which entities an appliance has together
ROLE_KEYS: Final[dict[str, str]] = {
    # Samsung washers, dryers and dishwashers, through SmartThings
    **{f"{kind}_machine_state": CYCLE_KEY for kind in ("washer", "dryer", "dishwasher")},
    **{f"{kind}_job_state": STAGE_KEY for kind in ("washer", "dryer", "dishwasher")},
    "completion_time": FINISH_TIME_KEY,
    # and through LocalThings, on the local network
    "machine_state": CYCLE_KEY,
    "progress": STAGE_KEY,
    "progress_percentage": PROGRESS_KEY,
    "finish_time": FINISH_TIME_KEY,
}
# beginnings of translation keys of an entity named per model
ROLE_KEY_PREFIXES: Final[dict[str, str]] = {
    "washer_cycle_table": "selected_program",
    "dryer_cycle_table": "selected_program",
}
# the type of appliance from the beginning of the translation key of any of its entities, for an integration that
# names its entities for the type of appliance
KEY_TYPE_PREFIXES: Final[dict[str, str]] = {"dishwasher_": "dishwasher", "washer_": "washer", "dryer_": "dryer"}
# an oven warming up has no progress of its own, only how hot it is and how hot it's to be
TARGET_TEMPERATURE_KEY: Final[str] = "setpoint_temperature"
CAVITY_TEMPERATURE_KEY: Final[str] = "oven_current_cavity_temperature"
PREHEAT_FINISHED_KEYS: Final[tuple[str, ...]] = ("preheat_finished", "regular_preheat_finished")
FAST_PREHEAT_KEY: Final[str] = "fast_pre_heat"
# domains, by translation key, of each entity of an appliance that's made use of, a program being a select where it
# can be chosen, and only a sensor where it can't
ENTITY_DOMAINS: Final[dict[str, tuple[str, ...]]] = {
    PROGRESS_KEY: ("sensor",),
    STAGE_KEY: ("sensor",),
    FINISH_TIME_KEY: ("sensor",),
    REMAINING_TIME_KEY: ("sensor",),
    TOTAL_TIME_KEY: ("sensor",),
    ELAPSED_TIME_KEY: ("sensor",),
    **dict.fromkeys(PROGRAM_KEYS, ("select", "sensor")),
    TARGET_TEMPERATURE_KEY: ("number",),
    CAVITY_TEMPERATURE_KEY: ("sensor",),
    **dict.fromkeys(PREHEAT_FINISHED_KEYS, ("sensor",)),
    FAST_PREHEAT_KEY: ("switch",),
}
# degrees between Live Activity updates of an oven up to heat, whose temperature never stops wandering
TEMPERATURE_STEP: Final[float] = 5
# seconds before an oven saying it's up to heat is believed, since one switched off says so too, just before it's off
PREHEAT_SETTLE: Final[float] = 3
# an event sensor is `off` until whatever it tells of has happened
STATES_EVENT_ON: Final[tuple[str, ...]] = ("present", "confirmed", "on")

# the states of a cycle, with the words different integrations use for the same thing
STATES_RUN: Final[tuple[str, ...]] = ("run", "active")
# a cycle already under way, so not a new start when `run` follows
STATES_ACTIVE: Final[tuple[str, ...]] = (*STATES_RUN, "pause", "actionrequired")
# the cycle is over, an oven switched off goes straight from `run` to `inactive` without ever being `finished`
STATES_FINISHED: Final[tuple[str, ...]] = ("finished", "inactive", "stop")
# over too unless `run` soon follows, an oven being `ready` for a moment as it starts or has its settings changed
STATES_SETTLING: Final[tuple[str, ...]] = ("ready", "idle")
# stages that mean the cycle is over, though the cycle state may stay running a long while after, as a dryer's does
# while it tumbles its load now and then so it won't crease
STAGES_FINISHED: Final[tuple[str, ...]] = ("finished", "finish", "wrinkle_prevent", "wrinkle_care", "anti_crease")
# stages that say nothing of what it's doing
STAGES_NONE: Final[tuple[str, ...]] = ("none", "idle", "not_running")
# seconds an appliance is left to settle before the cycle is over
CYCLE_SETTLE: Final[float] = 10
# seconds after the cycle starts before it's told of, since an integration may report its program and stage a moment
# after the state of its cycle, as LocalThings does
START_SETTLE: Final[float] = 3
# seconds a Live Activity is left to open before anything more is sent to it, and then only the latest. Until the
# phone has given Home Assistant the new activity's own token, each update is sent as another start, which leaves a
# second activity that nothing ends, or is dropped once iOS has had too many starts. The token has been seen to take
# over two minutes, and if late can replace that of the activity shown, https://github.com/home-assistant/iOS/issues/5972
LIVE_SETTLE: Final[float] = 180
# seconds a quiet Live Activity update waits, and at most, sending only the latest, so what an appliance passes
# through in moments, as a robot vacuum transitioning between rooms, isn't sent at all
LIVE_HOLD: Final[float] = 5
LIVE_HOLD_MAX: Final[float] = 30
# where a cycle under way is kept through a restart of Home Assistant, one store for each appliance
CYCLE_STORE: Final[str] = f"{DOMAIN}.cycle.{{entry_id}}"
CYCLE_STORE_VERSION: Final[int] = 1
# seconds a change waits to be saved, so a few close together are written once
CYCLE_SAVE_DELAY: Final[float] = 1
# hours after which a cycle kept is too old to carry on from, as when Home Assistant has been off since
CYCLE_KEPT_HOURS: Final[float] = 24
# how a cycle's Live Activity was opened, kept with the cycle: through Supernotify's live actions, which tag it their own
# way, or pushed to phones with the appliance's own tag, which only a clear with that tag closes
LIVE_VIA_ACTIONS: Final[str] = "actions"
LIVE_VIA_PUSH: Final[str] = "push"
# the cycle is over without finishing, so the Live Activity goes without an end notification
STATES_ABANDONED: Final[tuple[str, ...]] = ("error", "aborting")

# percentage points between Live Activity updates unless chosen otherwise, since mobile platforms throttle frequent
# ones, and each counts against the daily limit of pushes to a phone
PROGRESS_STEP: Final[int] = 5
# up to here it's only just begun, and may be many minutes getting to the first step, so it's kept closer to the
# appliance, to show that something is happening, unless coarser steps were chosen
PROGRESS_FIRST: Final[int] = 5
PROGRESS_FIRST_STEP: Final[int] = 1
# percentage points between ordinary notifications of progress, where those are asked for
PROGRESS_NOTIFY_STEP: Final[int] = 10
# from here on the end is in sight and the bar is being watched, so it's kept closer to the appliance, by the step
# chosen, each a step that 10 divides into, so the bar still reaches 100
PROGRESS_FINAL: Final[int] = 90
PROGRESS_FINAL_STEPS: Final[dict[int, int]] = {2: 1, 5: 2, 10: 5, 20: 10}
# seconds the finish can move before the Live Activity's countdown is put right, more than the minute a remaining
# time rounds to, so an appliance counting down only has its countdown sent again when it changes its mind, or this
# share of the time left, if more, a few minutes mattering little hours from the end
FINISH_MOVED: Final[float] = 120
FINISH_MOVED_SHARE: Final[float] = 0.05
# an update for nothing but the finish having moved by less than this share of the time left, and no more than the
# most, waits as long since the last update, so an appliance re-estimating its finish all the time, as some washers
# do, can't use up the daily pushes of a phone, the timer counting down on the phone meanwhile
FINISH_SPACING_SHARE: Final[float] = 0.25
FINISH_SPACING_MAX: Final[float] = 15 * 60

MOBILE_PUSH_TRANSPORT: Final[str] = "mobile_push"
# Android notification channel of its own, made with sound on the first notification, since a Live Update in the
# app's default channel arrives without a sound
ANDROID_CHANNEL: Final[str] = "Appliances"
# platform of the notify entities used when there's no Supernotify and none have been chosen
MOBILE_APP_PLATFORM: Final[str] = "mobile_app"

DEFAULT_ICON: Final[str] = "mdi:progress-clock"
TYPE_OVEN: Final[str] = "oven"
TYPE_3D_PRINTER: Final[str] = "3d_printer"
# the type of a Home Connect appliance, by how its programs are named
APPLIANCE_TYPES: Final[dict[str, str]] = {
    "dishcare_dishwasher_program_": "dishwasher",
    "laundry_care_washer_program_": "washer",
    "laundry_care_washer_dryer_program_": "washer_dryer",
    "laundry_care_dryer_program_": "dryer",
    "cooking_oven_program_": TYPE_OVEN,
    "cooking_hob_program_": "hob",
    "cooking_common_program_hood_": "hood",
    "consumer_products_coffee_maker_program_": "coffee_maker",
    "consumer_products_cleaning_robot_program_": "cleaning_robot",
    "heating_ventilation_air_conditioning_air_conditioner_program_": "air_conditioner",
}
TYPE_ICONS: Final[dict[str, str]] = {
    TYPE_3D_PRINTER: "mdi:printer-3d",
    "dishwasher": "mdi:dishwasher",
    "washer": "mdi:washing-machine",
    "washer_dryer": "mdi:washing-machine",
    "dryer": "mdi:tumble-dryer",
    TYPE_OVEN: "mdi:stove",
    "hob": "mdi:pot-steam",
    "hood": "mdi:fan",
    "coffee_maker": "mdi:coffee-maker",
    "cleaning_robot": "mdi:robot-vacuum",
    "air_conditioner": "mdi:air-conditioner",
    # types known only from the name
    "microwave": "mdi:microwave",
    "kettle": "mdi:kettle",
}
# the types whose phases are worth a notification unless it's turned off, an oven up to heat being waited
# for where a dishwasher starting to rinse isn't
PHASES_NOTIFIED: Final[tuple[str, ...]] = (TYPE_OVEN,)
# a power monitor is offered as an appliance when its name says it's one of these, appliances that run in cycles
# worth being told of, where a kettle or a coffee maker is done in a minute or two
CYCLE_TYPES: Final[tuple[str, ...]] = ("dishwasher", "washer", "washer_dryer", "dryer", TYPE_OVEN, TYPE_3D_PRINTER)
# platforms whose power sensors are estimated or worked out from others, so never the appliance's own measurement,
# such as the standby draw Powercalc adds to a smart plug's device
DERIVED_POWER_PLATFORMS: Final[tuple[str, ...]] = (
    "powercalc",
    "template",
    "integration",
    "utility_meter",
    "group",
    "min_max",
    "statistics",
    "derivative",
    "filter",
)
