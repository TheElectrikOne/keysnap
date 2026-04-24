# KeySnap

SOCD (Simultaneous Opposing Cardinal Directions) resolver for Windows. Enables last-input-wins directional input on any keyboard — the same feature built into high-end gaming keyboards like the Razer Huntsman V3.

## What it does

When you press two opposing directional keys at the same time (e.g. **A + D**), keyboards normally either cancel both inputs or produce unpredictable movement. KeySnap intercepts those conflicts and applies **last-input-wins**: whichever key you pressed most recently takes priority, instantly and cleanly.

This means:
- Hold **A**, tap **D** → immediately registers **D** with no stutter
- Release **D** while still holding **A** → instantly snaps back to **A**
- Works for **A/D**, **W/S**, and all four arrow keys out of the box

Useful for counter-strafing in FPS games, precise platformer movement, and any scenario where fast direction changes matter.

## Requirements

- Windows 10 or 11
- Python 3.8+
- pip

## Installation

**1. Clone the repo**
```
git clone https://github.com/TheElectrikOne/keysnap.git
cd keysnap
```

**2. Install dependencies**
```
pip install -r requirements.txt
```

**3. Run the app**
```
python keysnap.py
```

The app will prompt for administrator privileges on launch — this is required for the keyboard hook to work inside elevated game processes. KeySnap runs silently in the background with no console window.

## Desktop shortcut

If you want a one-click launcher on your desktop:

1. Right-click `keysnap.py` → **Create shortcut**
2. Move the shortcut to your Desktop
3. Right-click the shortcut → **Properties**
4. Set **Target** to: `C:\Path\To\pythonw.exe "C:\Path\To\keysnap.py"`  
   (`pythonw.exe` runs the script without a console window)
5. Set the icon to `icon.ico`

## Usage

Once running, KeySnap appears in the **system tray** (bottom-right of your taskbar).

| Action | Result |
|---|---|
| Left-click tray icon | Toggle SOCD on / off |
| Right-click tray icon | Open menu |
| Menu → Exit | Quit the app |

The icon is **cyan** when active and **grey** when paused.

## Configuration

Edit `config.json` to change which key pairs are resolved:

```json
{
  "socd_pairs": [
    ["a", "d"],
    ["left", "right"],
    ["w", "s"],
    ["up", "down"]
  ],
  "start_enabled": true
}
```

- Add or remove pairs as needed
- Set `"start_enabled": false` to launch in a paused state
- Key names follow the [keyboard library's naming](https://github.com/boppreh/keyboard#keyboard.KEY_DOWN) — e.g. `"space"`, `"shift"`, `"f1"`

## Game compatibility

| Anti-cheat | Status |
|---|---|
| VAC (CS2, Valve games) | Works |
| No anti-cheat | Works |
| EAC / BattlEye / Vanguard | May flag OS-level keyboard hooks |

KeySnap uses a standard Windows keyboard hook (`SetWindowsHookEx`). Games with kernel-level anti-cheat (Vanguard, EAC, BattlEye) may detect this. Check your game's current policy before using in ranked/competitive modes.

## Dependencies

| Package | Purpose |
|---|---|
| [keyboard](https://github.com/boppreh/keyboard) | Low-level keyboard hook |
| [pystray](https://github.com/moses-palmer/pystray) | System tray icon |
| [Pillow](https://python-pillow.org/) | Icon rendering |
