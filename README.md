<h3 align="center">
	<img src="https://github.com/user-attachments/assets/63234655-e60b-496e-bf0d-b5b059b79a66" width="100" alt="Logo"/><br/>
	<a href="https://github.com/transistxr/colorpycker">Colorpycker</a>
</h3>

<p align=center>
  <a>A system-wide color picker written in Qt inspired by <a href="https://learn.microsoft.com/en-us/windows/powertoys/color-picker">PowerToys Color Picker</a></a>.
</p>

![colorpycker](https://github.com/user-attachments/assets/9274635f-1897-4d65-83b0-0a28a7c40d19)

# Installation

```
pip install colorpycker
```

## Wayland Support

Colorpycker supports both X11 and Wayland. On Wayland, it uses the ScreenCast portal with PipeWire and GStreamer for screen capture.

### Wayland Requirements

The following system packages are required for Wayland support:
- GStreamer 1.0
- GStreamer plugins (base, good)
- PipeWire with GStreamer plugin
- PyGObject
- dbus-python

On NixOS, use the provided `shell.nix` for development.

### Notes

- On first run under Wayland, you will be prompted to grant screen capture permission
- The permission is saved and won't be requested again unless revoked
- Only the primary monitor is supported (multi-monitor support may be added later)
