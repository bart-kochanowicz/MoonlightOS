# Dual-boot gaming PC: Windows and Bazzite

The gaming PC can start either Windows or [Bazzite](https://bazzite.gg/) from GRUB, each on its own
disk and each with its own Sunshine. MoonlightOS needs no setting for this. It streams from
whichever system is running, and its Wake-on-LAN packet wakes whichever one is asleep.

This is Bazzite on the gaming PC, as a Sunshine host. The client is unchanged: the M720q still runs
no Steam, Gamescope or desktop (see the known issue in [`implementation-plan.md`](implementation-plan.md)).

## How it works

- **Same address, same MAC.** Both systems use the same network card, so they share its MAC and,
  with a DHCP reservation, its IP address. `kiosk_start_host` and `kiosk_start_host_mac` stay as
  they are.
- **One magic packet for both.** The packet wakes the PC, and the system that went to sleep resumes.
  From power-off the BIOS starts the PC and GRUB boots its default entry. MoonlightOS cannot choose
  which system starts.
- **Two PCs in Moonlight.** Each Sunshine has its own host ID (UUID) and its own pairing, so
  Moonlight keeps two entries for the one address. Moonlight checks the ID of whatever answers at
  an address. When it streams to that address, the entry whose ID answers comes online and is used.
  The other entry shows as offline in Moonlight's menu.
- **Same app name on both.** Console mode starts `kiosk_start_app` by name, so both Sunshines need
  an app with exactly that name (`Steam Big Picture` here). On Windows it opens Big Picture. On
  Bazzite it means Game Mode (Steam in Gamescope), never Big Picture on the desktop.

## Sunshine on Bazzite

Bazzite recommends Homebrew for Sunshine on its Deck (Game Mode) images, because Game Mode needs
KMS capture ([Bazzite docs](https://docs.bazzite.gg/Advanced/sunshine/#setting-up-sunshine-on-deck-images)).
This is the setup on the host used here:

1. **Install:** `brew install lizardbyte/homebrew/sunshine`.
2. **KMS capture:** set `capture = kms` in `~/.config/sunshine/sunshine.conf` and give the binary its
   capabilities:

   ```sh
   sudo setcap cap_sys_admin,cap_sys_nice+p "$(readlink -f "$(command -v sunshine)")"
   ```

   A `brew upgrade` installs a new binary without them, so run `setcap` again after each upgrade.

   Also set `encoder = vaapi`. Sunshine picks its Vulkan encoder first on this GPU, and with it the
   Game Mode stream stays black. Gamescope's framebuffer is `XR30` (10-bit) with AMD DCC
   compression, a three-plane buffer. The desktop's is `AB48` with a single plane, which works with
   either encoder. VAAPI imports the framebuffer through EGL and shows the picture.
3. **Start with the session:** enable Sunshine's user unit, `app-dev.lizardbyte.app.Sunshine.service`
   in `~/.config/systemd/user/`. It is wanted by `graphical-session.target`. Let the Game Mode
   session start it as well:

   ```sh
   systemctl --user add-wants gamescope-session-plus@ogui-steam.service app-dev.lizardbyte.app.Sunshine.service
   systemctl --user add-wants gamescope-session-plus@steam.service app-dev.lizardbyte.app.Sunshine.service
   ```

   A switch from the desktop to Game Mode stops Sunshine with the KDE services. It can leave
   `graphical-session.target` active, and then nothing starts Sunshine again in Game Mode.
4. **mDNS:** Homebrew's D-Bus library looks for the system bus under the Homebrew prefix, so Sunshine
   cannot publish itself through Avahi. A drop-in for the unit fixes that:

   ```ini
   # ~/.config/systemd/user/app-dev.lizardbyte.app.Sunshine.service.d/bazzite-dbus.conf
   [Service]
   Environment=DBUS_SYSTEM_BUS_ADDRESS=unix:path=/run/dbus/system_bus_socket
   ```

5. **Virtual controller:** install Sunshine's udev rule for `uinput` as
   `/etc/udev/rules.d/60-sunshine.rules`.
6. **Wake-on-LAN:** Wake-on-LAN must be on in the BIOS and in each system. On Bazzite, turn it on in
   the NetworkManager profile, then reconnect:

   ```sh
   nmcli connection modify <profile> 802-3-ethernet.wake-on-lan magic
   sudo ethtool <interface> | grep Wake-on     # must show "Wake-on: g"
   ```

   Windows has its own setting on the network adapter (see [`home-assistant.md`](home-assistant.md)).
7. **Firewall:** Bazzite's default zone already allows TCP and UDP 1025-65535, which covers Sunshine.
8. **Web UI and name:** `origin_web_ui_allowed = pc` keeps the admin page on the PC itself
   (`https://localhost:47990`). `sunshine_name = Bazzite` gives this system its own name in
   Moonlight's menu.
9. **Game Mode as the start app:** Bazzite starts in Game Mode (its default login), so after a boot
   the stream shows Steam in Gamescope straight away. When Bazzite went to sleep in Desktop mode,
   the app switches to Game Mode instead of opening Big Picture on the desktop:

   ```json
   {
     "name": "Steam Big Picture",
     "detached": [
       "/bin/sh -c \"systemctl --user is-active --quiet gamescope-session-plus@steam.service gamescope-session-plus@ogui-steam.service || { sleep 3; exec steamosctl switch-to-game-mode; }\""
     ],
     "image-path": "steam.png",
     "prep-cmd": [
       {
         "do": "/var/home/<user>/.local/bin/moonlightos-composite on",
         "undo": "/var/home/<user>/.local/bin/moonlightos-composite off"
       }
     ]
   }
   ```

   The switch logs out of the desktop, so unsaved work there is lost. Sunshine stops with the
   desktop session and starts again in Game Mode. The client sees that as one failed stream, shows
   the loading screen again and reconnects. That works only once per wake: `kiosk-console` opens
   the menu after a second failed stream since the wake. Ending the stream leaves Game Mode running.
10. **Force Composite during a stream:** without it the Game Mode stream is black, while sound and
    the controller work. Gamescope shows its picture on two hardware planes of the same output, the
    primary and an overlay. Sunshine's KMS capture numbers planes, not outputs, so it maps the output
    to the last plane, the overlay. At capture time that plane has no framebuffer, and the log repeats
    `Couldn't get drm fb for plane [0]: Invalid argument`. Gamescope's `--disable-layers` did not
    change that. Steam's Force Composite (`GAMESCOPE_COMPOSITE_FORCE=1` on Gamescope's X root
    window) leaves a single plane. The app's prep command sets it before the stream and clears it
    afterwards, so local play keeps direct scan-out:

    ```sh
    #!/bin/sh
    # ~/.local/bin/moonlightos-composite on|off: does nothing outside Game Mode.
    systemctl --user is-active --quiet gamescope-session-plus@steam.service gamescope-session-plus@ogui-steam.service || exit 0
    value=1
    [ "${1:-on}" = off ] && value=0
    for display in $(pgrep -a Xwayland | grep -oE ' :[0-9]+'); do
        xprop -display "$display" -root -f GAMESCOPE_COMPOSITE_FORCE 32c -set GAMESCOPE_COMPOSITE_FORCE "$value"
    done
    [ "$value" = 1 ] && sleep 2
    exit 0
    ```

    It is a script and not a command in `apps.json`, because Sunshine replaces `$(...)` in app
    commands with environment variables.

## Pairing the second system

With Windows already paired, pairing by the IP address does not work. Moonlight finds the saved
Windows entry for that address. Then it sees a different host ID there (`Found unexpected PC` in the
log) and waits until the time limit.

Pair by a DNS name that resolves to the PC on the client instead, while the second system is running:

```sh
sudo moonlightos-pair gaming-pc.example.com
```

Moonlight does not know that name yet, so it adds a new PC for it. It also stores the IP address
for the new entry, and from then on the entry is found by the address as well. Check the result in
Sunshine's web UI under Clients. Copy the kiosk user's `Moonlight.conf` before pairing, and compare
afterwards that the Windows entry and its `srvcert` did not change.

Versions of `moonlightos-pair` before 2026-12-14 can report `Not paired (timed out)` here even though
pairing worked, because Moonlight stores the DNS name in lowercase.

## Tested and still open [HW]

Tested on 2026-12-14:

- Bazzite paired by DNS name, and the Windows pairing was kept.
- Console mode started a stream from Bazzite by itself, then still Big Picture on the desktop
  (4K60 HEVC, VA-API, stereo audio, controller).
- The Game Mode start app, with Bazzite in Desktop mode: Bazzite switched to Game Mode about 4 s
  after the client connected. On the first try Sunshine did not start in Game Mode, because
  `graphical-session.target` stayed active, so the client had nothing to reconnect to. On the second
  try it started, and the client reconnected to Game Mode by itself. The `add-wants` links in
  step 3 came after these tries. With them, a third switch (`steamosctl switch-to-game-mode`, no
  client) had Sunshine answering in Game Mode 5 s later. That switch did restart
  `graphical-session.target`, though, so it did not repeat the failing case.
- Black picture in Game Mode, with sound and controller working: with Force Composite off, the
  screen had two planes with a framebuffer (primary and overlay), and Sunshine captured index 1.
  With it on, one plane (index 0), steady for 60 s. In the next Game Mode stream from the client,
  Sunshine mapped `DP-2` to index 0 and logged no `Couldn't get drm fb` warning, but the picture was
  still black with the Vulkan encoder (`hevc_vulkan`). With `encoder = vaapi` (`hevc_vaapi`, Mesa
  radeonsi 26.3.2), the client showed Steam in Game Mode with picture, sound and controller.

Still open (HW-29 in the [HW] register):

- Waking each system from sleep with the controller.
- A stream from Bazzite's desktop with the VAAPI encoder, and a longer Game Mode stream with a game,
  with Force Composite still on at the end.
- A Windows stream since Bazzite was paired.
- With the `add-wants` links, a switch that leaves `graphical-session.target` active: Sunshine
  starting in Game Mode anyway, and the client reconnecting by itself.
- The client going to sleep when Bazzite goes to sleep during a stream (`host-sleep`).
- Waking from power-off, which starts GRUB's default entry.

A Home Assistant agent that puts the PC to sleep (see [`home-assistant.md`](home-assistant.md)) runs
on Windows only. Bazzite needs its own if the PC should sleep with the client there.
