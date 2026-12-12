<img src="custom_components/ovenbird/brand/logo.png" alt="ovenbird" width="250">

# ovenbird for Home Assistant

This integration connects Home Assistant to [ovenbird](https://github.com/dennisbakhuis/ovenbird), the open source heat pump controller. ovenbird runs as its own service. This integration reads it over its HTTP API and lets you use the everyday actions from Home Assistant.

What you get:

* A **watchdog**. Home Assistant tells you when ovenbird stops or is unhealthy, with a normal automation. You no longer need an outside dead man ping service.
* **Entities** for dashboards, history and automations.
* **Actions** for pause, resume, boost, away, wood stove mode and a test notification.
* A **dashboard card** that loads by itself.

<img src="docs/images/card.png" alt="The ovenbird card: room temperature, water setpoint and outside temperature" width="500">

## Requirements

* ovenbird 0.6.2 or newer, which speaks API version 1.
* An operate token on the ovenbird side: set `OVENBIRD_OPERATE_TOKEN` to a random text of at least 32 characters and restart ovenbird.
* Home Assistant 2026.10 or newer.
* Home Assistant must reach ovenbird over the network, for example `http://ovenbird.local:8080`.

## Install through HACS

HACS is built into Home Assistant as the Marketplace from 2026.11. The steps are the same.

1. Open HACS (or the Marketplace).
2. Open the menu with the three dots and choose **Custom repositories**.
3. Add `https://github.com/dennisbakhuis/ovenbird-ha-integration` with the type **Integration**.
4. Search for **ovenbird** and download it.
5. Restart Home Assistant.

## Set up

1. Go to **Settings**, **Devices & services**, **Add integration** and pick **ovenbird**.
2. Enter the address of ovenbird and the operate token.
3. Turn off the certificate check only when ovenbird uses a self signed certificate that you trust.

The integration checks that ovenbird answers, that it speaks API version 1, and that the token works for actions. When the token stops working later, Home Assistant asks you for a new one. You can change the address or the token at any time with **Reconfigure**.

Under **Configure** you can set how often Home Assistant reads ovenbird. The default is every 30 seconds.

## The watchdog

The **Connection** sensor is on while Home Assistant can read ovenbird. It turns off when ovenbird cannot be reached. It never becomes unavailable, so an automation can react to it. This also works when Home Assistant starts while ovenbird is down.

The **Health** sensor shows a problem when ovenbird answers but says it is not ready, for example when the MQTT broker or HeishaMon is gone. The attribute `reason` says which check fails.

The **Alarm** sensor shows a problem while ovenbird has a warning or critical alarm. The attributes `codes` and `messages` list them. **Active alarms** counts every active alarm, info included.

After 15 minutes without contact, Home Assistant also shows a repair notice. It goes away by itself when ovenbird answers again.

### Example: notify me when ovenbird is gone

Replace `notify.mobile_app_my_phone` with your own notify action. Check the entity ID under **Settings**, **Entities**: with Home Assistant in another language than English, the ID follows that language.

```yaml
alias: ovenbird is unreachable
description: Notify me when Home Assistant has not reached ovenbird for 15 minutes.
triggers:
  - trigger: state
    entity_id: binary_sensor.ovenbird_connection
    to: "off"
    for:
      minutes: 15
actions:
  - action: notify.mobile_app_my_phone
    data:
      title: ovenbird is unreachable
      message: >-
        Home Assistant has not reached ovenbird for 15 minutes.
        Problem: {{ state_attr('binary_sensor.ovenbird_connection', 'problem') }}.
mode: single
```

The same pattern works for `binary_sensor.ovenbird_health` and `binary_sensor.ovenbird_alarm` with `to: "on"`.

## Entities

All entities belong to one device called ovenbird. The IDs below are the ones you get with Home Assistant in English.

| Entity | What it shows | Enabled by default |
|---|---|---|
| `binary_sensor.ovenbird_connection` | Home Assistant can read ovenbird | yes |
| `binary_sensor.ovenbird_health` | ovenbird is not ready, with the reason | yes |
| `binary_sensor.ovenbird_alarm` | a warning or critical alarm is active | yes |
| `binary_sensor.ovenbird_sending_to_pump` | ovenbird sends its values to the heat pump | yes |
| `binary_sensor.ovenbird_away` | an away period is set | yes |
| `binary_sensor.ovenbird_heishamon` | HeishaMon is alive (diagnostic) | yes |
| `binary_sensor.ovenbird_notifications` | a notification channel fails (diagnostic) | yes |
| `binary_sensor.ovenbird_mqtt_broker` | ovenbird is connected to MQTT (diagnostic) | no |
| `binary_sensor.ovenbird_compressor` | the compressor runs | no |
| `binary_sensor.ovenbird_defrost` | the heat pump defrosts | no |
| `sensor.ovenbird_control_mode` | automatic, shadow, paused, manual or off | yes |
| `sensor.ovenbird_water_setpoint` | the water temperature ovenbird decided | yes |
| `sensor.ovenbird_pump_water_target` | the water target the heat pump reports | yes |
| `sensor.ovenbird_room_temperature` | the room temperature ovenbird uses | yes |
| `sensor.ovenbird_room_target` | the room target of the latest decision | yes |
| `sensor.ovenbird_outside_temperature` | the outside temperature of the heat pump | yes |
| `sensor.ovenbird_decision_reason` | why ovenbird chose this setpoint, with the full explanation as attribute | yes |
| `sensor.ovenbird_active_alarms` | the number of active alarms | yes |
| `sensor.ovenbird_boost_ends` | when the boost ends | yes |
| `sensor.ovenbird_away_ends` | when the away period ends | yes |
| `sensor.ovenbird_last_decision` | when ovenbird last decided (diagnostic) | yes |
| `sensor.ovenbird_version` | the ovenbird version (diagnostic) | yes |
| `sensor.ovenbird_notification_status` | the verdict of the notifier (diagnostic) | yes |
| `sensor.ovenbird_outlet_temperature` | the water leaving the heat pump | no |
| `sensor.ovenbird_inlet_temperature` | the water returning to the heat pump | no |
| `sensor.ovenbird_heat_delivered` | space heating power | no |
| `sensor.ovenbird_started` | when the ovenbird service started (diagnostic) | no |
| `switch.ovenbird_control` | on while ovenbird is automatic and not paused; turn off to pause, on to resume. Only available when ovenbird is set to automatic. Attributes: effective mode, reset pending, command hold | yes |
| `switch.ovenbird_boost` | start or end a boost with the ovenbird defaults | yes |
| `switch.ovenbird_wood_stove_mode` | start or end wood stove mode | yes |
| `button.ovenbird_send_test_notification` | send a test notification (diagnostic) | yes |

## Actions

| Action | Fields |
|---|---|
| `ovenbird.pause` | `reason` (optional) |
| `ovenbird.resume` | none |
| `ovenbird.start_boost` | `offset` in K or `target_temperature` in °C; `duration` or `until`; all optional |
| `ovenbird.end_boost` | none |
| `ovenbird.set_away` | `until` (required), `target_temperature`, `comfort_lead` |
| `ovenbird.end_away` | none |
| `ovenbird.set_wood_stove` | `active` (required), `until` |
| `ovenbird.send_test_notification` | none |

Every action also takes `config_entry_id`. You can leave it out when you have one ovenbird.

Why both entities and actions: the switches and buttons cover the common case in one tap, with the defaults that ovenbird has. The actions are for automations and scripts that need their own values, such as an away period until a date. An away period always needs an end time, so it is only an action, and the **Away** sensor shows its state.

Pause and resume both work with the operate token. The token cannot change ovenbird settings. Pause and resume need ovenbird to be set to automatic; in shadow, manual or off mode the **Control** switch is unavailable.

When ovenbird refuses an action, you see its reason in Home Assistant. For example: a boost while away is set, a value outside the allowed range, or a test notification less than 30 seconds after the last one.

## Dashboard card

The integration ships a dashboard card called `ovenbird-card`. Home Assistant loads it by itself, so you do not need to add a resource. Pick **ovenbird** in the card picker of your dashboard, or add it in YAML. With one ovenbird it needs no options.

| Boost running, dark theme | Alarm | ovenbird unreachable |
|---|---|---|
| <img src="docs/images/card-boost-dark.png" alt="Card with a boost running in a dark theme" width="320"> | <img src="docs/images/card-alarm.png" alt="Card with a critical alarm and other active alarms" width="240"> | <img src="docs/images/card-unreachable.png" alt="Card when ovenbird cannot be reached" width="240"> |

The card is read-only by default. It shows:

* One status: all fine, attention (an alarm or a health problem, with the first message) or unreachable (with the time since). A problem or an unreachable ovenbird fills a colored banner at the top.
* The room temperature with its target, the water setpoint next to what the pump reports, and the outside temperature. A small info icon next to the water setpoint explains in plain words why ovenbird chose it, on hover or keyboard focus. Tap the icon to open the details.
* The control mode as a quiet line under the card name. When the mode is automatic but ovenbird is not sending to the heat pump, it says "Not sending" instead. Hover it for a longer explanation.
* A boost (with end time and time left), an away period and wood stove mode, each only while it is active.
* An icon next to the name that opens the ovenbird app in a new tab. It also shows while ovenbird is unreachable. While ovenbird is paused, a short line says to resume with the Control switch.
* Optional controls for boost, wood stove mode and pause, off by default. Pause asks for a confirmation inside the card and uses the Control switch. The card has no resume control; resume with the Control switch or the resume action.
* A short list "Also active" with the other active alarms. The most serious problem is in the banner and is not repeated in the list.

Tap a value to open its more info dialog. The card finds its entities through the entity registry, so it works with Home Assistant in any language. Entities you disabled are left out. The texts are in English and Dutch, following your Home Assistant language, and numbers and times follow your locale.

| Option | Default | What it does |
|---|---|---|
| `device_id` | the only ovenbird | The ovenbird device to show. Only needed when you have more than one. The visual editor offers a device picker. |
| `name` | `ovenbird` | The title of the card. |
| `compact` | `false` | Smaller values, no explanations. |
| `show_alarms` | `true` | Show the list of active alarms. |
| `show_link` | `true` | Show the icon that opens ovenbird. |
| `url` | the address of the device | The address the link opens. By default it is the address you set up the integration with. Set it when that address is not the one your browser can reach, for example `https://ovenbird.example.org`. Must start with http or https. |
| `show_controls` | `false` | Show the controls. Active boost, away and wood stove rows show either way. |
| `show_boost` | `true` | With `show_controls`: show the boost control. |
| `show_wood_stove` | `true` | With `show_controls`: show the wood stove control. |
| `show_pause` | `true` | With `show_controls`: show the pause control. |

```yaml
type: custom:ovenbird-card
name: Heating
compact: false
show_controls: true
show_pause: false
url: https://ovenbird.example.org
```

The card is one plain JavaScript file in `custom_components/ovenbird/frontend`. Its tests, lint and a visual check page are under `card` and run with `npm ci`, `npm run lint`, `npm run format:check` and `npm test`. `npm run screenshots` renders the card in several scenarios with Playwright.

## Limits

* Home Assistant polls. Each poll is three small requests (health, latest decision, snapshot). Every five minutes two more follow (notification status and system info).
* ovenbird offers no stable ID for an installation, so the integration identifies ovenbird by its address. Use **Reconfigure** when the address changes.
* ovenbird locks out an address after a few wrong tokens. Typing a wrong token in the setup form can briefly block Home Assistant from reading ovenbird too, since both come from the same address.
* The go live checklist and the trial status stay in the ovenbird app. They are heavy to compute and not useful every 30 seconds.

## Licence

Apache License 2.0. See [LICENSE](LICENSE).
