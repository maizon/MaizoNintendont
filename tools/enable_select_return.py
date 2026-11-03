#!/usr/bin/env python3
"""Opt-in HID SELECT-to-Nintendont-exit config generator.

Nintendont's USB-HID input path consumes the Power=offset,mask key for
its existing game-exit action. The user must supply a measured SELECT bit
from their own HID report; VID/PID alone does not reveal that bit. This
utility never changes kernel code or the input INI in-place, and cannot make
an unenumerated USB receiver work. A returning Maizo channel still requires
its independently configured and installed forwarder.
"""
import argparse
from pathlib import Path
import re

_HEX4 = re.compile(r"^[0-9a-fA-F]{4}$")
_POWER = re.compile(r"^\s*Power\s*=", re.I)


def bind_power(source: str, offset: int, mask: int) -> str:
    """Return a copy of a Nintendont HID INI with one explicit Power binding."""
    if not 0 <= offset <= 63:
        raise ValueError("HID offset must be between 0 and 63 bytes")
    if not 1 <= mask <= 0x80 or mask & (mask - 1):
        raise ValueError("mask must be exactly one bit in a report byte")
    if len(source.encode("utf-8")) > 0x900 or "\0" in source:
        raise ValueError("invalid or oversized Nintendont INI")
    if "\r" in source.replace("\r\n", ""):
        raise ValueError("unsupported newline format")
    fields = {}
    lines = source.splitlines(keepends=True)
    power_indices = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", ";", "[")):
            continue
        if "=" not in stripped:
            raise ValueError("invalid INI entry")
        key, value = stripped.split("=", 1)
        key = key.strip().lower()
        if key in ("vid", "pid"):
            if key in fields or not _HEX4.fullmatch(value.strip()):
                raise ValueError("invalid or duplicate VID/PID")
            fields[key] = value.strip()
        if _POWER.match(line):
            power_indices.append(i)
    if set(fields) != {"vid", "pid"}:
        raise ValueError("expected one exact VID and PID")
    if len(power_indices) > 1:
        raise ValueError("duplicate Power entries; refusing ambiguous mapping")
    newline = "\r\n" if "\r\n" in source else "\n"
    binding = f"Power={offset:02X},{mask:02X}"
    if power_indices:
        idx = power_indices[0]
        lines[idx] = binding + (newline if lines[idx].endswith(("\r", "\n")) else "")
    else:
        if lines and not lines[-1].endswith(("\r", "\n")):
            lines.append(newline)
        lines.append(binding + newline)
    return "".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="Generate an opt-in HID SELECT-to-Power INI without overwriting the original")
    p.add_argument("source", type=Path, help="existing controller .ini with VID and PID")
    p.add_argument("output", type=Path, help="NEW destination path; must not exist")
    p.add_argument("--offset", required=True, type=lambda x: int(x, 0), help="measured byte offset (0-63; decimal or 0xHH)")
    p.add_argument("--mask", required=True, type=lambda x: int(x, 0), help="measured one-bit mask (e.g. 0x10)")
    args = p.parse_args()
    try:
        if args.source.resolve() == args.output.resolve():
            p.error("input and output paths must differ")
        content = args.source.read_text(encoding="utf-8")
        result = bind_power(content, args.offset, args.mask)
        with args.output.open("x", encoding="utf-8", newline="") as output:
            output.write(result)
    except (OSError, UnicodeError, ValueError) as exc:
        p.error(str(exc))
    print(f"Wrote {args.output}; original untouched. Does NOT install a Wii channel.")


if __name__ == "__main__":
    main()
