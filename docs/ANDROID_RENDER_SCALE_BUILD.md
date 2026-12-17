# Android build — Vulkan render scale

This commit triggers the clean-room Android APK build after integrating PR #15.

Included changes:
- Premium Mali Edition Android home and installation UI.
- Brazilian Portuguese interface and original launcher branding.
- Vulkan internal render-scale presets (0.50x, 0.75x, 1.00x, 1.25x), persisted and forwarded to GameActivity for the next game launch.
- Existing VSync, FPS counter and bounded texture-budget settings.
- Mali-G57 compatibility safeguards, including the memexport fail-fast guard.

The render-scale setting affects the internal 3D render target, not the device display resolution or HUD/menu scale.

The APK remains a clean-room setup/compiler package; it does not include proprietary game data or a prebuilt game pack.
