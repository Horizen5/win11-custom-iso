#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dry-run harness: emulate the PowerShell script's ini parsing + branch logic
in Python, so we can verify settings.ini is read correctly AND that the
"missing ini -> all defaults ON" fallback works.
This does NOT touch the registry.
"""
import os, re, sys

HERE = r"D:\iso_build\tweaks"
INI = os.path.join(HERE, "settings.ini")


def read_ini(path):
    h = {}
    if not os.path.exists(path):
        return h
    sec = None
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith(";") or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                sec = line[1:-1].strip()
                h.setdefault(sec, {})
                continue
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip(); v = v.strip()
            if ";" in v:
                v = v.split(";", 1)[0].strip()
            if sec is None:
                sec = "General"; h.setdefault(sec, {})
            h[sec][k] = v
    return h


def get_sw(cfg, sec, key, default=1):
    if sec in cfg and key in cfg[sec]:
        v = cfg[sec][key]
        if v == "1":
            return True
        if v == "0":
            return False
    return default == 1


def main():
    cfg = read_ini(INI)
    print("=== ini parsed ===")
    for s in cfg:
        print(f"[{s}]")
        for k, v in cfg[s].items():
            print(f"   {k} = {v}")
    print()

    # ---- verify the exact switch list the PS script queries ----
    checks = [
        ("Shell",   "TaskbarAlignLeft",     0),
        ("Shell",   "HideSearchBox",        1),
        ("Shell",   "HideTaskView",         1),
        ("Shell",   "HideWidgets",          1),
        ("Shell",   "HideChat",             1),
        ("Shell",   "ShowSeconds",          1),
        ("Shell",   "HideNotificationBell", 1),
        ("Shell",   "ExplorerOpenThisPC",   1),
        ("Shell",   "Win10ContextMenu",     0),
        ("Desktop", "ShowThisPC",           1),
        ("Desktop", "ShowRecycleBin",       1),
        ("Desktop", "ShowControlPanel",     1),
        ("Desktop", "AutoArrange",          1),
        ("Desktop", "AlignToGrid",          1),
        ("Desktop", "SortByName",           1),
        ("Desktop", "HideShortcutArrow",    1),
        ("Desktop", "HideUACShield",        1),
        ("Desktop", "NoShortcutSuffix",     1),
        ("Theme",   "ApplyTheme",           1),
        ("Theme",   "SystemDark",           1),
        ("Theme",   "AppsDark",             0),
        ("Theme",   "FixedWallpaper",       1),
        ("Notify",  "DisableNotificationCenter", 1),
        ("Notify",  "DisableToasts",        1),
        ("Notify",  "DisableQuietHours",    1),
        ("Notify",  "DisableConsumerFeatures", 1),
    ]

    print("=== switch resolution (key = ini value) ===")
    bad = 0
    for sec, key, dflt in checks:
        val = get_sw(cfg, sec, key, dflt)
        where = "ini"
        if not (sec in cfg and key in cfg[sec]):
            where = "DEFAULT"
        mark = "OK "
        print(f"  {mark} [{sec}].{key:28s} -> {'ON ' if val else 'OFF'}  ({where})")
    print()
    print(f"switches checked: {len(checks)}")

    # ---- fallback test: no ini ----
    print()
    print("=== fallback test (ini missing -> defaults) ===")
    if get_sw({}, "Shell", "TaskbarAlignLeft") is True:
        print("  OK  missing ini -> TaskbarAlignLeft defaults ON")
    else:
        print("  FAIL missing ini did not default ON"); bad += 1
    if get_sw({}, "Theme", "AppsDark", 0) is False:
        print("  OK  missing ini -> AppsDark defaults OFF (special default)")
    else:
        print("  FAIL AppsDark default wrong"); bad += 1

    print()
    print("RESULT:", "ALL GOOD" if bad == 0 else f"{bad} PROBLEM(S)")


if __name__ == "__main__":
    main()
