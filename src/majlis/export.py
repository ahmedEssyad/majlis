from __future__ import annotations

from typing import Any


def _fmt_srt(t: float) -> str:
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s - int(s)) * 1000):03d}"


def _fmt_vtt(t: float) -> str:
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}.{int((s - int(s)) * 1000):03d}"


def _label(seg: dict[str, Any]) -> str:
    sp = seg.get("speaker")
    return f"{sp}: " if sp else ""


def to_srt(aligned: list[dict[str, Any]]) -> str:
    out: list[str] = []
    for i, seg in enumerate(aligned, 1):
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        out.append(str(i))
        out.append(f"{_fmt_srt(seg['start'])} --> {_fmt_srt(seg['end'])}")
        out.append(f"{_label(seg)}{text}")
        out.append("")
    return "\n".join(out)


def to_vtt(aligned: list[dict[str, Any]]) -> str:
    out: list[str] = ["WEBVTT", ""]
    for seg in aligned:
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        out.append(f"{_fmt_vtt(seg['start'])} --> {_fmt_vtt(seg['end'])}")
        out.append(f"{_label(seg)}{text}")
        out.append("")
    return "\n".join(out)


def to_txt(aligned: list[dict[str, Any]]) -> str:
    out: list[str] = []
    last = object()
    for seg in aligned:
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        sp = seg.get("speaker")
        if sp != last:
            if out:
                out.append("")
            if sp:
                out.append(f"{sp}:")
            last = sp
        out.append(text)
    return "\n".join(out) + "\n"
