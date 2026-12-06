# Device plugins (development preview)

F12 opens the plugin manager for the selected serial port. Choose an extension with Enter; use its buttons or contextual keys. Opening the menu does not probe a device. All operations use the serialized backend. Exit with Escape when idle.

The initial extension API is a trusted in-tree registry: DevicePlugin declares an identifier, title, description, actions and a response renderer. PluginAction declares a key, title, device-side command and optional confirmation warning. No dynamic third-party loading or package installation is supported yet. Plugins are not sandboxed. Review all code before adding an extension.

## MaxArm maintenance

Requires custom MaxArm firmware implementing the v0.8.3 maintenance protocol; stock MaxArm firmware is not supported. Select the known compatible port manually. Stop external clients and ensure safe maintenance conditions before serial access. Read status with R. E requests maintenance on next boot, D clears the request, both require confirmation. The plugin calls existing firmware helpers and checks the active boot state and persistent request. It does not import startup modules, write firmware, or reboot automatically. If helpers or status are missing, stop and inspect firmware. A request is not an emergency stop.

Use the existing F10 reset workflow separately only with actuators disconnected. After reboot return to F12 and read status again. Normal startup may automatically HOME. A matching request and active state does not prove actuators are isolated. No automatic retry after errors. The plugin is an independently implemented adapter; it does not distribute MaxArm firmware.
