# KeySnap

SOCD (Simultaneous Opposing Cardinal Directions) resolver for Windows. Enables last-input-wins directional input on any keyboard — the same feature built into high-end gaming keyboards like the Razer Huntsman V3.

Uses the [Interception kernel driver](https://github.com/oblitum/Interception) to operate below Windows Raw Input, so it works with all games including Overwatch, CS2, and others that bypass OS-level hooks.

## What it does

When you press two opposing directional keys at the same time (e.g. **A + D**), keyboards normally either cancel both inputs or produce unpredictable movement. KeySnap intercepts those conflicts and applies **last-input-wins**: whichever key you pressed most recently takes priority, instantly and cleanly.

- Hold **A**, tap **D** → immediately registers **D** with no stutter
- Release **D** while still holding **A** → instantly snaps back to **A**
- Works for **A/D**, **W/S**, and all four arrow keys out of the box
- Configurable — add any key pairs you want

## Requirements

- Windows 10 or 11 (64-bit)
- Python 3.8+
- Administrator privileges

## Installation

### Step 1 — Install the Interception driver

Open PowerShell **as Administrator** in the KeySnap folder and run:

```powershell
Set-ExecutionPolicy Bypass -Scope Process -Force
.\install.ps1
```

This will:
1. Download the Interception driver package from GitHub
2. Copy `interception.dll` into the KeySnap folder
3. Install the kernel driver
4. Prompt you to reboot

**You must reboot before KeySnap will work.**

### Step 2 — Install Python dependencies

```
pip install -r requirements.txt
```

### Step 3 — Run KeySnap

Double-click the **KeySnap** shortcut on your desktop, or run:

```
python keysnap.py
```

KeySnap will prompt for Administrator privileges on launch — this is required for the kernel driver to function.

## Usage

Once running, KeySnap appears in the **system tray** (bottom-right of your taskbar).

| Action | Result |
|---|---|
| Left-click tray icon | Toggle SOCD on / off |
| Right-click → Exit | Quit the app |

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
- Supported key names: letter keys (`a`–`z`), `space`, `up`, `down`, `left`, `right`, `esc`

## Logs

KeySnap writes a log to `keysnap.log` in the app folder. To watch it live from Git Bash:

```bash
tail -f /c/Users/$USER/Documents/projects/keysnap/keysnap.log
```

Or run directly in a terminal to see output in real time:

```bash
cd /c/Users/$USER/Documents/projects/keysnap
python keysnap.py
```

## Uninstalling the driver

Open PowerShell as Administrator in the KeySnap folder:

```powershell
& "$env:TEMP\InterceptionSetup\Interception\command line installer\uninstall-interception.exe" /uninstall
```

Then reboot.

## How it works

Most games use **Windows Raw Input** (`RegisterRawInputDevices`) to read keyboard data directly from the device driver, bypassing the normal OS message queue. Standard keyboard hook libraries (`WH_KEYBOARD_LL`) intercept the message queue only, which is why typical software SOCD tools don't work in games.

The **Interception driver** is a kernel-mode filter that sits between the physical device and the entire OS stack — below Raw Input. KeySnap reads your physical keypresses, applies SOCD logic, and forwards the resolved input before any application (game or otherwise) ever sees it.

## Game compatibility

| Anti-cheat | Status |
|---|---|
| None / VAC (CS2, Valve games) | Works |
| Overwatch (Warden) | Works |
| BattlEye | Generally works — check your game's policy |
| EAC (Easy Anti-Cheat) | Generally works — check your game's policy |
| Vanguard (Valorant) | May flag kernel drivers — check current policy |

## Dependencies

| Package | Purpose |
|---|---|
| [Interception driver](https://github.com/oblitum/Interception) | Kernel-level input filter (installed via install.ps1) |
| [pystray](https://github.com/moses-palmer/pystray) | System tray icon |
| [Pillow](https://python-pillow.org/) | Icon rendering |
