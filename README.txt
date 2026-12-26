Tapsquatch - beta v0.9.6  (formerly called ControlBridge)
Made by Silverback
==============================

Play keyboard-only PC games with a PS5 DualSense, using the buttons the
PlayStation version of the game used. First game: Splinter Cell: Pandora
Tomorrow (Steam), with the PS2 layout.

Contact: tapsquatch@madebysilverback.com

DualSense and PlayStation are trademarks of Sony Interactive Entertainment
Inc. Tapsquatch is an independent project and is not affiliated with or
endorsed by Sony.

Installed with Tapsquatch-Setup.exe? Use the Start menu shortcuts.
Running from the zip? Use Start.bat and Button Prompts.bat (they need
Python: https://www.python.org/downloads/ - tick "Add python.exe to PATH").


ONE-TIME SETUP
--------------
1. Turn off Steam Input for the game (otherwise Steam grabs the controller):
   Steam > Library > right-click Splinter Cell: Pandora Tomorrow >
   Properties > Controller > choose "Disable Steam Input".
2. Connect the DualSense by USB cable or Bluetooth.
3. Open Tapsquatch. Press buttons: they light up blue on the controller
   picture, so you can check everything works.
4. (Optional) Click "Button prompts" (game closed). Choose 1 to preview,
   then 2 to apply. On-screen hints like "Press Space" become
   "Press Cross". Choose 3 any time to undo.


PLAYING
-------
1. Open Tapsquatch and leave it open.
2. Start the game from Steam.
3. When the game window is in front, the right side of Tapsquatch shows
   "Playing now" and the PS2 layout. Alt+Tab away and it pauses itself.
4. HOLD THE PS BUTTON to see the button list over the game. (Shows when
   the game is in a window or borderless window; Alt+Enter switches.)

Analog speed: like on PS2, push the left stick further to move faster.

HELP CONFIRM LAYOUTS (optional): Tapsquatch asks once whether it may send
an anonymous note when you play, saying whether the layout's buttons
matched the game's own key settings. When 2 or more PCs confirm a game,
its layout is marked as confirmed for everyone. Nothing about you or your
PC is sent. Change it any time in Settings. Details: Privacy on the website.

HOW DID IT PLAY? After you've played a game whose layout hasn't been checked
yet, Tapsquatch asks how it went. One click, no account:
- "Everything worked": when 2 players say so, the layout is marked as checked.
- "Some buttons were wrong": change them in the window that opens, press Save,
  then "Share my fix". When 2 players make the same change, it's fixed for
  everyone.
Nothing is sent unless you press one of those buttons, and it's anonymous.

THE PS BUTTON
- Hold PS while playing: the button list for the game. Old DirectX 8 games
  like Pandora Tomorrow draw over everything in full screen, so for those
  Tapsquatch adds a small free graphics helper (d3d8to9) to the game's
  folder while the game is closed. It lets Windows show the list on top.
  It needs Microsoft's DirectX runtime, which most gaming PCs already have
  (if not: search "DirectX End-User Runtime" on microsoft.com). Your own
  graphics fixes are never replaced. Turn it off in Settings; Tapsquatch
  Prompts, option 3, removes it.
- A quick press of PS: Windows opens the Xbox Game Bar. If you'd rather it
  didn't, turn off "Open Xbox Game Bar using this button on a controller"
  in Windows Settings > Gaming > Xbox Game Bar.

PANDORA TOMORROW: when a level has loaded, press Triangle to continue.
That starts the level and switches the controller to game controls.

NEW IN 0.9.6
- Tapsquatch asks how a new layout played, and you can share button fixes
  with everyone in one click.
- The library can include layouts written by AI for well-known games with no
  public controls page. They show "Not checked yet" until players confirm them.

NEW IN 0.9.5.1
- No more wait when a game starts or when you switch back to it: the
  controller works straight away.
- Cross skips intro videos when a game has just started.
- Tapsquatch starts with Windows and waits in the tray (bottom right, by
  the clock). Closing the window keeps it running; right-click the tray
  icon to quit. Turn this off in Settings.
- It updates itself when a new version is out (never during a game).
- Menu controls switch on and off by themselves once Tapsquatch has
  learned a game (it watches the mouse pointer while you play).
- Play buttons for your installed games, and "Checked" / "Untested" labels.
  On an untested game, tell us "Works well" or "Something's wrong".
- PlayStation buttons in the game's own hints for more games. Some old
  games can't show a name for number keys or F keys (1-0, F1-F12), so in
  Pandora Tomorrow those actions move to other keys (e.g. the OPSAT from
  F1 to Num 5). The controller is unaffected; on the keyboard, see the
  game's controls menu. Tapsquatch Prompts, option 3, puts it all back.
- Lightbar: orange in game, blue when menu controls are on.
- Experimental, off unless you turn it on in Settings: run old full-screen
  games in a borderless window so the PS button list can show on top.
  Not for Pandora Tomorrow (the game resets it and opens in small windows).
  Turning it off puts those games back to full screen.
- If the controller seems to do nothing in a game, press R1 or any other
  trigger or shoulder button: it switches from menu controls to game controls.
- "Send a log" (bottom of the window) opens the folder with a log file.
  If something doesn't work, send that file to tapsquatch@madebysilverback.com.

MENU CONTROLS (new in 0.9.3): in games whose menus need a mouse pointer,
Tapsquatch switches to menu controls when you pause or open a menu:
both sticks and the D-pad move the pointer, Cross selects, Circle goes
back. It switches back when you close the menu. If it ever gets out of
step, PS + Options switches between game and menu controls by hand.

BUTTON HINTS (0.9.5): for games marked for it (Pandora Tomorrow so far),
Tapsquatch does this by itself when the game comes to the front - restart
the game once to see them. For other games run "Tapsquatch Prompts" from
the Start menu and pick your game. It changes the game's own on-screen hints to
your PlayStation buttons (e.g. "press the Equip key (Square)"), shows you
every change first and keeps the originals so it can undo them. In
Pandora Tomorrow it also turns the old Xbox button names in the gadget
help into your PlayStation buttons.

HOLD BUTTONS (new in 0.9.3): some games put extra actions behind a held
button, e.g. in Pandora Tomorrow tap L2 to whistle, or hold L2 and press
D-pad Up/Down to zoom. Hold PS to see them all, plus any of the game's
keys that are only on the keyboard.


THE GAME LIBRARY
----------------
Tapsquatch downloads new game layouts from the online library when it
starts and every 6 hours while it's open (when you're online). New layouts
never switch in the middle of a game: they load once you leave it. While no game is in front, it lists the
games you have installed that it has a layout for.

Library layouts don't fix the keys: when a game starts, Tapsquatch reads
that game's own settings file on your PC and uses YOUR keys. Under each key
it says where the key came from:
  From your game      read from the game's settings on this PC
  Normal key          the game's usual key (no settings file found yet)
  Not found           check this one in the game's Controls menu

Something wrong? Click "Report a problem". It opens a ready-filled post;
after two reports for the same game the layout is rebuilt automatically.


SETTINGS (CAMERA, STICKS, CHANGING BUTTONS)
-------------------------------------------
Click "Settings" in Tapsquatch and pick the game at the top.
- Camera: speed, fine aiming near the centre, deadzone, invert up/down.
- Movement: deadzone, "push further to move faster" and its speed steps.
- Buttons: click Change next to a button, then press the key (or click
  the mouse button) you want. Reset puts the normal key back.
Click Save. The changes apply when you go back to the game.
Your settings are kept separately, so library updates never wipe them.


IF A BUTTON DOES THE WRONG THING
--------------------------------
The easiest fix: Settings > Buttons > Change (see above).
Or by hand:
Keys marked "Check in game" were best guesses.
1. In the game: Options > Controls, note the key for that action.
2. Click "Game profiles". Copy the game's .json file from the "library"
   folder into the profiles folder itself (your copy always wins over the
   library), and open your copy in Notepad.
3. Add a "key" for that button, e.g. "key": "R". Save.
   Tapsquatch reloads it straight away. Then run Button prompts > 2
   again so the on-screen hints match.

Even easier: Button prompts > 4 makes prompt_scan_report.txt - send it to
me. It lists the game's real key bindings so the guesses can be fixed.

Key names you can use: A-Z, 0-9, F1-F12, SPACE, ENTER, ESCAPE, TAB,
LSHIFT, RSHIFT, LCTRL, RCTRL, LALT, UP, DOWN, LEFT, RIGHT, INSERT, DELETE,
HOME, END, PAGEUP, PAGEDOWN, NUMPAD0-NUMPAD9, NUMPAD_PERIOD, NUMPAD_ENTER,
MOUSE_LEFT, MOUSE_RIGHT, MOUSE_MIDDLE, WHEEL_UP, WHEEL_DOWN, NONE.


MAKING A PROFILE FOR ANOTHER GAME (AI HELP)
-------------------------------------------
Click "Make a profile" (or Profile Maker.bat from the zip).
1. Type the game's name and which PlayStation version to copy (e.g. PS2).
2. It finds the game and reads the PC key bindings from the game's own
   settings files.
3. Paste the PlayStation controls (from the manual, GameFAQs, a wiki),
   then type END on its own line.
4. Copy-and-paste mode (free, the default): Notepad opens with a prompt.
   Copy it, paste it into Claude (claude.ai), paste Claude's reply into
   the second Notepad window, save, and press Enter in the tool.
   Automatic mode (also free): option 2, add a free Gemini key from
   aistudio.google.com (no card needed) and the tool asks the AI by itself.
5. The new profile is saved in the profiles folder and Tapsquatch uses
   it straight away. Buttons the AI wasn't sure about say "Check in game".
Tip: if no bindings are found, open the game, change any key in its
Controls menu and change it back, then quit and try again.
Any AI key you add is stored in the profile_maker folder on this PC only.


KNOWN LIMITS OF THIS PROTOTYPE
------------------------------
- Prompts show button names as words (Cross, Triangle...), not symbols:
  old game fonts can't draw the PlayStation shapes.
- If Steam "verifies" or updates the game, run Button prompts > 2 again.
- If the game is run "as administrator", run Tapsquatch that way too.
- Don't use with online games that have anti-cheat.
- Uninstalling Tapsquatch puts the games' original prompts back.
