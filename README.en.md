<p align="center"><img src="custom_components/priospotter/brand/icon.png" width="120" alt=""></p>

# PrioSpotter

[Deutsch](README.md) · **English**

**Shows what matters right now. In one list, on your iPhone and on your dashboard.**

PrioSpotter is an integration for Home Assistant. It gathers tasks, messages, open windows, events and more in one place and sorts them by importance. At the top is what needs you, below what is only good to know.

> [!WARNING]
> PrioSpotter is an overview, **not an alarm system**. It sends no messages. Smoke, gas and water detectors still have to make themselves heard.

![Dashboard card](docs/bilder/uebersicht.png)

*All pictures show an invented house.*

## What it does

- **Sorts by itself:** 🔴 alarm, 🟠 warning, 🟡 do it today, 🔵 info, ⚪ updates
- **Windows only when it matters:** nobody is at home, rain or a storm is coming, or it is cold and has been open for a while
- **Doors, gates, locks and lights:** when everybody is gone
- **Ticked off means done:** tasks and notifications are completed where they come from. Everything else stays away until something changes
- **Remind me later:** for some hours, until the evening, until tomorrow or for a week
- **One list per person,** and **own rules**, for example “order gas” below 20 %

## Install

[![Open PrioSpotter in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Piiisler&repository=PrioSpotter&category=integration)

Restart Home Assistant afterwards. You need Home Assistant 2026.11 or newer. Then **Settings › Devices & services › Add integration › PrioSpotter**, three short steps. Add the card **PrioSpotter** to a dashboard (`type: custom:priospotter-card`).

Tasks with a date appear 7 days before, you can change that. If something is told twice, for example every open window and your own summary message, enter its title under **Leave out these entries**.

## Widget

![Widget](docs/bilder/widget.png)

- **Home Assistant app:** add the to-do list widget and choose the list **Important**. You can tick off entries right there. For the lock screen use the **Details** widget with the sensor **Most important entry**.
  - **The list is missing?** The app remembers its lists and does not know new ones yet. In the app open **Settings › Widgets › Create widget › Add item**, pull the list down until it has reloaded, and go back without saving.
- **Own widget:** install [Scriptable](https://scriptable.app), paste [this script](docs/widget/PrioSpotter.js) and run it once. It asks for the address and a long-lived access token of Home Assistant and shows important things and infos together.

> [!IMPORTANT]
> The token opens your Home Assistant like a password. Best create a separate user without administrator rights for it. It stays in the keychain of your iPhone. If you lose the phone, delete the token in Home Assistant.

## Sort your own messages

If an automation writes into a to-do list, put 🔴, 🟠 or 🟡 in front of the title, or a line like `prio=alarm` into the description (`alarm`, `warning`, `today`, `info`).

## Actions

`priospotter.done` and `priospotter.snooze`

## Bugs, wishes, feedback

[**Tell us here**](https://github.com/Piiisler/PrioSpotter/issues/new/choose) and pick what fits. The diagnostics contain only numbers, no names and none of your entries.

## Privacy

Everything stays in your Home Assistant, without an account and without a cloud of its own. Chosen phones only get a request to reload their widgets, without any content.

[Changelog](CHANGELOG.md) (German) · [MIT licence](LICENSE)
