#!/usr/bin/env python3
"""Fixes the abort when a second game is loaded in the same RetroArch session (run from the repo root).

Crash reports show:  retro_load_game -> Host::Internal::SetBaseSettingsLayer -> pxOnAssertFail -> abort
("Base layer has already been set"). The core never gives the settings layers back on unload, and
the assert also fires when the layer is cleared with nullptr. Three small edits:
  1. Host.cpp: the "already set" assert only applies when a layer is being installed (not cleared).
  2. Main.cpp retro_unload_game(): clear both layers before the settings objects are destroyed.
  3. Main.cpp InitializeConfig(): clear stale layers first (covers a load that failed and was never unloaded).
Idempotent; fails loudly if the upstream code moved.
"""
import pathlib
import sys

HOST = pathlib.Path('pcsx2/Host.cpp')
MAIN = pathlib.Path('pcsx2-libretro/Main.cpp')

EDITS = [
    (HOST, 'ios16-unload-fix',
     'pxAssertRel(s_layered_settings_interface.GetLayer(LayeredSettingsInterface::LAYER_BASE) == nullptr,\n\t\t"Base layer has already been set");',
     'pxAssertRel(!sif || s_layered_settings_interface.GetLayer(LayeredSettingsInterface::LAYER_BASE) == nullptr,\n\t\t"Base layer has already been set"); // ios16-unload-fix: clearing (nullptr) is allowed'),
    (HOST, 'ios16-unload-fix',
     'pxAssertRel(s_layered_settings_interface.GetLayer(LayeredSettingsInterface::LAYER_SECRETS) == nullptr,\n\t\t"Secrets layer has already been set");',
     'pxAssertRel(!sif || s_layered_settings_interface.GetLayer(LayeredSettingsInterface::LAYER_SECRETS) == nullptr,\n\t\t"Secrets layer has already been set"); // ios16-unload-fix: clearing (nullptr) is allowed'),
    (MAIN, 'ios16-unload-fix',
     '\ts_base_settings.reset();\n\ts_secrets_settings.reset();\n\tLibretroCore::s_content_path.clear();',
     '\tHost::Internal::SetBaseSettingsLayer(nullptr); // ios16-unload-fix\n\tHost::Internal::SetSecretsSettingsLayer(nullptr);\n\ts_base_settings.reset();\n\ts_secrets_settings.reset();\n\tLibretroCore::s_content_path.clear();'),
    (MAIN, 'ios16-unload-fix-init',
     '\ts_base_settings = std::make_unique<INISettingsInterface>(ini_path);\n\tHost::Internal::SetBaseSettingsLayer(s_base_settings.get());',
     '\tHost::Internal::SetBaseSettingsLayer(nullptr); // ios16-unload-fix-init: drop layers left by an earlier load\n\tHost::Internal::SetSecretsSettingsLayer(nullptr);\n\ts_base_settings = std::make_unique<INISettingsInterface>(ini_path);\n\tHost::Internal::SetBaseSettingsLayer(s_base_settings.get());'),
]


def main() -> int:
    texts = {p: p.read_text() for p in (HOST, MAIN)}
    changed = False
    for path, marker, old, new in EDITS:
        t = texts[path]
        if new in t:
            continue
        if t.count(old) != 1:
            print(f'{path}: expected code for [{marker}] not found exactly once - upstream changed', file=sys.stderr)
            return 1
        texts[path] = t.replace(old, new, 1)
        changed = True
    for p, t in texts.items():
        p.write_text(t)
    print('unload fix applied' if changed else 'unload fix already applied')
    return 0


if __name__ == '__main__':
    sys.exit(main())
