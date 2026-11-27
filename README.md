[![Donate with PayPal.me](https://img.shields.io/badge/Donate-PayPal.me-0070BA?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/VitalijBleich)

# kbm2pad

**Play PS5 games over Remote Play with keyboard and mouse.**

kbm2pad turns your keyboard and mouse into a virtual DualShock 4 controller. chiaki-ng or Sony's official PS Remote Play app sees that controller like a real gamepad on a USB cable and sends the input to the PS5.

```
keyboard / mouse  →  kbm2pad  →  virtual DualShock 4  →  chiaki-ng or PS Remote Play  →  PS5
```

It was built for GTA 6, with separate layouts on foot and in a vehicle. Every key can be rebound, so it works with other games too.

![Overview](docs/overview.png)

## Features

- **Mouse as the right stick** for looking and aiming, with adjustable speed, smoothing and curve
- **Two layouts**: one on foot, one for driving (throttle and brake on `W` / `S`)
- **Driving mode on `F`**: hold = get in and switch to the driving layout, tap = on foot
- **Overlay in the game window** that shows which layout is active
- **Stick mode for minigames** (such as breaking into a car): the mouse moves both sticks and they stay where you leave them
- **Only active in the game window**: mouse and keyboard work normally everywhere else
- **Six languages**: English, Deutsch, Français, Español, Italiano, Português
- All settings are saved automatically

## Requirements

- Windows 10 or 11 (64-bit)
- A PS5 with Remote Play enabled
- [chiaki-ng](https://github.com/streetpea/chiaki-ng) or Sony's official [PS Remote Play](https://remoteplay.dl.playstation.net/remoteplay/lang/en/) app
- The ViGEmBus driver – the kbm2pad installer sets it up for you

## Installation

1. Download **`kbm2pad-Setup.exe`** from [Releases](../../releases/latest).
2. Run it. Windows shows a SmartScreen warning because the EXE is not signed: **More info → Run anyway**.
3. Pick your language at the top right and click **Install**. The setup copies the program, installs the controller driver (ViGEmBus, asks for administrator rights once) and creates shortcuts.

If you would rather not install anything, download `kbm2pad.exe` and run it directly. If the driver is missing, the program offers to install it.

## How to play

1. **Start kbm2pad.** The overview must say "DualShock 4 connected".
2. **Start chiaki-ng or PS Remote Play** and connect to your PS5. Always in this order, so the app finds the controller. Do not plug a real controller into the PC as well.
3. **Click into the game window.** Mouse and keyboard now control the controller.
4. **Press `F8` or the Windows key** to get mouse and keyboard back.

| Key | Effect |
| --- | --- |
| `F8` | kbm2pad on / off |
| `F9` | Driving layout on / off, without sending a button to the game |
| `F6` / `F7` | Mouse slower / faster |

## Default bindings

Every key can be changed under **Settings → Key bindings**: click a field and press the new key, right-click clears the binding.

![Key bindings on foot](docs/keys-on-foot.png)

### On foot

| Input | Controller |
| --- | --- |
| `W` `A` `S` `D` | Left stick (move) |
| Mouse | Right stick (look, aim) |
| Left mouse button | R2 (shoot) |
| Right mouse button | L2 (aim) |
| `Space` | □ |
| Left `Shift` | ✕ |
| `R` | ○ |
| `F` | △ (enter / exit) |
| `G` | △ (exit, then always on foot) |
| `Tab` | L1 |
| `Q` | R1 |
| Left `Ctrl` | L3 |
| `C` or middle mouse button | R3 |
| Left `Alt` (hold) | Walk slowly |
| Arrow keys, mouse wheel | D-pad |
| `Esc` or `M` | Options |
| `V` | Touchpad |
| `Home` | PS button |
| `X` | Stick mode on / off |

### In a vehicle

| Input | Controller |
| --- | --- |
| `W` | R2 (throttle) |
| `S` | L2 (brake, reverse) |
| `A` `D` | Left stick (steer) |
| Mouse | Right stick (camera) |
| `Space` | R1 (handbrake) |
| Left mouse button or `Tab` | L1 |
| Right mouse button or `Q` | □ |
| Left `Shift` | ✕ |
| `R` | ○ |
| `E` or left `Ctrl` | L3 (horn) |
| `Numpad 8` / `Numpad 5` | Left stick up / down |
| `F` / `G` | △ (exit) |

![Key bindings in a vehicle](docs/keys-driving.png)

## Driving mode

The game runs on the PS5, so kbm2pad cannot tell whether you are sitting in a car. Switching is therefore tied to the key you use to get in:

- **Hold `F`** (0.4 s or longer): get in. After 1.5 s the driving layout is active.
- **Tap `F`**: △ without a vehicle, or get out. The on-foot layout is active afterwards.
- **`G`**: get out, and the on-foot layout is always active afterwards.
- **`F9`**: switch the layout by hand if it ever does not match.

A small overlay at the top of the game window shows which layout is active:

![Overlay: ON FOOT, DRIVING in 1.2 s, DRIVING](docs/overlay-mode.png)

Hold duration, delay, sound and overlay are set under **Settings → Driving mode**. You can also turn the automatic switching off completely there.

![Driving mode settings](docs/driving-mode.png)

## Stick mode for minigames

Some minigames want you to move both sticks slowly and hold them in position, for example when breaking into a car. That is what stick mode is for:

- **`X`** turns it on and off.
- **The mouse moves the right stick**, and it stays where it is when you stop moving the mouse.
- **The left stick follows mirrored**: mouse to the right means right stick right, left stick left.
- **Right mouse button** puts both sticks back in the center.

![Overlay in stick mode](docs/overlay-stick.png)

Mirroring can be turned off under **Settings → Mouse**. The mouse then moves the right stick, and the left stick while you hold the left mouse button.

## Mouse settings

Speed, smoothing, curve and the Y axis are set under **Settings → Mouse**.

![Mouse settings](docs/mouse.png)

If aiming feels sluggish, the game's own settings help the most: raise the aim sensitivity, set the dead zone as low as possible and turn aim acceleration off.

## Languages

The interface starts in English. Change it under **Settings → General → Language**; the change applies immediately. The installer has the same choice at the top right and passes it on to the program.

![The interface in German, French, Spanish and Italian](docs/languages.png)

Translations live in [`kbm2pad_i18n.py`](kbm2pad_i18n.py). To add a language, add its code and name to `LANGS` and one more column to each row. Corrections from native speakers are welcome.

## Using PS Remote Play instead of chiaki-ng

Under **Settings → General → Play via** you choose in which program kbm2pad is active. The default is chiaki-ng and PS Remote Play together. For a different program, enter part of its EXE name.

## Troubleshooting

| Problem | Solution |
| --- | --- |
| "No virtual controller" | The ViGEmBus driver is missing. Run the setup again or click "Install driver" in the program, then restart kbm2pad. |
| The game does not react | Start kbm2pad first, then chiaki-ng or PS Remote Play. The overview must say "Active" as soon as the game window is in front. |
| The overview stays on "Ready" | The program name under Settings → General does not match your streaming program. |
| Mouse and keyboard are stuck in the game | Press `F8` or the Windows key. |
| Wrong layout in the car or on foot | `F9` switches it. |

## Status

Input conversion, the switching logic and the interface have been checked with simulated input on Windows 11. A test in GTA 6 over a real PS5 connection is still outstanding – feedback is welcome as an [issue](../../issues). The translations other than English and German have not been reviewed by native speakers.

## Running from source

Python 3.11 or newer is required.

```powershell
pip install -r requirements.txt
```

```powershell
python kbm2pad_gui.pyw
```

`pip install vgamepad` also sets up the ViGEmBus driver. Without the driver, `python kbm2pad.py --dry-run` just prints the computed controller values.

`build.ps1` builds both EXE files into the `dist` folder with PyInstaller:

```powershell
pip install pyinstaller
```

```powershell
.\build.ps1
```

| File | Contents |
| --- | --- |
| `kbm2pad.py` | Engine: keyboard and mouse hooks, conversion, virtual controller |
| `kbm2pad_gui.pyw` | Interface and overlay |
| `kbm2pad_i18n.py` | Interface languages |
| `kbm2pad_setup.py` | Installer |
| `build.ps1` | Builds `kbm2pad.exe` and `kbm2pad-Setup.exe` |

Code comments are currently in German.

## Notes

- kbm2pad is a private hobby project and is not affiliated with Sony Interactive Entertainment or Rockstar Games. PlayStation, PS5, DualShock and GTA are trademarks of their respective owners.
- Keyboard and mouse can be against the rules of a game or platform in online play. Use it at your own risk.
- The EXE files contain third-party components: [ViGEmBus and ViGEmClient](https://github.com/nefarius/ViGEmBus) (Nefarius Software Solutions, BSD-3-Clause), [vgamepad](https://github.com/yannbouteiller/vgamepad) (Yann Bouteiller, MIT), [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) (Tom Schimansky, MIT).
