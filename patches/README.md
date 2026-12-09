# Downstream Android patches

These patches are designed for the exact upstream revisions listed in
[ANDROID_DEPENDENCY_PINS.md](../docs/ANDROID_DEPENDENCY_PINS.md).

Apply from the root of the matching upstream checkout:

```sh
git apply /path/to/LS-Recomp-Mali-Edition/patches/0001-android-bc-texture-decode.patch
```

The patch only enables the existing BC1-BC5 CPU texture decoder on Android. It is not a
complete Mali renderer port. Always run `git apply --check` first and validate the resulting
build and texture output on the target phone.
