# Changelog

## 0.2.0

* New `Control` switch (`switch.ovenbird_control`) that replaces the pause button. It is on while ovenbird is automatic and not paused. Turn it off to pause and on to resume. It is only available when ovenbird is set to automatic, and shows the effective mode, a pending reset and a command hold as attributes.
* New `ovenbird.resume` action next to `ovenbird.pause`. Resume needs ovenbird's operate role only, from ovenbird 0.6.6 on; an older ovenbird refuses it (403).
* The card pauses through the Control switch.
* The pause button is removed. Automations that pressed it should call `switch.turn_off` on the Control switch or `ovenbird.pause`.

## 0.1.0 (2026-12-09)

First release.

* Config flow with URL and operate token, reauthentication, reconfigure and a poll interval option.
* Watchdog: a connection sensor that stays available, a health problem sensor, an alarm problem sensor and an active alarm count.
* Repair notices when ovenbird is unreachable for 15 minutes and when its API version is not supported.
* Sensors for the control mode, setpoints, temperatures, decision reason, boost and away, notifications and version.
* Switches for boost and wood stove mode, buttons for pause and the test notification.
* Actions: pause, start and end boost, set and end away, set wood stove mode, send a test notification.
* Diagnostics without the token, the address or other private values.
* English and Dutch translations.
* The `ovenbird-card` dashboard card, loaded without adding a resource: status, room and water temperatures, the reason for the decision, mode, boost, away and wood stove, active alarms, and an icon that opens the ovenbird app. The decision reason is a tooltip on an info icon, and the mode is a quiet line under the name, and other active alarms are listed under "Also active". It is read-only by default. Boost, wood stove and pause controls (with a pause confirmation) are switched on with `show_controls`. English and Dutch, a visual editor, and a compact mode.
