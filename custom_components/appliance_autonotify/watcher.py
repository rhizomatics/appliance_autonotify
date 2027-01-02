"""Watch one appliance, and notify as its cycle starts, progresses and ends"""

from __future__ import annotations

import asyncio
import hashlib
import logging
from datetime import UTC, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_UNIT_OF_MEASUREMENT,
    CONF_DEVICE_ID,
    CONF_TYPE,
    EVENT_HOMEASSISTANT_STOP,
    PERCENTAGE,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfPower,
    UnitOfTime,
)
from homeassistant.core import CALLBACK_TYPE, Context, Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_translate_state
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import DurationConverter, PowerConverter

from .compat import device_by_identifier
from .const import (
    ABOUT_TEXTS,
    ACTION_FINISHED,
    ACTION_MAINTAINED,
    ACTION_MAINTENANCE_LATER,
    ACTION_REMIND,
    ACTION_SWITCH_OFF,
    ACTION_TITLES,
    ACTION_TRACK_MAINTENANCE,
    ANDROID_BUTTONS,
    ANDROID_CHANNEL,
    AREA_PLACEHOLDER,
    CAPABILITY_FAULTS,
    CAPABILITY_FINISH,
    CAPABILITY_PARTWAY_SIGNS,
    CAPABILITY_PARTWAY_STATUS,
    CAPABILITY_PROGRESS,
    CAPABILITY_RUNNING,
    CAVITY_TEMPERATURE_KEY,
    CONF_CUSTOM_TARGET,
    CONF_DELIVERIES,
    CONF_END_MESSAGE,
    CONF_END_TITLE,
    CONF_GRACE_PERIOD,
    CONF_LIVE_ACTIONS,
    CONF_LIVE_SHOW,
    CONF_LIVE_STEP,
    CONF_LIVE_TIMER,
    CONF_MAINTENANCE,
    CONF_MIN_DURATION,
    CONF_NOTIFY_END,
    CONF_NOTIFY_FAULT,
    CONF_NOTIFY_PHASE,
    CONF_NOTIFY_PROGRESS,
    CONF_NOTIFY_START,
    CONF_OFFLINE_AFTER,
    CONF_POWER_ENTITY,
    CONF_QUIRK_PREFIX,
    CONF_REMINDER,
    CONF_REMINDER_REPEATS,
    CONF_RETURNS_PARTWAY,
    CONF_START_MESSAGE,
    CONF_START_TITLE,
    CONF_SWITCH_ENTITY,
    CONF_SWITCH_OFF_BUTTON,
    CONF_TARGET,
    CONF_TARGETS,
    CONF_THRESHOLD,
    COST_PLACEHOLDER,
    CYCLE_KEPT_HOURS,
    CYCLE_KEY,
    CYCLE_SAVE_DELAY,
    CYCLE_SETTLE,
    CYCLE_STORE,
    CYCLE_STORE_VERSION,
    DEFAULT_GRACE_PERIOD,
    DEFAULT_ICON,
    DEFAULT_MIN_DURATION,
    DEFAULT_REMINDER_REPEATS,
    DEFAULT_SNOOZE,
    DEFAULT_THRESHOLD,
    DEFAULT_TITLE,
    DOMAIN,
    DURATION_PLACEHOLDER,
    ELAPSED_TIME_KEY,
    ENERGY_PLACEHOLDER,
    ENTITY_DOMAINS,
    FAST_PREHEAT_KEY,
    FAULT_SETTLE,
    FAULTS_NONE,
    FINISH_MOVED,
    FINISH_MOVED_SHARE,
    FINISH_SPACING_MAX,
    FINISH_SPACING_SHARE,
    FINISH_TIME_KEY,
    LIVE_DEFAULTS,
    LIVE_HOLD,
    LIVE_HOLD_MAX,
    LIVE_SEPARATOR,
    LIVE_SETTLE,
    LIVE_SHOW_PHASE,
    LIVE_SHOW_PROGRAM,
    LIVE_SHOW_STATE,
    LIVE_TITLE,
    LIVE_TITLE_ROOM,
    LIVE_VIA_ACTIONS,
    LIVE_VIA_PUSH,
    MAINTENANCE_ACTION_TITLES,
    MOBILE_ACTION_EVENT,
    MOBILE_APP_PLATFORM,
    MOBILE_PUSH_TRANSPORT,
    NAME_PLACEHOLDER,
    NOTIFICATION_TEXTS,
    OVEN_MESSAGE,
    PHASES_NOTIFIED,
    PREHEAT_FINISHED_KEYS,
    PREHEAT_SETTLE,
    PROGRAM_KEYS,
    PROGRAM_PLACEHOLDER,
    PROGRESS_CHIP,
    PROGRESS_FINAL,
    PROGRESS_FINAL_STEPS,
    PROGRESS_FIRST,
    PROGRESS_FIRST_STEP,
    PROGRESS_KEY,
    PROGRESS_NOTIFY_STEP,
    PROGRESS_STEP,
    PROGRESS_TICK,
    QUIRK_DOCKED_ON_LEAVING,
    QUIRK_ERROR_REPLAYED,
    QUIRK_PROGRESS_HELD,
    REMAINING_TIME_KEY,
    STAGE_KEY,
    STAGES_FINISHED,
    STAGES_NONE,
    START_SETTLE,
    START_TIME_PLACEHOLDER,
    STATES_ABANDONED,
    STATES_ACTIVE,
    STATES_EVENT_ON,
    STATES_FINISHED,
    STATES_RUN,
    STATES_SETTLING,
    STUCK_MESSAGES,
    SUMMARY_SEPARATOR,
    SUPERNOTIFY_DOMAIN,
    SUPPORT_BEST_EFFORT,
    SUPPORT_PARTIAL,
    SUPPORT_SUPPORTED,
    TARGET_TEMPERATURE_KEY,
    TEMPERATURE_STEP,
    TEXT_END,
    TEXT_FAST_PREHEAT,
    TEXT_OFFLINE,
    TEXT_ONLINE,
    TEXT_PREHEAT,
    TEXT_PREHEATED,
    TEXT_PREHEATING,
    TEXT_PROGRESS,
    TEXT_START,
    TOTAL_TIME_KEY,
    TYPE_DISCOVERY,
    TYPE_ICONS,
    TYPE_VACUUM,
    VACUUM_AREA_KEYS,
    VACUUM_BLIP,
    VACUUM_BLIP_KIND,
    VACUUM_BLIP_SETTLE,
    VACUUM_CLEANING,
    VACUUM_COMPLETE_KIND,
    VACUUM_COMPLETE_SETTLE,
    VACUUM_DOCK_SUFFIX,
    VACUUM_DONE,
    VACUUM_ERROR,
    VACUUM_ERROR_SETTLE,
    VACUUM_FAULT_KEYS,
    VACUUM_HELD_KIND,
    VACUUM_HELD_SETTLE,
    VACUUM_JOB_LEAD,
    VACUUM_MIDWAY_KIND,
    VACUUM_MIDWAY_SETTLE,
    VACUUM_PARTWAY_SIGNS,
    VACUUM_PARTWAY_STATUSES,
    VACUUM_PAUSED,
    VACUUM_PROBLEM_FAULT_KEY,
    VACUUM_PROGRAM_KEYS,
    VACUUM_PROGRESS_KEYS,
    VACUUM_QUIRKS,
    VACUUM_RETURNING,
    VACUUM_SETTLE,
    VACUUM_STATUS_KEYS,
    VACUUM_STATUSES_NONE,
)
from .dashboards import tap_url
from .device import appliance_entities, source_device
from .discovery import companions, cycle_entities, device_type, integration_name, is_cycle_entity, role_key
from .maintenance import DATA_MAINTENANCE, MaintenanceItem, MaintenanceTracker, maintenance_items, translated
from .platforms import GENERIC, PlatformProfile, profile_for
from .repairs import async_forget_no_targets, async_report_no_targets
from .supernotify_api import (
    deliveries_by_transport,
    live_actions_available,
    source_available,
    supernotify_available,
    tracker_available,
)
from .title import entry_name
from .totals import (
    CycleTotals,
    area_reading,
    counts_program,
    energy_entity_id,
    energy_price,
    energy_reading,
    format_area,
    format_cost,
    format_duration,
    format_energy,
    format_time,
)
from .trace import CycleTrace, async_ask_feedback
from .words import name_type

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine, Mapping
    from datetime import datetime

    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)


def _later(context: Context) -> Context:
    """A context of its own for what a timer sets off, leading back to whatever set the timer"""
    return Context(parent_id=context.id)


def _time(value: object) -> datetime | None:
    """A time as kept, or None where there's none"""
    return dt_util.parse_datetime(value) if isinstance(value, str) else None


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _float(state: State | None) -> float | None:
    """A state as a number, or None where it isn't one, as when unavailable"""
    try:
        return float(state.state) if state is not None else None
    except ValueError:
        return None


def _totals_kept(totals: CycleTotals) -> dict[str, Any]:
    """What the last cycle came to, as kept through a restart for its reminders"""
    return {
        "started": _iso(totals.started),
        "duration": totals.duration.total_seconds() if totals.duration is not None else None,
        "energy": totals.energy,
        "cost": totals.cost,
        "area": totals.area,
    }


def _kept_totals(kept: object) -> CycleTotals:
    if not isinstance(kept, dict):
        return CycleTotals()
    duration = kept.get("duration")
    return CycleTotals(
        _time(kept.get("started")),
        timedelta(seconds=duration) if isinstance(duration, (int, float)) else None,
        kept.get("energy") if isinstance(kept.get("energy"), (int, float)) else None,
        kept.get("cost") if isinstance(kept.get("cost"), (int, float)) else None,
        kept.get("area") if isinstance(kept.get("area"), (int, float)) else None,
    )


def _filled(line: str, values: Mapping[str, str]) -> str:
    """A line of a notification with its placeholders filled in, leaving out each part of it, between separators, that
    had a placeholder and is left with nothing to say, so its emoji goes with it"""
    parts = line.split(SUMMARY_SEPARATOR.strip())
    kept = []
    for part in parts:
        written = part
        for placeholder, value in values.items():
            written = written.replace(placeholder, value)
        if any(c.isalnum() for c in written) or not any(p in part for p in values):
            kept.append(written)
    if len(kept) == len(parts):
        # nothing left out, so the line as it was written
        return SUMMARY_SEPARATOR.strip().join(kept)
    return SUMMARY_SEPARATOR.join(" ".join(part.split()) for part in kept if part.strip())


def _seconds_to(due: datetime) -> float:
    """Seconds till a time, none if it's already past"""
    return max(0.0, (due - dt_util.utcnow()).total_seconds())


class ApplianceWatcher:
    """The notifications of a cycle, for subclasses that know when one starts and ends"""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.name: str = entry_name(entry)
        self.tag: str = f"appliance_{entry.entry_id}"
        # the end has a tag of its own, so it can be cleared or told again without touching a Live Activity
        self.end_tag: str = f"{self.tag}_end"
        # the type of appliance, such as `washer`, from its name until the appliance itself says
        self.appliance_type: str | None = name_type(hass, self.name)
        self.icon: str = self._name_icon()
        self.cycle_entity_id: str | None = None
        # by translation key, whichever of those made use of the appliance has
        self.entity_ids: dict[str, str] = {}
        # the same, of the same appliance through another integration, for while the first can't be heard from
        self.fallback_cycle_entity_id: str | None = None
        self.fallback_ids: dict[str, str] = {}
        self.notify_start: bool = entry.options.get(CONF_NOTIFY_START, False)
        self.notify_end: bool = entry.options.get(CONF_NOTIFY_END, True)
        self.notify_progress: bool = entry.options.get(CONF_NOTIFY_PROGRESS, False)
        self.live_timer: bool = entry.options.get(CONF_LIVE_TIMER, LIVE_DEFAULTS[CONF_LIVE_TIMER])
        self.live_show: list[str] = list(entry.options.get(CONF_LIVE_SHOW, LIVE_DEFAULTS[CONF_LIVE_SHOW]))
        # early access: the Live Activity through Supernotify's live actions, and whether this cycle's has been started
        self.live_actions: bool = entry.options.get(CONF_LIVE_ACTIONS, LIVE_DEFAULTS[CONF_LIVE_ACTIONS])
        step = int(entry.options.get(CONF_LIVE_STEP, LIVE_DEFAULTS[CONF_LIVE_STEP]))
        self.progress_step: int = step if step in PROGRESS_FINAL_STEPS else PROGRESS_STEP
        self._live_started: bool = False
        # how this cycle's Live Activity was opened, not known for one kept by a version that didn't keep it
        self._live_via: str | None = None
        # what the live actions were last given, so an update need only say what has changed
        self._live_fields: dict[str, Any] = {}
        # the state last shown on the Live Activity, so it's brought up to date as the appliance pauses and carries on
        self.state_shown: str | None = None
        # the program last known, since an appliance may no longer report one by the time its end is told
        self.last_program: str = ""
        # the program of the cycle just over, kept for its reminders, since an appliance may by then have gone back
        # to the program it starts on, as a Samsung dryer does
        self.program_kept: bool = False
        # whether phases are notified unless chosen otherwise, None for an appliance that reports none
        self.phase_default: bool | None = None
        self.notify_phase: bool = False
        # the entities that show what it's doing, told of each change
        self._listeners: list[Callable[[], None]] = []
        self._running: bool = False
        # from the end of a finished cycle until it's seen to, by Finished on a phone or its To unload switched off
        self.to_unload: bool = False
        # the progress last sent, rounded down to the step it was sent for
        self.last_progress_mark: int = 0
        # the finish last sent to the Live Activity, which the appliance may put back as it goes, as a dryer does
        self.last_finish: datetime | None = None
        # and when, to space out updates sent only because the finish has moved
        self._finish_told: datetime | None = None
        # one notification at a time, so a progress update can't overtake the end and reopen the Live Activity
        self._sending: asyncio.Lock = asyncio.Lock()
        # the quiet Live Activity update waiting to be sent, the latest asked for, since when one has been waiting,
        # and till when none is sent at all, while the Live Activity opens
        self._live_pending: tuple[str, Context] | None = None
        self._live_waiting: datetime | None = None
        self._live_opening: datetime | None = None
        self._cancel_live: CALLBACK_TYPE | None = None
        # what the Live Activity was last sent quietly, so the same isn't sent again, Supernotify's own duplicate
        # check being off for these
        self._live_sent: tuple[str, str, dict[str, Any]] | None = None
        entry.async_on_unload(self._stop_live)
        self.reminder: float = entry.options.get(CONF_REMINDER, 0)
        self.reminder_repeats: int = int(entry.options.get(CONF_REMINDER_REPEATS, DEFAULT_REMINDER_REPEATS))
        # the smart plug to switch off from the end notification, which only a power monitored appliance has
        self.switch_entity_id: str | None = None
        self._reminders_sent: int = 0
        self._cancel_reminder: CALLBACK_TYPE | None = None
        # the end of the cycle, waiting to see that the appliance doesn't carry on
        self._cancel_end: CALLBACK_TYPE | None = None
        # when the cycle under way started, not known of one already under way when first watched
        self.started_at: datetime | None = None
        # when the cycle under way began, which for an appliance on a smart plug is when it first drew power rather
        # than once it had for long enough to count, and when it stopped, if it has, while waiting to see it doesn't
        # carry on
        self.cycle_started: datetime | None = None
        self.cycle_stopped: datetime | None = None
        # the energy meter of the appliance, where it has one, and its reading as the cycle began
        self._energy_entity_id: str | None = None
        self._energy_start: float | None = None
        # it stopped while Home Assistant was off, at a time there's no knowing
        self._stop_unseen: bool = False
        # what the last cycle came to, for its end and its reminders
        self.totals: CycleTotals = CycleTotals()
        # when the end waited for is due, and the next reminder of it, kept so neither is lost to a restart
        self._end_due: datetime | None = None
        self._reminder_due: datetime | None = None
        # the cycle as kept through a restart of Home Assistant: what was found from before it, what was last kept,
        # and what is to be written, None till anything has changed
        self._store: Store[dict[str, Any]] = Store(
            hass, CYCLE_STORE_VERSION, CYCLE_STORE.format(entry_id=entry.entry_id)
        )
        self._restored: dict[str, Any] = {}
        self._lost: bool = False
        # minutes the appliance must be unavailable before it's told of as offline, none unless chosen, and since when
        # it has been, and whether that's been told, to tell it's back
        self.offline_after: float = float(entry.options.get(CONF_OFFLINE_AFTER) or 0)
        self.offline_since: datetime | None = None
        self.offline_told: bool = False
        self._cancel_offline: CALLBACK_TYPE | None = None
        self.offline_tag: str = f"{self.tag}_offline"
        # sensors of what's wrong with the appliance, by translation key, and the fault of each that's been told
        self.fault_ids: dict[str, str] = {}
        # what it can be seen to have, and its integration's quirks, as allowed for, and as they'd be unless switched,
        # where these are known for its type of appliance
        self.capabilities: frozenset[str] = frozenset()
        self.quirks: dict[str, bool] = {}
        self.quirk_defaults: dict[str, bool] = {}
        self._faults_told: dict[str, str] = {}
        self._kept: dict[str, Any] = {}
        self._written: dict[str, Any] | None = None
        # whether maintenance is tracked, None until it's been asked for or turned down
        self.maintenance: bool | None = entry.options.get(CONF_MAINTENANCE)
        # the items there are to track, whether or not they are, so tracking is only offered where there's something
        self.maintenance_items: list[MaintenanceItem] = []
        # tracking offered on the end notification of the cycle just over
        self._offering: bool = False
        # the integration the appliance comes through, and what it does, kept while that's yet to be tried
        self.profile: PlatformProfile = GENERIC
        # its integration's domain, whether or not it's known here
        self.platform: str | None = None
        # and that of each cycle state entity, from either integration for the same appliance
        self._cycle_profiles: dict[str, PlatformProfile] = {}
        self.trace: CycleTrace | None = None

    @property
    def running(self) -> bool:
        """Whether a cycle is under way, as worked out from the appliance, pauses and the grace period included"""
        return self._running

    @running.setter
    def running(self, running: bool) -> None:
        if running == self._running:
            return
        self._running = running
        if running:
            # the next cycle under way, so whatever was left from the last has been seen to
            self.to_unload = False
        self._changed()

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Told of each change to whether it's running or to unload, returning what stops it being told"""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _changed(self) -> None:
        for listener in list(self._listeners):
            listener()

    async def async_load(self) -> None:
        """What was kept of the cycle before Home Assistant restarted, unless too old to carry on from, as when it
        has been off for a day"""
        kept = await self._store.async_load() or {}
        saved_at = _time(kept.get("saved_at"))
        if saved_at is not None and (dt_util.utcnow() - saved_at).total_seconds() < CYCLE_KEPT_HOURS * 3600:
            self._restored = kept
            self._kept = {key: value for key, value in kept.items() if key != "saved_at"}
        elif kept.get("running"):
            # a cycle too old to carry on from, whose Live Activity nothing else would close
            self._lost = True
        # written straight away, rather than a moment later, as the appliance is unloaded or Home Assistant stops
        self.entry.async_on_unload(self._flush)
        self.entry.async_on_unload(self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._stopping))

    @callback
    def _restore(self) -> bool:
        """Carry on from what was kept before a restart, saying whether a cycle was under way"""
        kept = self._restored
        self.last_program = kept.get("program") or ""
        self.program_kept = bool(kept.get("program_kept"))
        self.started_at = _time(kept.get("started_at"))
        # what the totals of the cycle are reckoned from
        totals = kept.get("totals")
        if not isinstance(totals, dict):
            # kept by a version that didn't keep them, so timed from when it was said to start, with nothing metered
            totals = {"started": kept.get("started_at")}
        self.cycle_started = _time(totals.get("started"))
        self.cycle_stopped = _time(totals.get("stopped"))
        energy_entity = totals.get("energy_entity")
        self._energy_entity_id = energy_entity if isinstance(energy_entity, str) else None
        energy_start = totals.get("energy_start")
        self._energy_start = float(energy_start) if isinstance(energy_start, (int, float)) else None
        self._stop_unseen = bool(totals.get("stop_unseen"))
        # and what the cycle just over came to, for its reminders
        self.totals = _kept_totals(totals.get("last"))
        self._reminders_sent = int(kept.get("reminders_sent") or 0)
        self._offering = bool(kept.get("offering")) and self.maintenance is None
        if (due := _time(kept.get("reminder_due"))) is not None:
            # told straight away if it fell due while Home Assistant was off, once however long that was
            self._remind_at(due, Context())
        via = kept.get("live_via")
        self._live_via = via if via in (LIVE_VIA_ACTIONS, LIVE_VIA_PUSH) else None
        running = bool(kept.get("running"))
        if running:
            _LOGGER.debug(
                "APPLIANCES %s carrying on a cycle kept from before the restart, started %s, Live Activity through %s",
                self.name,
                kept.get("started_at"),
                self._live_via or "not known",
            )
        return running

    async def async_close_lost(self) -> None:
        """Close the Live Activity of a cycle kept from before Home Assistant restarted that was too old to carry on
        with, as when it was off for a day, unless another has started since, with no end to tell"""
        if not self._lost or self.running:
            return
        self._lost = False
        _LOGGER.info("APPLIANCES %s closing the Live Activity of a cycle too old to carry on with", self.name)
        title = self._text(CONF_END_TITLE, DEFAULT_TITLE)
        message = self._text(CONF_END_MESSAGE, self._texts[TEXT_END])
        await self._tell_ended(False, title, message, Context(), finished=False)
        # and forgotten, so it isn't closed again at the next start, what was kept being other than what's now kept
        self._kept = {"lost": True}
        self._save()

    def _phase_data(self) -> dict[str, Any]:
        """How far the cycle has got, as only some kinds of appliance know"""
        return {}

    def _worth_keeping(self) -> bool:
        return self.running or self._end_due is not None or self._reminder_due is not None

    @callback
    def _save(self) -> None:
        """Keep the cycle through a restart, written a moment later so that changes close together are written once"""
        data: dict[str, Any] = {}
        if self._worth_keeping():
            data = {
                "running": self.running,
                "started_at": _iso(self.started_at),
                "program": self.last_program,
                "program_kept": self.program_kept,
                "end_due": _iso(self._end_due),
                "reminder_due": _iso(self._reminder_due),
                "reminders_sent": self._reminders_sent,
                # the offer to track maintenance, still made by the reminders of the end it was made on
                "offering": self._offering,
                "live_via": self._live_via,
                "phase": self._phase_data(),
                "totals": {
                    "started": _iso(self.cycle_started),
                    "stopped": _iso(self.cycle_stopped),
                    "energy_entity": self._energy_entity_id,
                    "energy_start": self._energy_start,
                    "stop_unseen": self._stop_unseen,
                    "last": _totals_kept(self.totals),
                },
            }
        if self.offline_since is not None:
            # kept whether or not a cycle is, to tell it's back however long it's been
            data["offline"] = {"since": _iso(self.offline_since), "told": self.offline_told}
        if self._faults_told:
            # so as not told again, and cleared once put right
            data["faults"] = dict(self._faults_told)
        if data == self._kept:
            return
        self._kept = data
        # with when it was kept, to know whether it's too old to carry on from
        written = data | {"saved_at": dt_util.utcnow().isoformat()} if data else {}
        self._written = written
        self._store.async_delay_save(lambda: written, CYCLE_SAVE_DELAY)

    async def _flush(self) -> None:
        if self._written is not None:
            await self._store.async_save(self._written)

    async def _stopping(self, event: Event) -> None:
        await self._flush()

    @callback
    def async_start(self) -> None:
        raise NotImplementedError

    def _health_entity_ids(self) -> list[str]:
        """What says whether the appliance can be reached: its cycle state, through either integration"""
        return [e for e in (self.cycle_entity_id, self.fallback_cycle_entity_id) if e]

    @callback
    def _unreachable(self) -> bool:
        """Unavailable through every integration it's known by, as when it has lost its network or been switched
        off at the wall"""
        states = [state for e in self._health_entity_ids() if (state := self.hass.states.get(e)) is not None]
        return bool(states) and all(state.state == STATE_UNAVAILABLE for state in states)

    @callback
    def async_watch_health(self) -> None:
        """Tell when the appliance has been unavailable for longer than chosen, and when it's back, if chosen"""
        kept: dict[str, Any] = self._restored.get("offline") or {}
        if not self.offline_after or not (entity_ids := self._health_entity_ids()):
            return
        self.offline_since = _time(kept.get("since"))
        self.offline_told = bool(kept.get("told"))
        # kept on, what was kept having been written over as the appliance started
        self._save()
        self.entry.async_on_unload(async_track_state_change_event(self.hass, entity_ids, self._availability_changed))
        self.entry.async_on_unload(self._stop_offline_wait)
        self.entry.async_create_background_task(
            self.hass, self._availability_now(Context()), f"{DOMAIN} availability {self.name}"
        )

    async def _availability_changed(self, event: Event[EventStateChangedData]) -> None:
        await self._availability_now(event.context)

    async def _availability_now(self, context: Context) -> None:
        if self._unreachable():
            if self.offline_since is None:
                states = [state for e in self._health_entity_ids() if (state := self.hass.states.get(e)) is not None]
                self.offline_since = max(state.last_changed for state in states)
                self._save()
            if not self.offline_told and self._cancel_offline is None:
                due = self.offline_since + timedelta(minutes=self.offline_after)
                self._cancel_offline = async_call_later(self.hass, _seconds_to(due), self._offline_due)
            return
        self._stop_offline_wait()
        since, told = self.offline_since, self.offline_told
        if since is None:
            return
        self.offline_since, self.offline_told = None, False
        self._save()
        if told:
            took = format_duration(self.hass, dt_util.utcnow() - since)
            await self._tell_health(self._texts[TEXT_ONLINE].format(name=self.name, duration=took), context)

    async def _offline_due(self, now: datetime) -> None:
        self._cancel_offline = None
        if self.offline_told or self.offline_since is None or not self._unreachable():
            return
        self.offline_told = True
        self._save()
        since = format_time(self.offline_since)
        await self._tell_health(self._texts[TEXT_OFFLINE].format(name=self.name, since=since), Context())

    @callback
    def _stop_offline_wait(self) -> None:
        if self._cancel_offline is not None:
            self._cancel_offline()
            self._cancel_offline = None

    async def _tell_health(self, message: str, context: Context) -> None:
        """Offline, or back, with a tag of its own, so being back takes the place of being offline"""
        title = self._text(CONF_START_TITLE, DEFAULT_TITLE)
        _LOGGER.info("APPLIANCES %s", message)
        async with self._sending:
            if supernotify_available(self.hass):
                await self._supernotify(
                    message,
                    title,
                    context,
                    resend=True,
                    extra_data={"notification_icon": self.icon, "mobile_push_notification_tag": self.offline_tag},
                    actions=await self._tap_actions(),
                )
            else:
                await self._send_message(message, title, context)

    @property
    def beta(self) -> bool:
        """Whether its type of appliance is yet to be seen to work through its integration"""
        return self.profile.beta_for(self.appliance_type)

    @property
    def support(self) -> str:
        """How well it's supported: seen to work, known through its integration but not yet seen to, or through an
        integration not known here at all"""
        if self.profile is GENERIC:
            return SUPPORT_BEST_EFFORT
        return SUPPORT_PARTIAL if self.beta else SUPPORT_SUPPORTED

    def about(self) -> str:
        """What's known of the appliance and taken of it, in plain text for the Capabilities section of its settings: its
        make and model, how well it's supported, and what it goes by and does without"""
        texts = translated(self.hass, ABOUT_TEXTS)
        header = texts["header"] if self.platform else texts["header_plain"]
        lines = [
            header.format(
                device=self._about_device(),
                integration=integration_name(self.hass, self.platform),
                support=texts[self.support],
            )
        ]
        lines += self._about_lines(texts)
        return texts["next"].join(lines) + texts["stop"]

    def _about_device(self) -> str:
        """The appliance's make and model, as its integration has them, or else its name"""
        device = source_device(self.hass, self.entry)
        found = [part for part in (device.manufacturer, device.model) if part] if device is not None else []
        return " ".join(found) or self.name

    def _about_lines(self, texts: Mapping[str, str]) -> list[str]:
        finish = self._about_entity(FINISH_TIME_KEY) or self._about_entity(REMAINING_TIME_KEY)
        return [
            self._about_progress(texts),
            texts["finish_on"].format(entity=finish) if finish else texts["finish_off"],
        ]

    def _about_progress(self, texts: Mapping[str, str]) -> str:
        progress = self._about_entity(PROGRESS_KEY)
        return texts["progress_on"].format(entity=progress) if progress else texts["progress_off"]

    def _about_entity(self, key: str) -> str | None:
        """The name of the entity made use of for something, through either integration"""
        entity_id = self.entity_ids.get(key) or self.fallback_ids.get(key)
        return self._entity_name(entity_id) if entity_id else None

    def _entity_name(self, entity_id: str) -> str:
        state = self.hass.states.get(entity_id)
        return state.name if state is not None else entity_id

    async def async_start_trace(self) -> None:
        """Keep what an appliance not yet seen to work through its integration does through its first cycles"""
        if self.support == SUPPORT_SUPPORTED:
            return
        trace = CycleTrace(self.hass, self.entry.entry_id)
        await trace.async_load()
        self.trace = trace
        if (unsubscribe := trace.async_start(self._traced_roles())) is not None:
            self.entry.async_on_unload(unsubscribe)

    def _traced_roles(self) -> dict[str, str]:
        """The entities made use of, by entity id, with what each is made use of for"""
        return {}

    @property
    def _tracker(self) -> MaintenanceTracker | None:
        return self.hass.data.get(DATA_MAINTENANCE)

    @callback
    def async_start_maintenance(self) -> None:
        """The items for the type of appliance, and those its integration reports the life of, tracked once asked for"""
        self.maintenance_items = maintenance_items(
            self.hass, self.appliance_type, self.entry.data.get(CONF_DEVICE_ID), self.entry.options
        )
        if self.maintenance:
            self._track_maintenance()

    @callback
    def _track_maintenance(self) -> None:
        tracker = self._tracker
        if tracker is None or not self.maintenance_items:
            return
        tracker.async_register(self.entry.entry_id, self.name, self.maintenance_items, self._part_due)
        self.entry.async_on_unload(partial(tracker.async_unregister, self.entry.entry_id))
        if not any(
            entry.data.get(CONF_TYPE) == TYPE_DISCOVERY and not entry.disabled_by
            for entry in self.hass.config_entries.async_entries(DOMAIN)
        ):
            _LOGGER.warning(
                "APPLIANCES Maintenance of %s is tracked, but without the Automatic discovery entry there's no list of it",
                self.name,
            )

    @callback
    def _part_due(self, item: MaintenanceItem) -> None:
        """A part fallen due between cycles, told of straight away"""
        if (tracker := self._tracker) is not None:
            self.entry.async_create_task(self.hass, self._tell_maintenance(tracker, item, Context()))

    @callback
    def async_listen_for_actions(self) -> None:
        """Answer the buttons on the end notification"""
        self.entry.async_on_unload(self.hass.bus.async_listen(MOBILE_ACTION_EVENT, self._action_pressed))
        self.entry.async_on_unload(self._stop_reminding)

    def _keep_running(self) -> None:
        self.cycle_stopped = None
        self._end_due = None
        if self._cancel_end is not None:
            self._cancel_end()
            self._cancel_end = None

    def _totals_device_id(self) -> str | None:
        """The device whose energy meter tells what a cycle used"""
        return self.entry.data.get(CONF_DEVICE_ID)

    @callback
    def _cycle_began(self) -> None:
        """Note when the cycle began, and the energy meter's reading, to tell what it came to once it's over"""
        if self.cycle_started is not None:
            return
        self.cycle_started = dt_util.utcnow()
        self.cycle_stopped = None
        self._energy_entity_id = energy_entity_id(self.hass, self._totals_device_id())
        self._energy_start = energy_reading(self.hass, self._energy_entity_id)

    @callback
    def _cycle_forgotten(self) -> None:
        """Not a cycle after all, or one over and summed up"""
        self.cycle_started = None
        self.cycle_stopped = None
        self._stop_unseen = False

    async def _sum_up(self) -> None:
        """What the cycle just over came to, nothing being known of one already under way as Home Assistant started"""
        totals = CycleTotals()
        if (started := self.cycle_started) is not None:
            # up to when it stopped, not when that was believed, and not known if that was while Home Assistant was off
            duration = None if self._stop_unseen else (self.cycle_stopped or dt_util.utcnow()) - started
            used = cost = None
            end = energy_reading(self.hass, self._energy_entity_id)
            if end is not None and counts_program(self.hass, self._energy_entity_id):
                # what the program used, whatever it said as it began, which may have been the program before
                used = end
            elif self._energy_start is not None and end is not None and end >= self._energy_start:
                # and nothing to tell if the meter was reset part way through
                used = end - self._energy_start
            if used is not None and (price := await energy_price(self.hass)) is not None:
                cost = used * price
            totals = CycleTotals(started, duration, used, cost, self._area_cleaned())
        self.totals = totals
        self._cycle_forgotten()

    def _area_cleaned(self) -> float | None:
        """The area the cycle covered, in m², for a subclass whose appliance reports one"""
        return None

    @callback
    def _end_at(
        self, due: datetime, then: Callable[[Context, datetime], Coroutine[Any, Any, None]], context: Context
    ) -> None:
        """Wait to see that the appliance doesn't carry on, till a time kept through a restart"""
        self._end_due = due
        self._cancel_end = async_call_later(self.hass, _seconds_to(due), partial(then, context))

    @callback
    def _end_waited(self) -> None:
        self._cancel_end = None
        self._end_due = None

    def _name_icon(self) -> str:
        return TYPE_ICONS.get(name_type(self.hass, self.name) or "", DEFAULT_ICON)

    def _mark(self, progress: int) -> int:
        """The progress rounded down to the step it's sent for"""
        step = self.progress_step
        if progress < PROGRESS_FIRST and step <= PROGRESS_STEP:
            step = PROGRESS_FIRST_STEP
        elif progress >= PROGRESS_FINAL:
            step = PROGRESS_FINAL_STEPS[step]
        return progress - progress % step

    async def _progress_changed(self, event: Event[EventStateChangedData]) -> None:
        await self._progress_now(event.context)

    async def _progress_tick(self, now: datetime) -> None:
        await self._progress_now(Context())

    def _finish_moved(self) -> bool:
        """Whether the appliance has put its finish back or forward since the Live Activity was told it, which would
        otherwise count down to a time gone by, a finish only now known coming soon enough with what's next to tell"""
        finish_time = self._finish_time()
        if finish_time is None or self.last_finish is None:
            return False
        left = max((finish_time - dt_util.utcnow()).total_seconds(), 0)
        moved = abs((finish_time - self.last_finish).total_seconds())
        if moved < max(FINISH_MOVED, left * FINISH_MOVED_SHARE):
            return False
        # a small move not so soon after the last update, however often it moves, and a large one, as a dryer putting
        # its finish back near the end, straight away, its countdown otherwise running out
        spacing = min(left * FINISH_SPACING_SHARE, FINISH_SPACING_MAX)
        return (
            moved >= spacing
            or self._finish_told is None
            or (dt_util.utcnow() - self._finish_told).total_seconds() >= spacing
        )

    async def _progress_now(self, context: Context) -> None:
        if not self.running:
            return
        progress = self._progress()
        mark = None if progress is None else self._mark(progress)
        moved = self._finish_moved()
        if not moved and (mark is None or mark <= self.last_progress_mark):
            return
        # the first reading only fills in the Live Activity, coming straight after the start notification, as do
        # the steps between those notified and the smaller ones towards the end, and a finish put back, which may
        # take the bar back with it, to climb again from there
        step = PROGRESS_NOTIFY_STEP
        ordinary = mark is not None and self.notify_progress and mark // step > max(self.last_progress_mark, 0) // step
        if mark is not None:
            self.last_progress_mark = mark
        live = supernotify_available(self.hass)
        if not live and not ordinary:
            return
        async with self._sending:
            if not self.running:
                # the cycle ended while this waited its turn
                return
            message = (
                self._progress_message(progress)
                if progress is not None
                else self._text(CONF_START_MESSAGE, self._texts[TEXT_START])
            )
            if live and not ordinary:
                # the bar already shows how far along it is, so there's room to say what it's doing
                message = self._phase() or message
            await self._tell(message, ordinary, context, resend=True)

    async def _started(self, context: Context) -> None:
        self.program_kept = False
        self._cycle_began()
        # nothing yet to tell of this one
        self.totals = CycleTotals()
        self.started_at = dt_util.utcnow()
        # the last cycle's reminders are no use once the next one is under way
        self._stop_reminding()
        self._live_via = LIVE_VIA_ACTIONS if self._live_actions else LIVE_VIA_PUSH
        self._save()
        async with self._sending:
            self._stop_live()
            self._live_sent = None
            self._live_opening = None
            self._live_started = False
            # resent, since to Supernotify a second cycle soon after the first is a repeat to be dropped
            await self._tell(
                self._text(CONF_START_MESSAGE, self._texts[TEXT_START]),
                self.notify_start,
                context,
                resend=True,
                at_once=True,
            )
            # whatever comes next waits, the first progress being only moments behind the start, which Supernotify's
            # live actions do for themselves
            if not self._live_actions:
                self._live_opening = dt_util.utcnow() + timedelta(seconds=LIVE_SETTLE)

    async def _tell(
        self, message: str, ordinary: bool, context: Context, resend: bool = False, at_once: bool = False
    ) -> None:
        """Notify of a cycle under way, either everywhere or with no more than its Live Activity brought up to date,
        which waits to send only the latest unless it's the start"""
        # a Live Activity keeps the title it started with
        title = self._text(CONF_START_TITLE, DEFAULT_TITLE)
        self.state_shown = self._state_shown()
        if not supernotify_available(self.hass):
            if ordinary:
                await self._send_message(message, title, context)
            return
        self.last_finish = self._finish_time()
        self._finish_told = dt_util.utcnow()
        if ordinary:
            # everywhere, opening or updating the Live Activity on phones as it goes, and not what was sent quietly
            self._live_sent = None
            if not self._live_actions:
                await self._supernotify(
                    message,
                    title,
                    context,
                    resend=resend,
                    extra_data=self._live_data(),
                    actions=await self._tap_actions(),
                )
                return
            # with the live actions, the Live Activity is no part of the notification, and is brought up to date below
            await self._supernotify(message, title, context, resend=resend, actions=await self._tap_actions())
        self._live_pending = (message, context)
        now = dt_util.utcnow()
        if at_once:
            due = now
        else:
            self._live_waiting = self._live_waiting or now
            due = min(now + timedelta(seconds=LIVE_HOLD), self._live_waiting + timedelta(seconds=LIVE_HOLD_MAX))
            if self._live_opening is not None:
                due = max(due, self._live_opening)
        self._stop_live(forget=False)
        if due <= now:
            await self._tell_live()
        else:
            self._cancel_live = async_call_later(self.hass, (due - now).total_seconds(), self._live_due)

    async def _live_due(self, now: datetime) -> None:
        self._cancel_live = None
        async with self._sending:
            if self.running:
                await self._tell_live()

    async def _tell_live(self) -> None:
        """The latest quiet update of the Live Activity, as things are now, unless it's what was sent last"""
        pending, self._live_pending, self._live_waiting = self._live_pending, None, None
        if pending is None:
            return
        message, context = pending
        data = self._live_data()
        fallback = None
        if self._live_actions:
            # the bar already shows how far along it is, so the message says what it's doing, or failing that, what it
            # started with
            fallback = self._text(CONF_START_MESSAGE, self._texts[TEXT_START])
            message = self._phase() or fallback
        title, message = self._live_title(
            self._text(CONF_START_TITLE, DEFAULT_TITLE), message, timer="when" in data, fallback=fallback
        )
        if (title, message, data) == self._live_sent:
            return
        self._live_sent = (title, message, data)
        if self._live_actions:
            await self._tell_live_action(title, message, data, context)
            return
        # with nothing to hear, and nothing sent anywhere but to phones
        await self._supernotify(
            message,
            title,
            context,
            mobile_only=True,
            extra_data=data | {"silent": True, "alert_once": True},
            # iOS forgets where a tap goes unless told again on every update
            actions=await self._tap_actions(),
        )

    @callback
    def _stop_live(self, forget: bool = True) -> None:
        """No quiet update sent later, and none left to send unless only put off"""
        if self._cancel_live is not None:
            self._cancel_live()
            self._cancel_live = None
        if forget:
            self._live_pending = None
            self._live_waiting = None

    def _live_title(self, title: str, message: str, timer: bool, fallback: str | None = None) -> tuple[str, str]:
        """The title of a quiet Live Activity update, and its message. With a timer there's no message on the iOS Lock
        Screen, so what's shown goes in the title, as much as there's room for, leaving out the program first and then
        the phase, and the message has the progress in its place, or the fallback where there is one. With no timer the
        message has it all"""
        if not timer:
            return title, message
        details = [detail for detail in self._details() if detail not in title]
        while (
            len(details) > 1
            and len(LIVE_TITLE.format(title=title, phase=LIVE_SEPARATOR.join(details))) > LIVE_TITLE_ROOM
        ):
            details.pop(0)
        if not details:
            return title, message
        if message == self._phase():
            if fallback is not None:
                message = fallback
            elif (progress := self._progress()) is not None:
                message = self._progress_message(progress)
        return LIVE_TITLE.format(title=title, phase=LIVE_SEPARATOR.join(details)), message

    async def _ended(self, finished: bool, context: Context) -> None:
        self.last_program = self._program() or self.last_program
        self.program_kept = True
        await self._sum_up()
        title = self._text(CONF_END_TITLE, DEFAULT_TITLE)
        message = self._text(CONF_END_MESSAGE, self._texts[TEXT_END])
        notify = finished and self.notify_end
        _LOGGER.debug("APPLIANCES %s cycle over, finished: %s, notified: %s", self.name, finished, notify)
        if finished:
            # to unload, whether or not its end is notified, as a dashboard card shows it
            self.to_unload = True
            self._changed()
        self._save()
        if self.trace is not None and self.trace.async_cycle_ended(finished):
            async_ask_feedback(
                self.hass,
                self.entry.entry_id,
                self.name,
                integration_name(self.hass, self.platform),
                self.profile.issue_url,
                best_effort=self.support == SUPPORT_BEST_EFFORT,
            )
        await self._tell_ended(notify, title, message, context, finished=finished)
        if finished:
            await self._maintenance_due(context)

    async def _tell_ended(
        self, notify: bool, title: str, message: str, context: Context, finished: bool = True
    ) -> None:
        async with self._sending:
            # an update sent after the end would open the Live Activity again
            self._stop_live()
            self._live_opening = None
            if not supernotify_available(self.hass):
                if notify:
                    await self._send_message(message, title, context)
                return
            if self._live_actions:
                # finished, the Live Activity shows the end for a moment, unless the notification below tells it, and
                # aborted it's closed straight away
                end: dict[str, Any] = dict(self._live_tracker)
                if notify:
                    end["grace_period"] = 0
                elif finished:
                    # what the cycle came to being for the end notification, not the Live Activity
                    summary = self._text(CONF_END_MESSAGE, self._texts[TEXT_END], summary=False)
                    end |= {"title": title, "message": summary}
                await self._live_action("live_end", end, context)
                self._live_started = False
                await self._clear_pushed_live(context)
            else:
                # closing the Live Activity is not a notification in itself, so the end is told separately
                await self._supernotify(
                    message,
                    title,
                    context,
                    mobile_only=True,
                    extra_data={"mobile_push_notification_tag": self.tag, "mobile_push_clear_notification": True},
                )
            if notify:
                tracker = self._tracker
                # offered once, so anyone who'd want it needn't go looking, and nobody's bothered who wouldn't
                self._offering = (
                    tracker is not None
                    and self.maintenance is None
                    and bool(self.maintenance_items)
                    and not tracker.offered(self.entry.entry_id)
                )
                # the same end message as the last cycle would otherwise be dropped as a duplicate
                await self._tell_end(context, resend=True)
                if tracker is not None and self._offering:
                    tracker.async_mark_offered(self.entry.entry_id)
                self._reminders_sent = 0
                if self.reminder:
                    self._remind_in(self.reminder, context)

    async def _maintenance_due(self, context: Context) -> None:
        """Another cycle counted, and each item it has made due told of, the once"""
        tracker = self._tracker
        if tracker is None or not tracker.tracked(self.entry.entry_id):
            return
        for item in tracker.async_cycle_ended(self.entry.entry_id):
            await self._tell_maintenance(tracker, item, context)

    def _maintenance_tag(self, item: MaintenanceItem) -> str:
        # short, a part's key being its entity id, and iOS keeping only 64 bytes of a tag
        return f"{self.tag}_maintenance_{hashlib.sha256(item.key.encode()).hexdigest()[:8]}"

    async def _tell_maintenance(self, tracker: MaintenanceTracker, item: MaintenanceItem, context: Context) -> None:
        message = tracker.message(self.entry.entry_id, item)
        if not supernotify_available(self.hass):
            await self._send_message(message, self.name, context)
            return
        titles = translated(self.hass, MAINTENANCE_ACTION_TITLES)
        actions = [
            {"action": f"{button}{self.entry.entry_id}_{item.key}", "title": titles[button]}
            for button in (ACTION_MAINTAINED, ACTION_MAINTENANCE_LATER)
        ]
        async with self._sending:
            await self._supernotify(
                message,
                self.name,
                context,
                resend=True,
                actions=actions + await self._tap_actions(),
                extra_data={
                    "notification_icon": "mdi:wrench-clock",
                    "mobile_push_notification_tag": self._maintenance_tag(item),
                },
            )

    async def _maintenance_pressed(self, action: str, context: Context) -> bool:
        """The buttons of the notification of an item due, and the one offering to track maintenance at all"""
        if action == f"{ACTION_TRACK_MAINTENANCE}{self.entry.entry_id}":
            # once only, a press left on an old notification not undoing it being turned off since
            if self.entry.options.get(CONF_MAINTENANCE) is None:
                self.maintenance = True
                # nor offered again by its reminders
                self._offering = False
                # tracked from now without a reload, which would drop the reminders of the end just told
                self._track_maintenance()
                self.hass.config_entries.async_update_entry(
                    self.entry, options=dict(self.entry.options) | {CONF_MAINTENANCE: True}
                )
            return True
        tracker = self._tracker
        for button in (ACTION_MAINTAINED, ACTION_MAINTENANCE_LATER):
            prefix = f"{button}{self.entry.entry_id}_"
            if tracker is None or not action.startswith(prefix):
                continue
            item = tracker.item(self.entry.entry_id, action.removeprefix(prefix))
            if item is None:
                return True
            if button == ACTION_MAINTAINED:
                await tracker.async_done(self.entry.entry_id, item.key, context)
            else:
                tracker.async_snooze(self.entry.entry_id, item.key)
            await self._supernotify(
                self.name,
                self.name,
                context,
                mobile_only=True,
                extra_data={
                    "mobile_push_notification_tag": self._maintenance_tag(item),
                    "mobile_push_clear_notification": True,
                },
            )
            return True
        return False

    async def _tell_end(self, context: Context, resend: bool = False) -> None:
        """The end, with buttons to say the appliance has been seen to, to be reminded later, or to switch it off, and
        spoken without what the cycle came to, which is no use read out by a voice assistant"""
        await self._supernotify(
            self._text(CONF_END_MESSAGE, self._texts[TEXT_END]),
            self._text(CONF_END_TITLE, DEFAULT_TITLE),
            context,
            resend=resend,
            spoken=self._text(CONF_END_MESSAGE, self._texts[TEXT_END], summary=False),
            actions=self._end_actions() + await self._tap_actions(),
            extra_data={"notification_icon": self.icon, "mobile_push_notification_tag": self.end_tag},
        )

    def _end_actions(self) -> list[dict[str, str]]:
        titles = ACTION_TITLES.get(self.hass.config.language.split("-")[0], ACTION_TITLES["en"])
        buttons = [ACTION_FINISHED, ACTION_REMIND] + ([ACTION_SWITCH_OFF] if self._switchable() else [])
        if self._offering and len(buttons) >= ANDROID_BUTTONS:
            # Android shows only 3, so in place of Remind Later on the one notification it's offered on
            buttons.remove(ACTION_REMIND)
        actions = [{"action": f"{button}{self.entry.entry_id}", "title": titles[button]} for button in buttons]
        if self._offering:
            track = translated(self.hass, MAINTENANCE_ACTION_TITLES)[ACTION_TRACK_MAINTENANCE]
            actions.append({"action": f"{ACTION_TRACK_MAINTENANCE}{self.entry.entry_id}", "title": track})
        return actions

    def _switchable(self) -> bool:
        """Whether there's a smart plug to switch off, one chosen and since removed not being offered"""
        return self.switch_entity_id is not None and self.hass.states.get(self.switch_entity_id) is not None

    def _snooze_minutes(self) -> int:
        return int(self.reminder or DEFAULT_SNOOZE)

    @callback
    def _remind_in(self, minutes: float, context: Context) -> None:
        self._remind_at(dt_util.utcnow() + timedelta(minutes=minutes), context)

    @callback
    def _remind_at(self, due: datetime, context: Context) -> None:
        self._stop_reminding()
        self._reminder_due = due
        self._cancel_reminder = async_call_later(self.hass, _seconds_to(due), partial(self._remind, context))
        self._save()

    @callback
    def _stop_reminding(self) -> None:
        self._reminder_due = None
        if self._cancel_reminder is not None:
            self._cancel_reminder()
            self._cancel_reminder = None

    async def _remind(self, context: Context, now: datetime) -> None:
        self._cancel_reminder = None
        self._reminder_due = None
        self._reminders_sent += 1
        # Supernotify would drop the same message again as a duplicate
        await self._tell_end(_later(context), resend=True)
        if self.reminder and self._reminders_sent < self.reminder_repeats:
            self._remind_in(self.reminder, context)
        self._save()

    async def async_seen_to(self, context: Context) -> None:
        """The cycle just over seen to, by Finished on a phone or its To unload switched off, wherever that was done:
        no more reminders, and its end notification cleared from every phone"""
        self._stop_reminding()
        if self.to_unload:
            self.to_unload = False
            self._changed()
        self._save()
        if not supernotify_available(self.hass):
            return
        await self._supernotify(
            self._text(CONF_END_MESSAGE, self._texts[TEXT_END]),
            self._text(CONF_END_TITLE, DEFAULT_TITLE),
            context,
            mobile_only=True,
            extra_data={"mobile_push_notification_tag": self.end_tag, "mobile_push_clear_notification": True},
        )

    async def _action_pressed(self, event: Event) -> None:
        action = str(event.data.get("action") or "")
        if await self._maintenance_pressed(action, event.context):
            return
        if action == f"{ACTION_FINISHED}{self.entry.entry_id}":
            await self.async_seen_to(event.context)
        elif action == f"{ACTION_REMIND}{self.entry.entry_id}":
            self._remind_in(self._snooze_minutes(), event.context)
        elif action == f"{ACTION_SWITCH_OFF}{self.entry.entry_id}" and self._switchable():
            if self.running:
                # a button left from the last cycle, pressed once the next one has started
                _LOGGER.warning("APPLIANCES %s is running again, so it was left switched on", self.name)
                return
            try:
                await self.hass.services.async_call(
                    "switch", "turn_off", {ATTR_ENTITY_ID: self.switch_entity_id}, blocking=True, context=event.context
                )
            except HomeAssistantError:
                _LOGGER.exception("APPLIANCES Switching off %s failed", self.name)

    @property
    def _texts(self) -> Mapping[str, str]:
        """The texts of notifications in the language of Home Assistant"""
        return translated(self.hass, NOTIFICATION_TEXTS)

    def _text(self, key: str, default: str, summary: bool = True) -> str:
        """The text chosen for a notification, filled in, and without what the cycle came to where there's to be no
        summary, as at the end of a Live Activity"""
        text = str(self.entry.options.get(key) or default).replace(NAME_PLACEHOLDER, self.name)
        values: dict[str, str] = {}
        totals = self.totals
        if START_TIME_PLACEHOLDER in text:
            # the cycle under way, else the last one
            started = self.cycle_started or totals.started
            values[START_TIME_PLACEHOLDER] = format_time(started) if started else ""
        if DURATION_PLACEHOLDER in text:
            values[DURATION_PLACEHOLDER] = (
                "" if totals.duration is None or not summary else format_duration(self.hass, totals.duration)
            )
        for placeholder, amount, written in (
            (ENERGY_PLACEHOLDER, totals.energy, format_energy),
            (COST_PLACEHOLDER, totals.cost, format_cost),
            (AREA_PLACEHOLDER, totals.area, format_area),
        ):
            if placeholder in text:
                # nothing to say of less than a meter can count, rather than none used, or nothing to pay
                counted = summary and amount is not None and round(amount, 2) > 0
                values[placeholder] = written(self.hass, amount or 0) if counted else ""
        if PROGRAM_PLACEHOLDER in text:
            if not self.program_kept:
                self.last_program = self._program() or self.last_program
            values[PROGRAM_PLACEHOLDER] = self.last_program
        if not values:
            return text
        lines = text.split("\n")
        filled = [_filled(line, values) for line in lines]
        # a line of nothing but a placeholder left empty and its emoji goes, rather than the emoji alone
        kept = [
            line
            for line, before in zip(filled, lines, strict=True)
            if any(c.isalnum() for c in line) or not any(p in before for p in values)
        ]
        # closing up the gaps left where there's nothing to say, line by line
        return "\n".join(" ".join(line.split()) for line in "\n".join(kept).strip().split("\n"))

    def _state(self, key: str) -> State | None:
        """The state of one of the appliance's entities, where it has the entity and its state is known, or failing
        that the same entity through another integration"""
        for ids in (self.entity_ids, self.fallback_ids):
            if (state := self._known(ids.get(key))) is not None:
                return state
        return None

    def _known(self, entity_id: str | None) -> State | None:
        state = self.hass.states.get(entity_id) if entity_id else None
        return None if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE) else state

    def _cycle_value(self, state: State | None) -> str | None:
        """A state of the cycle as every integration has it, by the integration whose state it is"""
        if state is None:
            return None
        return self._cycle_profiles.get(state.entity_id, self.profile).cycle_state(state.state)

    def _cycle_state(self) -> State | None:
        """The state of the cycle, from another integration for the same appliance while the first doesn't know it"""
        return self._known(self.cycle_entity_id) or self._known(self.fallback_cycle_entity_id)

    def _number(self, key: str) -> float | None:
        state = self._state(key)
        try:
            return float(state.state) if state is not None else None
        except ValueError:
            return None

    def _progress(self) -> int | None:
        progress = self._number(PROGRESS_KEY)
        return self._timed_progress() if progress is None else int(progress)

    def _progress_message(self, progress: int) -> str:
        return self._texts[TEXT_PROGRESS].format(progress=progress)

    def _phase(self) -> str | None:
        """What the appliance is doing, to say alongside a bar that already shows how far along it is"""
        return LIVE_SEPARATOR.join(self._details()) or None

    def _details(self) -> list[str]:
        """Whichever of the program, the phase and the state are chosen to be shown and are reported, leaving out any
        that says no more than one before it, as a vacuum's status of returning home does after its returning"""
        shown: list[str] = []
        for key, detail in (
            (LIVE_SHOW_PROGRAM, self._program()),
            (LIVE_SHOW_PHASE, self._stage()),
            (LIVE_SHOW_STATE, self._state_shown()),
        ):
            if key not in self.live_show or not detail:
                continue
            if any(detail.casefold() in other.casefold() or other.casefold() in detail.casefold() for other in shown):
                continue
            shown.append(detail)
        return shown

    def _stage(self) -> str | None:
        """The phase of the cycle the appliance is in, where its integration tells, for a subclass to work out where
        its integration tells it some other way"""
        stage = self._state(STAGE_KEY)
        return self._translated(stage) if stage is not None and stage.state not in STAGES_NONE else None

    def _state_shown(self) -> str | None:
        """The state of the cycle, where it says more than that it's running, such as paused"""
        state = self._cycle_state()
        value = self._cycle_value(state)
        if state is None or value in STATES_RUN or value not in STATES_ACTIVE:
            return None
        return self._translated(state)

    async def _tell_state(self, context: Context) -> None:
        """Bring the Live Activity up to date with the state, as it pauses or carries on, if it's shown"""
        if LIVE_SHOW_STATE not in self.live_show or self._state_shown() == self.state_shown:
            return
        if not supernotify_available(self.hass):
            return
        async with self._sending:
            if self.running:
                # as a progress update would say it, so the state it no longer has isn't left showing
                progress = self._progress()
                message = self._phase() or (
                    self._progress_message(progress)
                    if progress is not None
                    else self._text(CONF_START_MESSAGE, self._texts[TEXT_START])
                )
                await self._tell(message, False, context, resend=True)

    def _program_state(self) -> State | None:
        """The program under way, or failing that the one chosen, where the appliance reports either"""
        return next((state for key in PROGRAM_KEYS if (state := self._state(key)) is not None), None)

    def _program(self) -> str | None:
        """The program as Home Assistant shows it"""
        state = self._program_state()
        return self._translated(state) if state is not None else None

    def _seconds(self, key: str) -> float | None:
        """A duration the appliance reports, in whatever unit of time, in seconds"""
        state = self._state(key)
        value = self._number(key)
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT, UnitOfTime.SECONDS) if state is not None else None
        if value is None or unit not in DurationConverter.VALID_UNITS:
            return None
        return DurationConverter.convert(value, unit, UnitOfTime.SECONDS)

    def _timed_progress(self) -> int | None:
        """How far along the cycle is by the time it has left of the time it takes, or of the time it has taken and
        has left, for an appliance that reports those but not its progress"""
        finish_time = self._finish_time()
        if finish_time is None:
            return None
        now = dt_util.utcnow()
        left = (finish_time - now).total_seconds()
        total = self._seconds(TOTAL_TIME_KEY)
        if total is None and (elapsed := self._seconds(ELAPSED_TIME_KEY)) is not None:
            total = elapsed + max(left, 0)
        elif total is not None and self.started_at is not None:
            # the time it said it would take, unless it's since put its finish back and will take longer, as a dryer
            # does that finds its load still damp, and keeps the total it first said
            total = max(total, (now - self.started_at).total_seconds() + max(left, 0))
        if not total or total <= 0:
            return None
        return int(min(max(100 * (1 - left / total), 0), 100))

    def _finish_time(self) -> datetime | None:
        """When the cycle will finish, as the appliance says, or as long from now as it says is left"""
        state = self._state(FINISH_TIME_KEY)
        if state is not None and (finish_time := dt_util.parse_datetime(state.state)) is not None:
            return finish_time
        seconds = self._seconds(REMAINING_TIME_KEY)
        if seconds is None or seconds <= 0:
            return None
        # to the nearest minute, so the countdown stays put from one update to the next unless the appliance has
        # changed its mind
        finish = (dt_util.utcnow() + timedelta(seconds=seconds)).timestamp()
        return dt_util.utc_from_timestamp(round(finish / 60) * 60)

    def _translated(self, state: State) -> str:
        """A state as Home Assistant shows it, in its language"""
        entity = er.async_get(self.hass).async_get(state.entity_id)
        if entity is None:
            return state.state
        return async_translate_state(
            self.hass, state.state, state.domain, entity.platform, entity.translation_key, None
        )

    async def _tap_actions(self) -> list[dict[str, str]]:
        """Where a tap on the notification goes, if a dashboard has been chosen, as a notification level action
        that Supernotify sends as `url` to iOS and `clickAction` to Android"""
        url = await tap_url(self.hass, self.entry, self.name)
        return [{"level": "notification", "uri": url}] if url else []

    def _live_data(self) -> dict[str, Any]:
        """Live Activity fields for the mobile app, leaving out whatever the appliance isn't reporting"""
        data: dict[str, Any] = {
            "mobile_push_notification_tag": self.tag,
            "live_update": True,
            "notification_icon": self.icon,
            # Android only, iOS ignores them: a channel of its own so the start sounds, and kept when tapped as
            # a Live Activity is, since otherwise the next update brings it back as a new, sounding, notification
            "channel": ANDROID_CHANNEL,
            "importance": "high",
            "sticky": True,
        }
        progress = self._progress()
        if progress is not None:
            data["progress"] = progress
            data["progress_max"] = 100
        finish_time = self._finish_time()
        if finish_time is not None and self.live_timer:
            data["chronometer"] = True
            data["when"] = int(finish_time.timestamp())
        elif progress is not None:
            # the Android status bar chip shows this in place of the time left, so only with no time to show, and
            # short, since a longer text leaves the chip with only its icon
            data["critical_text"] = PROGRESS_CHIP.format(progress=progress)
        return data

    @property
    def _live_actions(self) -> bool:
        """Whether the Live Activity goes through Supernotify's live actions, which own its opening, updating and
        closing, as chosen and where Supernotify has them"""
        return self.live_actions and live_actions_available(self.hass)

    @property
    def _live_tracker(self) -> dict[str, str]:
        """What ties the live actions of a cycle together: a device Home Assistant keeps unique, which does one thing
        at a time. The entry's own device for the appliance, or where there's none, as before a device belonged to a
        single config entry, the one it's watched through, and failing both, its tag"""
        own = dr.async_entries_for_config_entry(dr.async_get(self.hass), self.entry.entry_id)
        device = own[0] if own else source_device(self.hass, self.entry)
        return {"tracker_device_id": device.id} if device is not None else {"tracker_id": self.tag}

    def _source_entity_id(self) -> str | None:
        """The entity that best stands for the appliance: what says it's running"""
        return self.cycle_entity_id or self.fallback_cycle_entity_id

    def _source(self) -> dict[str, Any]:
        """What sent a notification or started a Live Activity, and what it's about, as Supernotify keeps in its
        archive and `live_status`, and gives its conditions, from v2.22.0, and never sends on to a phone"""
        if not source_available(self.hass):
            return {}
        source: dict[str, str] = {"integration": DOMAIN, "name": self.name}
        if entity_id := self._source_entity_id():
            source["entity_id"] = entity_id
        return {"source": source}

    async def _tell_live_action(self, title: str, message: str, data: dict[str, Any], context: Context) -> None:
        """The Live Activity as it is now, through Supernotify's live actions, started if it's yet to be this cycle,
        from what the mobile app would otherwise have been sent"""
        fields: dict[str, Any] = {"title": title, "message": message, "icon": self.icon}
        if "progress" in data:
            fields["progress"] = data["progress"]
        if "when" in data:
            fields["finish_at"] = dt_util.utc_from_timestamp(data["when"]).astimezone(UTC).isoformat()
        if url := await tap_url(self.hass, self.entry, self.name):
            fields["url"] = url
        if self._live_started:
            # Supernotify keeps the rest
            changed = {k: v for k, v in fields.items() if self._live_fields.get(k) != v}
            if changed and await self._live_action("live_update", self._live_tracker | changed, context):
                self._live_fields |= changed
            return
        start = self._live_tracker | fields | self._source()
        if target := self.entry.options.get(CONF_TARGET):
            start["target"] = target
        self._live_started = await self._live_action("live_start", start, context)
        self._live_fields = fields if self._live_started else {}
        if self._live_started:
            await self._clear_pushed_live(context)

    async def _clear_pushed_live(self, context: Context) -> None:
        """Clear the Live Activity pushed to phones with the appliance's own tag, where this cycle's was opened that way
        or may have been, now the live actions have it, as when the cycle began before an upgrade that brought them,
        which otherwise stays on phones beside theirs, and after it (#107)"""
        if self._live_via == LIVE_VIA_ACTIONS:
            return
        _LOGGER.debug("APPLIANCES %s clearing a Live Activity pushed with its own tag", self.name)
        self._live_via = LIVE_VIA_ACTIONS
        self._save()
        await self._supernotify(
            self._text(CONF_START_MESSAGE, self._texts[TEXT_START]),
            self._text(CONF_START_TITLE, DEFAULT_TITLE),
            context,
            mobile_only=True,
            # not dropped as a repeat of the start, which says the same
            resend=True,
            extra_data={"mobile_push_notification_tag": self.tag, "mobile_push_clear_notification": True},
        )

    async def _live_action(self, action: str, data: dict[str, Any], context: Context) -> bool:
        try:
            await self.hass.services.async_call(SUPERNOTIFY_DOMAIN, action, data, blocking=True, context=context)
        except HomeAssistantError:
            _LOGGER.exception("APPLIANCES Supernotify %s failed for %s", action, self.name)
            return False
        return True

    async def _supernotify(
        self,
        message: str,
        title: str,
        context: Context,
        mobile_only: bool = False,
        resend: bool = False,
        extra_data: dict[str, Any] | None = None,
        actions: list[dict[str, str]] | None = None,
        spoken: str | None = None,
        tracked: bool = True,
    ) -> None:
        data: dict[str, Any] = {"message": message, "title": title} | self._source()
        if tracked and not mobile_only and tracker_available(self.hass):
            tag = (extra_data or {}).get("mobile_push_notification_tag", self.tag)
            # where a notification can be replaced, as on a TV, the end takes the place of the start and its progress,
            # while phones go by the tag, as the end must outlive the Live Activity there
            data["tracker_id"] = self.tag if tag == self.end_tag else tag
            # a browser otherwise replaces one without a sound, and all of these are to be heard
            extra_data = (extra_data or {}) | {"html5_renotify": True}
        if spoken and spoken != message:
            # what's read out by a voice assistant, Supernotify's own since v2.8.0
            data["spoken_message"] = spoken
        if actions:
            data["actions"] = actions
        if resend:
            # Supernotify's duplicate check ignores digits, so would drop progress updates as repeats
            data["force_resend"] = True
        deliveries: list[str] = list(self.entry.options.get(CONF_DELIVERIES) or [])
        try:
            if mobile_only:
                mobile = (await deliveries_by_transport(self.hass, context)).get(MOBILE_PUSH_TRANSPORT, [])
                deliveries = [d for d in mobile if not deliveries or d in deliveries]
                if not deliveries:
                    _LOGGER.warning(
                        "APPLIANCES No mobile push delivery found for %s, Live Activity not updated", self.name
                    )
                    return
                data["delivery_selection"] = "fixed"
                data["force_resend"] = True
            elif deliveries:
                data["delivery_selection"] = "explicit"
            if deliveries:
                data["delivery"] = deliveries
            for key in (CONF_TARGET, CONF_CUSTOM_TARGET):
                if value := self.entry.options.get(key):
                    data[key] = value
            if extra_data:
                data["extra_data"] = extra_data
            await self.hass.services.async_call(SUPERNOTIFY_DOMAIN, "notify", data, blocking=True, context=context)
        except HomeAssistantError:
            _LOGGER.exception("APPLIANCES Supernotify notification failed for %s", self.name)

    async def _send_message(self, message: str, title: str, context: Context) -> None:
        # with none chosen, every phone with the mobile app is told
        targets: list[str] = self.entry.options.get(CONF_TARGETS) or [
            entity.entity_id
            for entity in er.async_get(self.hass).entities.values()
            if entity.domain == "notify" and entity.platform == MOBILE_APP_PLATFORM and not entity.disabled
        ]
        if not targets:
            _LOGGER.warning("APPLIANCES Nothing to notify for %s, choose targets in its settings", self.name)
            async_report_no_targets(self.hass, self.name)
            return
        async_forget_no_targets(self.hass)
        try:
            await self.hass.services.async_call(
                "notify",
                "send_message",
                {ATTR_ENTITY_ID: targets, "message": message, "title": title},
                blocking=True,
                context=context,
            )
        except HomeAssistantError:
            _LOGGER.exception("APPLIANCES Notification failed for %s", self.name)


class HomeConnectWatcher(ApplianceWatcher):
    """An appliance whose integration reports the state of its cycle"""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, entry)
        # an oven on its way up to heat, and one that has been there since it was last switched on
        self.preheating: bool = False
        self.preheated: bool = False
        # the temperature the Live Activity last showed, of an oven up to heat
        self.shown_temperature: float | None = None
        # the oven saying it's up to heat, waiting to see that it wasn't being switched off
        self._cancel_preheated: CALLBACK_TYPE | None = None
        # over by its stage while its cycle state still says it's running, so not a new cycle till that says it's over
        self.over_by_stage: bool = False
        # started, and waiting a moment for the program and stage to be reported before that's told
        self.starting: bool = False

    @callback
    def async_start(self) -> None:
        device_id: str = self.entry.data[CONF_DEVICE_ID]
        device = dr.async_get(self.hass).async_get(device_id)
        if device is not None:
            self.name = device.name_by_user or device.name or self.name
        entity_registry = er.async_get(self.hass)
        for entity in appliance_entities(entity_registry, device_id):
            key = role_key(entity)
            if key is None or entity.disabled:
                continue
            if is_cycle_entity(entity):
                self.cycle_entity_id = entity.entity_id
            elif entity.domain in ENTITY_DOMAINS.get(key, ()):
                self.entity_ids[key] = entity.entity_id
        if self.cycle_entity_id is None:
            raise ConfigEntryNotReady(
                translation_domain=DOMAIN,
                translation_key="no_cycle_entity",
                translation_placeholders={"name": self.name},
            )
        # the same appliance through another integration, heard from only while this one can't be
        cycles = cycle_entities(self.hass)
        for companion in companions(self.hass, device_id, cycles):
            self.fallback_cycle_entity_id = self.fallback_cycle_entity_id or cycles[companion].entity_id
            for entity in appliance_entities(entity_registry, companion):
                key = role_key(entity)
                if key is not None and not entity.disabled and entity.domain in ENTITY_DOMAINS.get(key, ()):
                    self.fallback_ids.setdefault(key, entity.entity_id)
        cycle = entity_registry.async_get(self.cycle_entity_id)
        self.platform = cycle.platform if cycle else None
        self.profile = profile_for(self.platform)
        for entity_id in (self.cycle_entity_id, self.fallback_cycle_entity_id):
            if entity_id and (registered := entity_registry.async_get(entity_id)) is not None:
                self._cycle_profiles[entity_id] = profile_for(registered.platform)
        if self.profile.stage_from_cycle:
            self.entity_ids.setdefault(STAGE_KEY, self.cycle_entity_id)
        # the type of appliance isn't kept anywhere to be read, but its programs, entities or model are named for it
        appliance_type = device_type(self.hass, device_id, self.profile)
        self.appliance_type = appliance_type or name_type(self.hass, self.name)
        self.icon = TYPE_ICONS.get(appliance_type or "", self._name_icon())
        # the one phase there is to know of is an oven warming up, Home Connect reporting none for anything else
        if CAVITY_TEMPERATURE_KEY in self.entity_ids and TARGET_TEMPERATURE_KEY in self.entity_ids:
            self.phase_default = appliance_type in PHASES_NOTIFIED
            self.notify_phase = self.entry.options.get(CONF_NOTIFY_PHASE, self.phase_default)

        # a cycle under way at startup still has its Live Activity closed when it ends
        state = self._cycle_state()
        self.running = self._cycle_value(state) in STATES_ACTIVE
        # and with no knowing whether its oven has been up to heat, it isn't taken to be warming up
        self.preheated = self.running
        phase: dict[str, Any] = self._restored.get("phase") or {}
        if self._restore():
            # still the cycle under way before Home Assistant restarted, whatever it has done since, so not started again
            self.running = True
            self.preheated = bool(phase.get("preheated", True))
            if (due := _time(self._restored.get("end_due"))) is not None:
                self._end_at(due, self._settled, Context())
        elif phase.get("over_by_stage") or phase.get("starting"):
            # over by its stage while still running, or yet to be told of as started
            self.running = False
            self.over_by_stage = bool(phase.get("over_by_stage"))

        cycle_entity_ids = [e for e in (self.cycle_entity_id, self.fallback_cycle_entity_id) if e]
        self.entry.async_on_unload(async_track_state_change_event(self.hass, cycle_entity_ids, self._cycle_changed))
        self.entry.async_on_unload(self._keep_running)
        self.entry.async_on_unload(self._forget_preheated)
        for keys, listener in (
            # and its finish, which an appliance may put back, as a dryer does, with no change of its progress
            ((PROGRESS_KEY, FINISH_TIME_KEY, REMAINING_TIME_KEY), self._progress_changed),
            ((STAGE_KEY,), self._stage_changed),
            ((CAVITY_TEMPERATURE_KEY, TARGET_TEMPERATURE_KEY), self._temperature_changed),
            (PREHEAT_FINISHED_KEYS, self._preheat_finished),
        ):
            if entity_ids := [ids[key] for ids in (self.entity_ids, self.fallback_ids) for key in keys if key in ids]:
                self.entry.async_on_unload(async_track_state_change_event(self.hass, entity_ids, listener))
        if (
            PROGRESS_KEY not in self.entity_ids
            and PROGRESS_KEY not in self.fallback_ids
            and (TOTAL_TIME_KEY in self.entity_ids or ELAPSED_TIME_KEY in self.entity_ids)
        ):
            # progress worked out from the time, which moves on with no change of the appliance's to say so
            self.entry.async_on_unload(
                async_track_time_interval(self.hass, self._progress_tick, timedelta(seconds=PROGRESS_TICK))
            )
        if self._restored and state is not None:
            # whatever it has done while Home Assistant was off, such as finishing, as if it were happening now
            value = self._cycle_value(state) or state.state
            self.entry.async_create_task(self.hass, self._cycle_is(value, Context()), eager_start=False)
        self._save()

    def _phase_data(self) -> dict[str, Any]:
        return {"preheated": self.preheated, "over_by_stage": self.over_by_stage, "starting": self.starting}

    def _traced_roles(self) -> dict[str, str]:
        roles = {entity_id: f"fallback_{key}" for key, entity_id in self.fallback_ids.items()}
        roles |= {entity_id: key for key, entity_id in self.entity_ids.items()}
        if self.fallback_cycle_entity_id:
            roles[self.fallback_cycle_entity_id] = f"fallback_{CYCLE_KEY}"
        if self.cycle_entity_id:
            roles[self.cycle_entity_id] = CYCLE_KEY
        return roles

    def _worth_keeping(self) -> bool:
        return super()._worth_keeping() or self.over_by_stage or self.starting

    def _temperatures(self) -> tuple[float, float] | None:
        """How hot the oven is and how hot it's to be, where both are known"""
        current, target = self._number(CAVITY_TEMPERATURE_KEY), self._number(TARGET_TEMPERATURE_KEY)
        return None if current is None or target is None or target <= 0 else (current, target)

    def _preheating(self) -> tuple[float, float] | None:
        """The temperatures of an oven still on its way up to heat, whatever program it's on"""
        temperatures = None if self.preheated or not self.running else self._temperatures()
        return None if temperatures is None or temperatures[0] >= temperatures[1] else temperatures

    def _progress(self) -> int | None:
        temperatures = self._preheating()
        if temperatures is None:
            return super()._progress()
        # an oven without a timer set has no progress to speak of, so the bar is how near it is to its temperature
        return max(0, int(temperatures[0] * 100 / temperatures[1]))

    def _preheat_message(self) -> str | None:
        temperatures = self._preheating()
        if temperatures is None:
            return None
        # a button on the oven for more of its elements to be used, which goes off by itself
        fast = self._state(FAST_PREHEAT_KEY)
        texts = self._texts
        phase = texts[TEXT_FAST_PREHEAT] if fast is not None and fast.state == STATE_ON else texts[TEXT_PREHEAT]
        return texts[TEXT_PREHEATING].format(
            phase=phase, current=f"{temperatures[0]:g}", target=f"{temperatures[1]:g}", unit=self._temperature_unit()
        )

    def _temperature_unit(self) -> str:
        cavity = self._state(CAVITY_TEMPERATURE_KEY)
        return cavity.attributes.get(ATTR_UNIT_OF_MEASUREMENT, "°") if cavity is not None else "°"

    def _progress_message(self, progress: int) -> str:
        return self._preheat_message() or super()._progress_message(progress)

    def _stage(self) -> str | None:
        """Warming up, as the phase, Home Connect reporting none of its own"""
        return self._preheat_message() or super()._stage()

    def _details(self) -> list[str]:
        """With how hot it is once it's up to heat, after the last of what's shown"""
        details, current = super()._details(), self._number(CAVITY_TEMPERATURE_KEY)
        if not details or current is None or self._preheat_message() is not None:
            return details
        details[-1] = OVEN_MESSAGE.format(program=details[-1], current=f"{current:g}", unit=self._temperature_unit())
        return details

    async def _temperature_changed(self, event: Event[EventStateChangedData]) -> None:
        if not self.running:
            return
        if self.preheated:
            await self._temperature_shown(event.context)
            return
        temperatures = self._temperatures()
        if temperatures is None:
            return
        if temperatures[0] < temperatures[1]:
            if not self.preheating:
                # whatever progress has been shown till now wasn't of this
                self.preheating = True
                self.last_progress_mark = -1
            await self._progress_changed(event)
        elif self.preheating:
            await self._preheated(event.context)
        else:
            # already hot when it was switched on
            self.preheated = True
            self._save()

    async def _preheat_finished(self, event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        # only as it happens, since the sensor may still be telling of the last time the oven was heated
        if self.running and not self.preheated and new_state is not None and new_state.state in STATES_EVENT_ON:
            self._forget_preheated()
            self._cancel_preheated = async_call_later(
                self.hass, PREHEAT_SETTLE, partial(self._preheat_settled, event.context)
            )

    async def _preheat_settled(self, context: Context, now: datetime) -> None:
        self._cancel_preheated = None
        if self.running and not self.preheated and self._cancel_end is None:
            await self._preheated(_later(context))

    @callback
    def _forget_preheated(self) -> None:
        if self._cancel_preheated is not None:
            self._cancel_preheated()
            self._cancel_preheated = None

    async def _temperature_shown(self, context: Context, always: bool = False) -> None:
        """Keep the Live Activity of an oven up to heat to its temperature, give or take a few degrees"""
        current = self._number(CAVITY_TEMPERATURE_KEY)
        shown = self.shown_temperature
        if not always and (current is None or (shown is not None and abs(current - shown) < TEMPERATURE_STEP)):
            return
        self.shown_temperature = current
        async with self._sending:
            if self.running and (message := self._phase()):
                await self._tell(message, False, context)

    async def _preheated(self, context: Context) -> None:
        """The oven is up to heat, and however its temperature then wanders isn't warming up again till it's been off"""
        self.preheated = True
        self.preheating = False
        self._save()
        # back to the progress of the program, for an oven with a timer set
        progress = self._progress()
        self.last_progress_mark = -1 if progress is None else self._mark(progress)
        message = self._texts[TEXT_PREHEATED].replace(NAME_PLACEHOLDER, self.name)
        title = self._text(CONF_START_TITLE, DEFAULT_TITLE)
        async with self._sending:
            if not self.running or not self.notify_phase:
                pass
            elif supernotify_available(self.hass):
                # a notification of its own, so that it isn't lost as the Live Activity moves on
                await self._supernotify(
                    message,
                    title,
                    context,
                    resend=True,
                    extra_data={"notification_icon": self.icon},
                    actions=await self._tap_actions(),
                    tracked=False,
                )
            else:
                await self._send_message(message, title, context)
        # which goes straight on to what the oven is now doing
        await self._temperature_shown(context, always=True)

    async def _cycle_changed(self, event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        if new_state is None:
            return
        if new_state.entity_id != self.cycle_entity_id and self._known(self.cycle_entity_id):
            # the other integration for the same appliance, while this one can be heard from, is only an echo
            return
        state: str = new_state.state
        _LOGGER.debug("APPLIANCES %s cycle state %s, running: %s", self.name, state, self.running)
        old_state = event.data["old_state"]
        if old_state is not None and old_state.state == state:
            # only its attributes changed, and a cycle over by its stage may still be running till it stops
            return
        if state in (STATE_UNKNOWN, STATE_UNAVAILABLE) and new_state.entity_id == self.cycle_entity_id:
            # can't be heard from, so the other integration for the appliance may already have told of its end
            await self._fallback_over(event.context)
            return
        await self._cycle_is(self._cycle_value(new_state) or state, event.context)

    async def _cycle_is(self, state: str, context: Context) -> None:
        if state in (*STATES_FINISHED, *STATES_SETTLING, *STATES_ABANDONED) and self.over_by_stage:
            self.over_by_stage = False
            self._save()
        if state in STATES_RUN and self.over_by_stage:
            # still running after its stage said it was over, a dryer carrying on as it is, door opened or not
            return
        if state in STATES_RUN:
            # back on within moments of going off, so the same cycle
            self._keep_running()
            self._save()
            if self.running:
                # carrying on, from paused perhaps
                await self._tell_state(context)
            if self.running or self.starting:
                return
            # a moment for the program and stage, which may come just after, to be what's told
            self.starting = True
            self._save()
            try:
                await asyncio.sleep(START_SETTLE)
            finally:
                self.starting = False
            cycle = self._cycle_state()
            if self.running or self._cycle_value(cycle) not in STATES_ACTIVE:
                # over, or started by another report, while it waited
                self._save()
                return
            self.running = True
            # unless it's hot already, from not long having been off
            temperatures = self._temperatures()
            self.preheated = temperatures is not None and temperatures[0] >= temperatures[1]
            self.preheating = self._preheating() is not None
            self.shown_temperature = None
            # with no progress yet to open the Live Activity with, the first reading is sent whatever it is, and
            # an oven already warm starts part of the way along
            progress = self._progress()
            self.last_progress_mark = -1 if progress is None else self._mark(progress)
            await self._started(context)
        elif not self.running:
            return
        elif state in STATES_ACTIVE:
            # paused, or waiting for something to be done, still the same cycle
            await self._tell_state(context)
        elif state in STATES_SETTLING:
            if self._cancel_end is None:
                self._end_at(dt_util.utcnow() + timedelta(seconds=CYCLE_SETTLE), self._settled, context)
                self._save()
        elif state in STATES_FINISHED:
            await self._cycle_over(True, context)
        elif state in STATES_ABANDONED:
            await self._cycle_over(False, context)
        # anything else, such as `unavailable` while the vendor cloud is away, leaves the cycle as it was

    async def _fallback_over(self, context: Context) -> None:
        """The end of the cycle, if that's what the other integration for the appliance last said, since it went
        unheard while this one could be heard from. A start isn't taken from it, the cloud often lagging behind"""
        if not self.running:
            return
        stage = self._known(self.fallback_ids.get(STAGE_KEY))
        if stage is not None and stage.state in STAGES_FINISHED:
            await self._over_by_stage(context)
            return
        cycle = self._known(self.fallback_cycle_entity_id)
        value = self._cycle_value(cycle)
        if value in (*STATES_FINISHED, *STATES_SETTLING, *STATES_ABANDONED):
            await self._cycle_is(value, context)

    async def _stage_changed(self, event: Event[EventStateChangedData]) -> None:
        """The appliance moving on within its cycle, such as a dryer from drying to cooling"""
        new_state = event.data["new_state"]
        if not self.running or new_state is None or new_state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return
        if new_state.entity_id != self.entity_ids.get(STAGE_KEY) and self._known(self.cycle_entity_id):
            # the other integration for the same appliance, while this one can be heard from, is only an echo
            return
        if new_state.entity_id in self._cycle_profiles and self._cycle_value(new_state) not in STATES_RUN:
            # a cycle state that's its stage too, which says no more than the cycle state once it isn't running
            return
        if new_state.state in STAGES_FINISHED:
            await self._over_by_stage(event.context)
            return
        if not supernotify_available(self.hass):
            return
        async with self._sending:
            if self.running and (message := self._phase()):
                await self._tell(message, False, event.context)

    async def _over_by_stage(self, context: Context) -> None:
        # done, though it may carry on as it is a while, a dryer tumbling its load now and then
        cycle = self._cycle_state()
        self.over_by_stage = self._cycle_value(cycle) in STATES_ACTIVE
        await self._cycle_over(True, context)

    async def _settled(self, context: Context, now: datetime) -> None:
        self._end_waited()
        await self._cycle_over(True, _later(context))

    async def _cycle_over(self, finished: bool, context: Context) -> None:
        self._keep_running()
        self._forget_preheated()
        self.running = False
        await self._ended(finished, context)


class PowerWatcher(ApplianceWatcher):
    """An appliance known only by the power it draws, running while that is above a threshold"""

    @property
    def support(self) -> str:
        # its power is all it goes by, whatever the plug's integration
        return SUPPORT_SUPPORTED

    def _about_device(self) -> str:
        # its plug's make and model would be no help
        return self.name

    def _about_lines(self, texts: Mapping[str, str]) -> list[str]:
        threshold = f"{self.threshold:g}"
        return [texts["power"].format(entity=self._entity_name(self.power_entity_id), threshold=threshold)]

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, entry)
        self.power_entity_id: str = entry.options[CONF_POWER_ENTITY]
        self.threshold: float = entry.options.get(CONF_THRESHOLD, DEFAULT_THRESHOLD)
        self.grace_period: float = entry.options.get(CONF_GRACE_PERIOD, DEFAULT_GRACE_PERIOD)
        self.min_duration: float = entry.options.get(CONF_MIN_DURATION, DEFAULT_MIN_DURATION)
        if entry.options.get(CONF_SWITCH_OFF_BUTTON, True):
            self.switch_entity_id = entry.options.get(CONF_SWITCH_ENTITY)
        # power drawn, but not yet for long enough to count as a cycle
        self.pending: bool = False
        self._drawn_for: float = 0
        self._drawing_since: datetime | None = None
        self._cancel_end: CALLBACK_TYPE | None = None
        self._cancel_start: CALLBACK_TYPE | None = None

    @callback
    def async_start(self) -> None:
        state = self.hass.states.get(self.power_entity_id)
        drawing = self._drawing(state)
        # a cycle under way at startup still has its Live Activity closed when it ends
        self.running = drawing is True
        if state is None and er.async_get(self.hass).async_get(self.power_entity_id) is None:
            # the power monitor is gone, so there's nothing to carry on with
            self._restored = {}
        phase: dict[str, Any] = self._restored.get("phase") or {}
        if self._restore():
            # still the cycle under way before Home Assistant restarted, though it may have stopped since
            self.running = True
            self._end_due = _time(self._restored.get("end_due"))
        elif phase.get("pending"):
            # not yet long enough to count as a cycle, with the time above the threshold counted through the restart
            # if it was drawing power all along, and otherwise only up to when it was last seen to
            self.pending = True
            self._drawn_for = float(phase.get("drawn_for") or 0)
            self._end_due = _time(self._restored.get("end_due"))
            if drawing is True:
                self._drawing_since = _time(phase.get("drawing_since")) or dt_util.utcnow()
        self.entry.async_on_unload(async_track_state_change_event(self.hass, self.power_entity_id, self._power_changed))
        self.entry.async_on_unload(self._keep_running)
        self.entry.async_on_unload(self._stop_counting)
        if drawing is True:
            # drawing power again, the same cycle or one not yet long enough to count, so with no end to wait for
            self._end_due = None
            self.cycle_stopped = None
            if self.pending:
                self._count(Context())
        elif drawing is False and (self.running or self.pending):
            # at rest, so the end waited for before the restart, or one from now if it stopped while Home Assistant
            # was off, is due unless it draws power again first
            if self._end_due is None and self.cycle_stopped is None:
                # stopped while Home Assistant was off, when isn't known, so how long it ran isn't either
                self._stop_unseen = True
            self._end_at(self._end_due or self._grace_end(), self._grace_over, Context())
        # with the power not yet known, whatever it says first decides, an end waited for being due when it was
        self._save()

    def _phase_data(self) -> dict[str, Any]:
        return {"pending": self.pending, "drawn_for": self._drawn_for, "drawing_since": _iso(self._drawing_since)}

    def _worth_keeping(self) -> bool:
        return super()._worth_keeping() or self.pending

    def _grace_end(self) -> datetime:
        return dt_util.utcnow() + timedelta(seconds=self.grace_period)

    def _drawing(self, state: State | None) -> bool | None:
        """Whether more power than the threshold is drawn, None if the power isn't known"""
        try:
            power = float(state.state) if state is not None else None
        except ValueError:
            power = None
        if state is None or power is None:
            return None
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if unit in PowerConverter.VALID_UNITS:
            power = PowerConverter.convert(power, unit, UnitOfPower.WATT)
        return power > self.threshold

    async def _power_changed(self, event: Event[EventStateChangedData]) -> None:
        drawing = self._drawing(event.data["new_state"])
        _LOGGER.debug(
            "APPLIANCES %s drawing power %s, running: %s, pending: %s", self.name, drawing, self.running, self.pending
        )
        if drawing is None:
            # `unavailable` while the power monitor is away leaves the cycle as it was
            return
        if drawing:
            self._keep_running()
            if not self.running:
                if not self.pending:
                    self.pending = True
                    self._drawn_for = 0
                    # the cycle began as it first drew power, not once it had for long enough to count
                    self._cycle_began()
                if self._drawing_since is None:
                    # time above the threshold adds up across drop outs, so one in the first minute doesn't start it over
                    self._drawing_since = dt_util.utcnow()
                    if self.min_duration - self._drawn_for > 0:
                        self._count(event.context)
                    else:
                        await self._confirmed(event.context)
        elif self.running or self.pending:
            self._stop_counting()
            if self._cancel_end is None:
                if self._end_due is None:
                    # stopped now, unless it had before a restart, when that was kept
                    self.cycle_stopped = dt_util.utcnow()
                # from when it was due before a restart, if it went unseen from then till now
                self._end_at(self._end_due or self._grace_end(), self._grace_over, event.context)
        self._save()

    @callback
    def _count(self, context: Context) -> None:
        """Wait for the time above the threshold to be long enough for a cycle"""
        drawing_for = (dt_util.utcnow() - self._drawing_since).total_seconds() if self._drawing_since else 0
        remaining = self.min_duration - self._drawn_for - drawing_for
        self._cancel_start = async_call_later(self.hass, max(0.0, remaining), partial(self._long_enough, context))

    @callback
    def _keep_running(self) -> None:
        self.cycle_stopped = None
        self._stop_unseen = False
        self._end_due = None
        if self._cancel_end is not None:
            self._cancel_end()
            self._cancel_end = None

    def _health_entity_ids(self) -> list[str]:
        """Its power sensor, which goes unavailable with the smart plug"""
        return [self.power_entity_id]

    def _source_entity_id(self) -> str | None:
        """Its power sensor, all it's known by"""
        return self.power_entity_id

    def _totals_device_id(self) -> str | None:
        """The smart plug's device, whose energy meter tells what a cycle used"""
        entity = er.async_get(self.hass).async_get(self.power_entity_id)
        return entity.device_id if entity is not None else None

    @callback
    def _stop_counting(self) -> None:
        """Add up the time above the threshold so far, while it isn't yet a cycle"""
        if self._drawing_since is not None:
            self._drawn_for += (dt_util.utcnow() - self._drawing_since).total_seconds()
            self._drawing_since = None
        if self._cancel_start is not None:
            self._cancel_start()
            self._cancel_start = None

    async def _long_enough(self, context: Context, now: datetime) -> None:
        self._cancel_start = None
        await self._confirmed(_later(context))

    async def _confirmed(self, context: Context) -> None:
        self.pending = False
        self._drawing_since = None
        self.running = True
        await self._started(context)

    async def _grace_over(self, context: Context, now: datetime) -> None:
        self._end_waited()
        if self.pending:
            _LOGGER.debug("APPLIANCES %s drew power for %.0fs, too short for a cycle", self.name, self._drawn_for)
            self.pending = False
            self._drawn_for = 0
            self._cycle_forgotten()
            self._save()
            return
        self.running = False
        await self._ended(True, _later(context))


class VacuumWatcher(ApplianceWatcher):
    """A robot vacuum of any make, whose cleaning is the cycle, from setting off till it's back or stopped by itself"""

    @property
    def support(self) -> str:
        # every make goes by the same vacuum entity, seen to work through some integrations, and through those with
        # gaps where it lacks something its integration's vacuums are expected to have, as a Roborock Q7 its Cleaning
        support = super().support
        if support == SUPPORT_SUPPORTED and self.profile.expects - self.capabilities:
            return SUPPORT_PARTIAL
        return support

    def _about_lines(self, texts: Mapping[str, str]) -> list[str]:
        wait = f"{self.settle / 60:g} min" if self.settle % 60 == 0 else f"{self.settle:g} s"
        faults = ", ".join(f"*{self._entity_name(entity_id)}*" for entity_id in self.fault_ids.values())
        return [
            texts["partway_on"] if self.returns_partway else texts["partway_off"].format(wait=wait),
            texts["job_on"].format(entity=self._entity_name(self._runnings[0])) if self._runnings else texts["job_off"],
            self._about_progress(texts),
            # when it will be done, said only where it says, as few vacuums do
            *([texts["finish_on"].format(entity=finish)] if (finish := self._about_entity(FINISH_TIME_KEY)) else []),
            texts["faults_on"].format(entities=faults) if faults else texts["faults_off"],
        ]

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, entry)
        self._cancel_end: CALLBACK_TYPE | None = None
        # what it's waiting to see last, back on its dock or stuck
        self._pending: str | tuple[str, ...] | None = None
        # not yet known whether it was cleaning when Home Assistant started, until it says something telling
        self._unsure = False
        # how long it stays back on its dock before its cleaning is over, where its own progress doesn't say
        self.settle: float = entry.options.get(CONF_GRACE_PERIOD, VACUUM_SETTLE)
        # a percentage on the vacuum, other than its battery, has climbed to 100 during this cleaning, as its progress
        # does where its integration reports one, which a consumable's life left never does, or its own running sensor
        # has gone off
        self._complete = False
        # a running sensor of the vacuum's that came on as it set off and is on still, so its cleaning isn't over
        self._job: str | None = None
        self._runnings: list[str] = []
        self._set_off: datetime | None = None
        # its progress has dropped below 100 since it set off, so isn't what the cleaning before left
        self._progressing = False
        # the last number each of its percentages gave, to go by when one comes back from being unavailable, as
        # Roborock's do whenever its cloud connection drops, which can be just as the vacuum heads back at 100
        self._percents: dict[str, float] = {}
        self.notify_fault: bool = entry.options.get(CONF_NOTIFY_FAULT, True)
        # whether it goes back to its dock part way through, as chosen, or else as what it has makes likely, known
        # once it's started
        self._partway_chosen: bool | None = entry.options.get(CONF_RETURNS_PARTWAY)
        self.partway_default: bool = True
        self.returns_partway: bool = True
        # each fault waiting to be told, if it lasts
        self._faults_waiting: dict[str, tuple[str, CALLBACK_TYPE]] = {}

    @callback
    def async_start(self) -> None:
        device_id: str = self.entry.data[CONF_DEVICE_ID]
        device = dr.async_get(self.hass).async_get(device_id)
        if device is not None:
            self.name = device.name_by_user or device.name or self.name
        self.cycle_entity_id = next(
            (e.entity_id for e in appliance_entities(er.async_get(self.hass), device_id) if e.domain == TYPE_VACUUM),
            None,
        )
        if self.cycle_entity_id is None:
            raise ConfigEntryNotReady(
                translation_domain=DOMAIN,
                translation_key="no_vacuum_entity",
                translation_placeholders={"name": self.name},
            )
        vacuum = er.async_get(self.hass).async_get(self.cycle_entity_id)
        self.platform = vacuum.platform if vacuum is not None else None
        self.profile = profile_for(self.platform)
        self.appliance_type = "cleaning_robot"
        self.icon = TYPE_ICONS[self.appliance_type]
        # a cleaning under way at startup still has its Live Activity closed when it ends
        state = self.hass.states.get(self.cycle_entity_id)
        self.running = state is not None and state.state not in (
            *VACUUM_DONE,
            VACUUM_ERROR,
            STATE_UNAVAILABLE,
            STATE_UNKNOWN,
        )
        # with nothing to go by yet, or an error that some integrations report again on reconnecting, whatever it says
        # next tells whether a cleaning was under way
        self._unsure = state is None or state.state in (VACUUM_ERROR, STATE_UNAVAILABLE, STATE_UNKNOWN)
        self.entry.async_on_unload(
            async_track_state_change_event(self.hass, self.cycle_entity_id, self._activity_changed)
        )
        entities = appliance_entities(er.async_get(self.hass), device_id)
        percentages = [
            e.entity_id
            for e in entities
            if e.domain == "sensor"
            and e.unit_of_measurement == PERCENTAGE
            and (e.device_class or e.original_device_class) != SensorDeviceClass.BATTERY
        ]
        if percentages:
            self.entry.async_on_unload(async_track_state_change_event(self.hass, percentages, self._percentage_changed))
        self._runnings = [
            e.entity_id
            for e in entities
            if e.domain == "binary_sensor"
            and (e.device_class or e.original_device_class) == BinarySensorDeviceClass.RUNNING
        ]
        if self._runnings:
            self.entry.async_on_unload(async_track_state_change_event(self.hass, self._runnings, self._running_changed))
            if self.running:
                self._job = self._running_now(None)
        # its status, cleaning mode, progress and when it will be done as its integration names them, where it's known
        # to, or else as Roborock does, from any entity the integration isn't known to use for something else, as
        # Miele's status is
        own = self.profile.role_keys
        for entity in entities:
            role = own.get(entity.translation_key or "")
            if (
                role in (STAGE_KEY, *PROGRAM_KEYS, PROGRESS_KEY, FINISH_TIME_KEY)
                and not entity.disabled
                and entity.domain in ENTITY_DOMAINS.get(role or "", ())
            ):
                self.entity_ids.setdefault(role or "", entity.entity_id)
        for key, domain, keys in (
            (STAGE_KEY, "sensor", VACUUM_STATUS_KEYS),
            (PROGRAM_KEYS[-1], "select", VACUUM_PROGRAM_KEYS),
            (PROGRESS_KEY, "sensor", VACUUM_PROGRESS_KEYS),
        ):
            if any(k in self.entity_ids for k in (PROGRAM_KEYS if key in PROGRAM_KEYS else (key,))):
                continue
            if found := next(
                (
                    e.entity_id
                    for e in entities
                    if e.domain == domain
                    and not e.disabled
                    and e.translation_key in keys
                    and e.translation_key not in own
                ),
                None,
            ):
                self.entity_ids[key] = found
        if STAGE_KEY in self.entity_ids:
            self.entry.async_on_unload(
                async_track_state_change_event(self.hass, self.entity_ids[STAGE_KEY], self._status_changed)
            )
        if FINISH_TIME_KEY in self.entity_ids:
            self.entry.async_on_unload(
                async_track_state_change_event(self.hass, self.entity_ids[FINISH_TIME_KEY], self._progress_changed)
            )
        self.entry.async_on_unload(self._keep_running)
        self.partway_default = self._has_partway_signs(device_id, vacuum)
        self.returns_partway = self.partway_default if self._partway_chosen is None else self._partway_chosen
        self._start_faults(device_id, vacuum)
        self.capabilities = self._found_capabilities()
        self.quirk_defaults = {quirk: self.profile.quirk(quirk) for quirk in VACUUM_QUIRKS}
        self.quirks = {
            quirk: bool(self.entry.options.get(f"{CONF_QUIRK_PREFIX}{quirk}", default))
            for quirk, default in self.quirk_defaults.items()
        }
        if self._restore():
            self._resume(state)
        if self.running:
            # cleaning since before Home Assistant started, with whatever progress it has
            self._progressing = (progress := self._number(PROGRESS_KEY)) is not None and progress < 100
        self._save()

    def _device_ids(self, device_id: str, vacuum: er.RegistryEntry) -> list[str]:
        """The vacuum's device, and its dock's where that's a device of its own, as Roborock has it"""
        devices = dr.async_get(self.hass)
        device_ids = [device_id]
        device = devices.async_get(device_id)
        for identifier in device.identifiers if device is not None and vacuum.config_entry_id else ():
            # some integrations identify a device by more than a domain and an id, which no dock is known to be
            # named from
            domain, *ids = identifier
            if len(ids) != 1:
                continue
            dock = device_by_identifier(
                devices, (domain, f"{ids[0]}{VACUUM_DOCK_SUFFIX}"), vacuum.config_entry_id or ""
            )
            if dock is not None:
                device_ids.append(dock.id)
        return device_ids

    def _has_partway_signs(self, device_id: str, vacuum: er.RegistryEntry | None) -> bool:
        """Whether it's likely to go back to its dock part way through: it has a dock of its own as a device, or
        entities that say it has a mop, a tank or a bin to see to there"""
        if vacuum is None:
            return True
        device_ids = self._device_ids(device_id, vacuum)
        entities = er.async_get(self.hass)
        return len(device_ids) > 1 or any(
            sign in (entity.translation_key or "")
            for found in device_ids
            for entity in appliance_entities(entities, found)
            for sign in VACUUM_PARTWAY_SIGNS
        )

    def _found_capabilities(self) -> frozenset[str]:
        """What it can be seen to have from its entities, or its integration says its entities have"""
        found: set[str] = set()
        if self._runnings:
            found.add(CAPABILITY_RUNNING)
        if (status := self.entity_ids.get(STAGE_KEY)) is not None:
            entity = er.async_get(self.hass).async_get(status)
            options = (entity.capabilities or {}).get("options") or [] if entity is not None else []
            if set(options) & set(VACUUM_PARTWAY_STATUSES) or CAPABILITY_PARTWAY_STATUS in self.profile.declares:
                found.add(CAPABILITY_PARTWAY_STATUS)
        if PROGRESS_KEY in self.entity_ids:
            found.add(CAPABILITY_PROGRESS)
        if FINISH_TIME_KEY in self.entity_ids:
            found.add(CAPABILITY_FINISH)
        if self.fault_ids:
            found.add(CAPABILITY_FAULTS)
        if self.partway_default:
            found.add(CAPABILITY_PARTWAY_SIGNS)
        return frozenset(found)

    def _partway_status(self) -> bool:
        """Whether its own status says it's back, or on its way, part way through, as to wash its mop"""
        state = self._known(self.entity_ids.get(STAGE_KEY))
        return state is not None and state.state in VACUUM_PARTWAY_STATUSES

    @callback
    def _start_faults(self, device_id: str, vacuum: er.RegistryEntry | None) -> None:
        """Follow what the vacuum and its dock say is wrong, where its integration has sensors for it"""
        if vacuum is None:
            return
        entities = er.async_get(self.hass)
        device_ids = self._device_ids(device_id, vacuum)
        self.fault_ids = {
            (entity.translation_key or ""): entity.entity_id
            for found in device_ids
            for entity in appliance_entities(entities, found)
            if not entity.disabled and entity.platform == vacuum.platform and _fault_sensor(entity)
        }
        if not self.fault_ids or not self.notify_fault:
            return
        kept = self._restored.get("faults")
        self._faults_told = (
            {k: str(v) for k, v in kept.items() if k in self.fault_ids} if isinstance(kept, dict) else {}
        )
        self.entry.async_on_unload(
            async_track_state_change_event(self.hass, list(self.fault_ids.values()), self._fault_changed)
        )
        self.entry.async_on_unload(self._stop_faults)
        self.entry.async_create_background_task(self.hass, self._faults_now(), f"{DOMAIN} faults {self.name}")

    async def _faults_now(self) -> None:
        for key in self.fault_ids:
            await self._fault_now(key, Context())

    async def _fault_changed(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        for key in [key for key, found in self.fault_ids.items() if found == entity_id]:
            await self._fault_now(key, event.context)

    async def _fault_now(self, key: str, context: Context) -> None:
        state = self._known(self.fault_ids[key])
        if state is None:
            # can't be heard from, which changes nothing
            return
        waiting = self._faults_waiting.get(key)
        if waiting is not None and waiting[0] == state.state:
            return
        self._stop_fault(key)
        if _no_fault(state):
            if self._faults_told.pop(key, None) is not None:
                self._save()
                await self._clear_fault(key, context)
        elif state.state != self._faults_told.get(key):
            self._faults_waiting[key] = (
                state.state,
                async_call_later(self.hass, FAULT_SETTLE, partial(self._fault_due, key, state.state)),
            )

    async def _fault_due(self, key: str, fault: str, now: datetime) -> None:
        self._faults_waiting.pop(key, None)
        state = self._known(self.fault_ids[key])
        if state is None or state.state != fault:
            # told once it can be heard from again, if it still has the same fault
            return
        self._faults_told[key] = fault
        self._save()
        # a problem sensor says only that there is one, so it's told by its name, as the Narwal's Error
        what = self._own_name(state) if state.domain == "binary_sensor" else self._translated(state)
        await self._tell_fault(f"{self.name}: {what}", key, Context())

    def _own_name(self, state: State) -> str:
        """An entity's name without the vacuum's in front, as Home Assistant has it in its language"""
        name = state.name
        for device in (self.name, self._device_name()):
            if device and name.casefold().startswith(f"{device.casefold()} "):
                return name[len(device) + 1 :]
        return name

    def _device_name(self) -> str | None:
        device = source_device(self.hass, self.entry)
        return device.name if device is not None else None

    @callback
    def _stop_fault(self, key: str) -> None:
        if (waiting := self._faults_waiting.pop(key, None)) is not None:
            waiting[1]()

    @callback
    def _stop_faults(self) -> None:
        for key in list(self._faults_waiting):
            self._stop_fault(key)

    def _fault_tag(self, key: str) -> str:
        return f"{self.tag}_{key}"

    async def _tell_fault(self, message: str, key: str | None, context: Context) -> None:
        """What's wrong, with a tag for the sensor that says so, so there's one notification of it, cleared once it's
        put right"""
        title = self._text(CONF_START_TITLE, DEFAULT_TITLE)
        extra_data: dict[str, Any] = {"notification_icon": self.icon}
        if key is not None:
            extra_data["mobile_push_notification_tag"] = self._fault_tag(key)
        async with self._sending:
            if supernotify_available(self.hass):
                await self._supernotify(
                    message,
                    title,
                    context,
                    resend=True,
                    extra_data=extra_data,
                    actions=await self._tap_actions(),
                    tracked=key is not None,
                )
            else:
                await self._send_message(message, title, context)

    async def _clear_fault(self, key: str, context: Context) -> None:
        async with self._sending:
            if supernotify_available(self.hass):
                await self._supernotify(
                    self.name,
                    self.name,
                    context,
                    mobile_only=True,
                    extra_data={
                        "mobile_push_notification_tag": self._fault_tag(key),
                        "mobile_push_clear_notification": True,
                    },
                )

    @callback
    def _resume(self, state: State | None) -> None:
        """Carry on with the cleaning under way before Home Assistant restarted, without telling of it as started, and
        with whatever end it was waiting for, unless it has set off again since"""
        self.running = True
        self._unsure = False
        phase: dict[str, Any] = self._restored.get("phase") or {}
        self._complete = bool(phase.get("complete"))
        self._set_off = _time(phase.get("set_off"))
        self._job = phase.get("job") if phase.get("job") in self._runnings else None
        job = self._known(self._job)
        if job is not None and job.state != STATE_ON:
            # done by its own account while Home Assistant was off
            self._job = None
            self._complete = True
        waiting = phase.get("waiting")
        kind = tuple(waiting) if isinstance(waiting, list) else waiting
        due = _time(self._restored.get("end_due"))
        activity = state.state if state is not None else None
        context = Context()
        if kind is not None and due is not None and self._still_waiting(kind, activity):
            self._wait_till(self._stuck_for_good if kind == VACUUM_ERROR else self._settled, kind, context, due)
        elif activity == VACUUM_ERROR:
            self._wait(self._stuck_for_good, VACUUM_ERROR, context)
        elif activity in VACUUM_DONE:
            # back on its dock while Home Assistant was off, with no knowing how it went back
            if self._job is not None:
                self._wait(self._settled, VACUUM_HELD_KIND, context, VACUUM_HELD_SETTLE)
            elif self._complete:
                self._wait(self._settled, VACUUM_COMPLETE_KIND, context, VACUUM_COMPLETE_SETTLE)
            else:
                self._wait(self._settled, VACUUM_DONE, context, self.settle)
        # cleaning, paused or on its way back is the same cleaning, with nothing yet to wait for
        kept = _time((self._restored.get("totals") or {}).get("stopped"))
        if self._pending is not None and kept is not None:
            # back from before Home Assistant restarted, not only as it started again
            self.cycle_stopped = kept

    @staticmethod
    def _still_waiting(kind: str | tuple[str, ...], activity: str | None) -> bool:
        """Whether the vacuum is where it was while waiting for the end, or not yet heard from, as it would be if
        Home Assistant hadn't restarted"""
        if activity in (None, STATE_UNAVAILABLE, STATE_UNKNOWN):
            return True
        if kind == VACUUM_ERROR:
            return activity == VACUUM_ERROR
        # an error back on its dock is for its own app to tell, and paused there isn't setting off again
        return activity in (*VACUUM_DONE, VACUUM_ERROR) or (activity == VACUUM_PAUSED and kind != VACUUM_BLIP_KIND)

    def _phase_data(self) -> dict[str, Any]:
        return {"waiting": self._pending, "complete": self._complete, "job": self._job, "set_off": _iso(self._set_off)}

    def _state_shown(self) -> str | None:
        """What it's doing other than cleaning, such as on its way back to its dock, which a vacuum with no status of
        its own has no other way of saying"""
        state = self._cycle_state()
        if state is None or state.state not in (VACUUM_PAUSED, VACUUM_RETURNING):
            return None
        return self._translated(state)

    def _stage(self) -> str | None:
        stage = self._state(STAGE_KEY)
        return None if stage is not None and stage.state in VACUUM_STATUSES_NONE else super()._stage()

    async def _status_changed(self, event: Event[EventStateChangedData]) -> None:
        """The vacuum moving on within its cleaning, such as from sweeping to relocating"""
        new_state = event.data["new_state"]
        if not self.running or new_state is None or new_state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return
        if self._pending == VACUUM_DONE and new_state.state in VACUUM_PARTWAY_STATUSES:
            # back, and only now saying it's to wash its mop, so not the end after all
            self._wait(self._settled, VACUUM_MIDWAY_KIND, event.context, VACUUM_MIDWAY_SETTLE)
        await self._tell_status(event.context)

    async def _tell_status(self, context: Context) -> None:
        if not supernotify_available(self.hass):
            return
        async with self._sending:
            if self.running and (message := self._phase()):
                # resent, since it often goes back to what it said before, sweeping again after relocating
                await self._tell(message, False, context, resend=True)

    def _running_now(self, since: datetime | None) -> str | None:
        """Whichever of its running sensors is on as it sets off, having come on with it where that's known"""
        for entity_id in self._runnings:
            state = self.hass.states.get(entity_id)
            if (
                state is not None
                and state.state == STATE_ON
                and (since is None or (since - state.last_changed).total_seconds() <= VACUUM_JOB_LEAD)
            ):
                return entity_id
        return None

    async def _running_changed(self, event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        if not self.running or new_state is None or new_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        entity_id = event.data["entity_id"]
        if new_state.state == STATE_ON:
            if (
                self._job is None
                and self._set_off is not None
                and (new_state.last_changed - self._set_off).total_seconds() <= VACUUM_JOB_LEAD
            ):
                self._job = entity_id
                self._save()
            return
        if entity_id != self._job:
            return
        _LOGGER.debug("APPLIANCES %s vacuum %s went off", self.name, entity_id)
        self._job = None
        self._complete = True
        activity = self._known(self.cycle_entity_id)
        if activity is not None and activity.state in VACUUM_DONE:
            # already back, and now done by its own account
            self._wait(self._settled, VACUUM_COMPLETE_KIND, event.context, VACUUM_COMPLETE_SETTLE)
        self._save()

    async def _percentage_changed(self, event: Event[EventStateChangedData]) -> None:
        new_state, old_state = event.data["new_state"], event.data["old_state"]
        entity_id = event.data["entity_id"]
        value = _float(new_state)
        if value is None:
            # unavailable for now, which changes nothing
            return
        # what it was before going unavailable, if it did, so a 100 that comes back with it still counts
        before = _float(old_state)
        before = self._percents.get(entity_id) if before is None else before
        self._percents[entity_id] = value
        if not self.running:
            return
        if (progress := self.entity_ids.get(PROGRESS_KEY)) is not None and entity_id != progress:
            # its own progress says when it's done, not another percentage that may climb to 100 while it cleans, as
            # Roomba+'s map learning does
            return
        if value < 100:
            self._complete = False
            if entity_id == self.entity_ids.get(PROGRESS_KEY):
                self._progressing = True
        elif before is not None and before < 100 and not self._complete:
            _LOGGER.debug("APPLIANCES %s vacuum %s reached 100%%", self.name, entity_id)
            self._complete = True
            if self._pending in (VACUUM_DONE, VACUUM_MIDWAY_KIND):
                # already back, and now done by its own account
                self._wait(self._settled, VACUUM_COMPLETE_KIND, event.context, VACUUM_COMPLETE_SETTLE)
        self._save()
        if entity_id == self.entity_ids.get(PROGRESS_KEY):
            await self._progress_changed(event)

    def _area_cleaned(self) -> float | None:
        """The area its integration says it cleaned, as Roborock's Cleaning area, which still says it once docked"""
        entities = appliance_entities(er.async_get(self.hass), self._totals_device_id() or "")
        found = next(
            (
                e.entity_id
                for e in entities
                if e.domain == "sensor" and not e.disabled and e.translation_key in VACUUM_AREA_KEYS
            ),
            None,
        )
        return area_reading(self.hass, found)

    def _progress(self) -> int | None:
        """Its progress, once it's no longer the 100 the cleaning before left"""
        return super()._progress() if self._progressing or not self.quirks.get(QUIRK_PROGRESS_HELD, True) else None

    @callback
    def _keep_running(self) -> None:
        self._pending = None
        self.cycle_stopped = None
        self._end_due = None
        if self._cancel_end is not None:
            self._cancel_end()
            self._cancel_end = None

    def _traced_roles(self) -> dict[str, str]:
        roles = {entity_id: key for key, entity_id in self.entity_ids.items()}
        roles |= dict.fromkeys(self._runnings, "running")
        if self.cycle_entity_id:
            roles[self.cycle_entity_id] = TYPE_VACUUM
        return roles

    async def _activity_changed(self, event: Event[EventStateChangedData]) -> None:
        new_state = event.data["new_state"]
        if new_state is None:
            return
        state: str = new_state.state
        _LOGGER.debug("APPLIANCES %s vacuum %s, running: %s", self.name, state, self.running)
        if state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            # away with the vendor cloud, which changes nothing
            return
        if self._unsure and state != VACUUM_ERROR:
            self._unsure = False
            if not self.running and state in (VACUUM_CLEANING, VACUUM_PAUSED, VACUUM_RETURNING):
                # cleaning since before Home Assistant started, so already told, and its end still to tell
                self.running = True
                self._job = self._running_now(None)
                self._save()
                return
        if not self.running:
            if state == VACUUM_CLEANING:
                self.running = True
                self._complete = False
                self._progressing = False
                self.last_progress_mark = -1
                self._set_off = new_state.last_changed
                self._job = self._running_now(self._set_off)
                await self._started(event.context)
                # already sweeping, most likely, by the time it's said to be cleaning
                await self._tell_status(event.context)
            return
        old_state = event.data["old_state"]
        if state in VACUUM_DONE:
            if self._job is not None:
                # back, but with its cleaning not over by its own account, as when it recharges to carry on
                if self._pending != VACUUM_HELD_KIND:
                    self._wait(self._settled, VACUUM_HELD_KIND, event.context, VACUUM_HELD_SETTLE)
            elif self._complete:
                # back with its cleaning done by its own account, so nothing to set off again for
                if self._pending != VACUUM_COMPLETE_KIND:
                    self._wait(self._settled, VACUUM_COMPLETE_KIND, event.context, VACUUM_COMPLETE_SETTLE)
            elif old_state is not None and old_state.state == VACUUM_CLEANING:
                if (
                    self.quirks.get(QUIRK_DOCKED_ON_LEAVING, True)
                    and (new_state.last_changed - old_state.last_changed).total_seconds() < VACUUM_BLIP
                ):
                    # back within a moment of setting off, which some integrations report as a vacuum leaves its dock
                    # and then keep to while it cleans, so only believed if nothing more is heard for a long while
                    if self._pending is None:
                        self._wait(self._settled, VACUUM_BLIP_KIND, event.context, VACUUM_BLIP_SETTLE)
                elif self._pending not in (VACUUM_DONE, VACUUM_MIDWAY_KIND):
                    if self.returns_partway or self._partway_status():
                        # straight back from cleaning, without saying it was on its way, as when it washes its mop
                        # or fills its tank part way through, so given longer to set off again
                        self._wait(self._settled, VACUUM_MIDWAY_KIND, event.context, VACUUM_MIDWAY_SETTLE)
                    else:
                        # one that never goes back part way through is back at the end
                        self._wait(self._settled, VACUUM_DONE, event.context, self.settle)
            elif self._pending not in (VACUUM_DONE, VACUUM_MIDWAY_KIND):
                if self._partway_status():
                    # back to wash its mop, by its own account, so given as long as one straight back
                    self._wait(self._settled, VACUUM_MIDWAY_KIND, event.context, VACUUM_MIDWAY_SETTLE)
                else:
                    # over only once it has stayed back
                    self._wait(self._settled, VACUUM_DONE, event.context, self.settle)
        elif state == VACUUM_ERROR:
            # stuck only if it stays so, since some integrations report a past error again on reconnecting, while
            # the vacuum carries on, and an error once back on its dock is for its own app to tell
            if self._pending is None:
                # or soon after, where its integration isn't one to report a past error again
                replayed = self.quirks.get(QUIRK_ERROR_REPLAYED, True)
                self._wait(
                    self._stuck_for_good,
                    VACUUM_ERROR,
                    event.context,
                    VACUUM_SETTLE if replayed else VACUUM_ERROR_SETTLE,
                )
        elif state == VACUUM_PAUSED and self._pending in (
            VACUUM_DONE,
            VACUUM_MIDWAY_KIND,
            VACUUM_COMPLETE_KIND,
            VACUUM_HELD_KIND,
        ):
            # paused on its dock, which some integrations report once one is back, isn't setting off again
            return
        else:
            # cleaning, paused or on its way back is the same cleaning
            self._keep_running()
            self._save()
            await self._tell_state(event.context)

    @callback
    def _wait(
        self,
        then: Callable[[Context, datetime], Coroutine[Any, Any, None]],
        kind: str | tuple[str, ...],
        context: Context,
        delay: float = VACUUM_SETTLE,
    ) -> None:
        self._wait_till(then, kind, context, dt_util.utcnow() + timedelta(seconds=delay))

    @callback
    def _wait_till(
        self,
        then: Callable[[Context, datetime], Coroutine[Any, Any, None]],
        kind: str | tuple[str, ...],
        context: Context,
        due: datetime,
    ) -> None:
        self._keep_running()
        self._pending = kind
        # back, or stuck, from now on unless it carries on
        self.cycle_stopped = dt_util.utcnow()
        self._end_at(due, then, context)
        self._save()

    async def _settled(self, context: Context, now: datetime) -> None:
        self._end_waited()
        self._pending = None
        self.running = False
        await self._ended(True, _later(context))

    async def _stuck_for_good(self, context: Context, now: datetime) -> None:
        # stopped where it is, so no end to tell, only that it can't go on without someone
        self._end_waited()
        self._pending = None
        self.running = False
        await self._ended(False, _later(context))
        await self._stuck(_later(context))

    async def _stuck(self, context: Context) -> None:
        stuck = STUCK_MESSAGES.get(self.hass.config.language.split("-")[0], STUCK_MESSAGES["en"])
        message = stuck.replace(NAME_PLACEHOLDER, self.name)
        # with what's wrong where it says, in place of that having been told
        key = VACUUM_FAULT_KEYS[0]
        fault = self._known(self.fault_ids.get(key)) if self.notify_fault else None
        if fault is None or fault.state in FAULTS_NONE:
            await self._tell_fault(message, None, context)
            return
        self._stop_fault(key)
        self._faults_told[key] = fault.state
        self._save()
        await self._tell_fault(f"{message}: {self._translated(fault)}", key, context)


def _fault_sensor(entity: er.RegistryEntry) -> bool:
    """A sensor of what's wrong with a robot vacuum or its dock, as Roborock's, or a problem binary sensor whose key
    says it's an error, as the Narwal's"""
    key = entity.translation_key or ""
    if entity.domain == "sensor":
        return key in VACUUM_FAULT_KEYS
    return (
        entity.domain == "binary_sensor"
        and (entity.device_class or entity.original_device_class) == BinarySensorDeviceClass.PROBLEM
        and (key == VACUUM_PROBLEM_FAULT_KEY or key.endswith(f"_{VACUUM_PROBLEM_FAULT_KEY}"))
    )


def _no_fault(state: State) -> bool:
    """Nothing wrong: a fault sensor with none, or that nobody need do anything about, or a problem sensor off"""
    if state.domain == "binary_sensor":
        return state.state != STATE_ON
    return state.state in FAULTS_NONE
