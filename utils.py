#!/usr/bin/env python3
"""
AutoSub - Shared Utilities
==========================
Common helper functions used across all AutoSub modules.
"""

from datetime import timedelta


def format_timestamp(seconds: float) -> str:
    """
    Convert seconds to SRT timestamp format (HH:MM:SS,mmm).

    Args:
        seconds: Time in seconds (float)

    Returns:
        Formatted timestamp string like "00:01:23,456"
    """
    if seconds < 0:
        seconds = 0

    td = timedelta(seconds=seconds)
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    milliseconds = int((seconds - int(seconds)) * 1000)

    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"
