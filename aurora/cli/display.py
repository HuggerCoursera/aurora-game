"""Text table formatting utilities."""

from __future__ import annotations


def format_table(headers: list[str], rows: list[list[str]], min_width: int = 10) -> str:
    """Format data as a simple text table."""
    widths = [max(min_width, len(h)) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], len(str(cell)))

    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = "| " + " | ".join(h.ljust(w) for h, w in zip(headers, widths)) + " |"

    lines = [sep, header_line, sep]
    for row in rows:
        padded = []
        for i, w in enumerate(widths):
            cell = str(row[i]) if i < len(row) else ""
            padded.append(cell.ljust(w))
        lines.append("| " + " | ".join(padded) + " |")
    lines.append(sep)
    return "\n".join(lines)


def format_bar(value: float, width: int = 20, fill: str = "#", empty: str = ".") -> str:
    """Format a 0.0–1.0 value as a text progress bar."""
    filled = int(value * width)
    return f"[{fill * filled}{empty * (width - filled)}] {value:.0%}"
