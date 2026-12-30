# bgpu

A copy of [bgpu](https://github.com/Joseluk/bgpu) at `d7b60f95e59212a830f10d2a88fd858ea54e597b`, without its tests
and the packages rippope does not use. Blood gives fetched packages no access to raw memory, so it has to be part of
the workspace.

Changed here, each marked with `rippope:`:

- `pkg/bgpu-vk/loader.blood` looks for `vendor/moltenvk/libMoltenVK.dylib` before the system's Vulkan on macOS.
- `pkg/bgpu-hal/vulkan/surface.blood` makes surfaces from a `CAMetalLayer`, passed as the `ns_view` of an AppKit handle.
- `pkg/bgpu-core/device/poll.blood` goes on waiting when the driver calls a wait over before the fence's counter is there, as
  MoltenVK does under load. `poll_tests.blood` beside it is ours.
