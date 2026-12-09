## ADDED Requirements

### Requirement: Loader and message on the logo
The boot logo SHALL have a small animated loader under it, and a single line of text below that,
which is empty unless the client has a message to show. With a start app configured, the client
SHALL show this screen again after boot as the loading screen: before every suspend, after every
resume, and whenever it waits for the start app. The hand-off to Moonlight SHALL be the same as at
boot: the picture stays until Moonlight draws its first frame. [HW] (AC-KIOSK-CONSOLE-WAKE)

#### Scenario: Loader at boot
- **WHEN** the client boots with the splash on
- **THEN** the logo shows with the loader moving under it until Moonlight takes over the screen

#### Scenario: Loading screen after a resume
- **WHEN** the client resumes with a start app configured
- **THEN** the logo with the moving loader is the first picture on the TV, and the Moonlight menu from before the suspend never appears

#### Scenario: Message line
- **WHEN** the client asks the loading screen to show a message
- **THEN** the text appears centred under the loader, and it clears when the client sends an empty message

#### Scenario: Splash switched off
- **WHEN** `boot_splash_enabled` is false
- **THEN** no loader and no loading screen are shown; with a start app, the TV stays black, without the menu, until the stream starts
