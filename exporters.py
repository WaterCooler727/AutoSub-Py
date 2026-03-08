#!/usr/bin/env python3
"""
Exporters - Video Editor Export Formats for AutoSub Pro
=========================================================
Export styled subtitles to formats compatible with:
- DaVinci Resolve
- CapCut
- Adobe Premiere Pro
- Generic JSON/XML
"""

import json
from typing import List, Dict

from style_generator import StyledSegment, StyledWord


class DaVinciExporter:
    """
    Export subtitles for DaVinci Resolve.
    Generates EDL markers and Fusion script for auto-styling.
    """

    @staticmethod
    def generate_edl_markers(segments: List[StyledSegment], fps: float = 30.0) -> str:
        """
        Generate EDL file with markers for each subtitle.

        Args:
            segments: List of StyledSegment objects
            fps: Frames per second

        Returns:
            EDL formatted string
        """
        lines = [
            "TITLE: AutoSub Markers",
            "FCM: NON-DROP FRAME",
            ""
        ]

        for i, seg in enumerate(segments, 1):
            start_tc = DaVinciExporter._seconds_to_timecode(seg.start_time, fps)
            end_tc = DaVinciExporter._seconds_to_timecode(seg.end_time, fps)

            # Get emphasis info
            has_emphasis = any(w.emphasis for w in seg.words)
            marker_color = "RED" if has_emphasis else "BLUE"

            lines.extend([
                f"{i:03d}  001      V     C        {start_tc} {end_tc} {start_tc} {end_tc}",
                f"* FROM CLIP NAME: {seg.raw_text}",
                f"* MARKER: {marker_color}",
                ""
            ])

        return "\n".join(lines)

    @staticmethod
    def _seconds_to_timecode(seconds: float, fps: float = 30.0) -> str:
        """Convert seconds to SMPTE timecode"""
        total_frames = int(seconds * fps)
        frames = total_frames % int(fps)
        total_seconds = total_frames // int(fps)
        secs = total_seconds % 60
        mins = (total_seconds // 60) % 60
        hours = total_seconds // 3600

        return f"{hours:02d}:{mins:02d}:{secs:02d}:{frames:02d}"


class CapCutExporter:
    """
    Export subtitles for CapCut.
    Generates JSON format compatible with CapCut import.
    """

    @staticmethod
    def generate_capcut_json(
        segments: List[StyledSegment],
        video_duration: float = None
    ) -> str:
        """
        Generate CapCut-compatible JSON.

        Args:
            segments: List of StyledSegment objects
            video_duration: Total video duration in seconds

        Returns:
            JSON string for CapCut
        """
        # CapCut uses microseconds for timing
        def to_microseconds(seconds):
            return int(seconds * 1000000)

        # Map sizes to CapCut scale values
        size_map = {
            "normal": 1.0,
            "large": 1.3,
            "extra-large": 1.6
        }

        # Map colors to CapCut format (ARGB)
        def hex_to_argb(hex_color):
            hex_color = hex_color.lstrip('#')
            return f"FF{hex_color.upper()}"

        texts = []
        for seg in segments:
            word = seg.words[0] if seg.words else None
            if not word:
                continue

            text_item = {
                "content": seg.raw_text,
                "start_time": to_microseconds(seg.start_time),
                "duration": to_microseconds(seg.end_time - seg.start_time),
                "font_size": int(72 * size_map.get(word.size, 1.0)),
                "font_color": hex_to_argb(word.color),
                "font_name": "Arial",
                "bold": word.font_weight == "bold",
                "italic": False,
                "underline": False,
                "alignment": 1,  # Center
                "position_x": 0.5,
                "position_y": 0.7,  # Lower third
                "animation_in": word.animation if word.animation != "none" else "",
                "animation_out": "fade",
                "has_shadow": word.outline,
                "shadow_color": "FF000000",
            }
            texts.append(text_item)

        capcut_data = {
            "version": "1.0",
            "type": "text_template",
            "duration": to_microseconds(video_duration) if video_duration else to_microseconds(segments[-1].end_time),
            "texts": texts
        }

        return json.dumps(capcut_data, indent=2, ensure_ascii=False)


class PremiereExporter:
    """
    Export subtitles for Adobe Premiere Pro.
    Generates markers and MOGRT-compatible JSON.
    """

    @staticmethod
    def generate_premiere_markers(segments: List[StyledSegment]) -> str:
        """
        Generate Premiere Pro marker CSV.

        Args:
            segments: List of StyledSegment objects

        Returns:
            CSV formatted string for Premiere markers
        """
        lines = [
            "Marker Name\tDescription\tIn\tOut\tDuration\tMarker Type"
        ]

        for seg in segments:
            has_emphasis = any(w.emphasis for w in seg.words)
            marker_type = "Comment" if has_emphasis else "Subclip"

            # Get styling info for description
            word = seg.words[0] if seg.words else None
            if word:
                desc = f"Color:{word.color} Size:{word.size} Anim:{word.animation}"
            else:
                desc = ""

            lines.append(
                f"{seg.raw_text}\t{desc}\t"
                f"{seg.start_time:.3f}\t{seg.end_time:.3f}\t"
                f"{seg.end_time - seg.start_time:.3f}\t{marker_type}"
            )

        return "\n".join(lines)



class FusionTextPlusExporter:
    """
    Export subtitles as DaVinci Resolve Fusion .comp file.
    Creates Text+ nodes with colors already applied.
    User drags the .comp into Media Pool → then onto the timeline.
    """

    @staticmethod
    def _hex_to_rgb(hex_color: str) -> tuple:
        """Convert hex color to RGB floats (0-1)."""
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16) / 255.0
        g = int(hex_color[2:4], 16) / 255.0
        b = int(hex_color[4:6], 16) / 255.0
        return (r, g, b)

    @staticmethod
    def _seconds_to_frames(seconds: float, fps: float = 30.0) -> int:
        """Convert seconds to frame number."""
        return int(round(seconds * fps))

    @staticmethod
    def generate_fusion_comp(
        segments: List[StyledSegment],
        fps: float = 30.0,
        font: str = "Arial Black",
        base_size: float = 0.08,
        position_y: float = 0.5,
        resolution: tuple = (1920, 1080)
    ) -> str:
        """
        Generate a Fusion .comp file with Text+ nodes.
        Each subtitle is a Text+ with keyframed opacity and correct color.

        Args:
            segments: Styled subtitle segments
            fps: Timeline frame rate
            font: Font name
            base_size: Base text size (0-1 range)
            position_y: Vertical position (0=bottom, 1=top), default 0.5 = center
            resolution: Video resolution (width, height)

        Returns:
            Fusion .comp file content as string
        """
        if not segments:
            return ""

        total_frames = FusionTextPlusExporter._seconds_to_frames(
            segments[-1].end_time + 1, fps
        )
        width, height = resolution

        # Size multipliers
        size_map = {
            "normal": 1.0,
            "large": 1.3,
            "extra-large": 1.6,
        }

        # Build all tool definitions
        tool_defs = []
        merge_chain = []  # Track merge nodes for connecting

        for i, seg in enumerate(segments, 1):
            word = seg.words[0] if seg.words else None
            text = seg.raw_text.replace('"', '\\"').replace("'", "\\'")

            # Color
            if word and word.color:
                r, g, b = FusionTextPlusExporter._hex_to_rgb(word.color)
            else:
                r, g, b = 1.0, 1.0, 1.0

            # Size
            size_mult = size_map.get(word.size, 1.0) if word else 1.0
            size = base_size * size_mult

            # Bold
            bold = "\"Heavy\"" if word and word.font_weight == "bold" else "\"Regular\""

            # Timing
            start_f = FusionTextPlusExporter._seconds_to_frames(seg.start_time, fps)
            end_f = FusionTextPlusExporter._seconds_to_frames(seg.end_time, fps)

            # Text+ node
            text_node = f"""
        Sub_{i} = TextPlus {{
            CtrlWZoom = false,
            Inputs = {{
                GlobalIn = Input {{ Value = 0, }},
                GlobalOut = Input {{ Value = {total_frames}, }},
                Width = Input {{ Value = {width}, }},
                Height = Input {{ Value = {height}, }},
                UseFrameFormatSettings = Input {{ Value = 0, }},
                StyledText = Input {{ Value = "{text}", }},
                Font = Input {{ Value = "{font}", }},
                Style = Input {{ Value = {bold}, }},
                Size = Input {{ Value = {size:.4f}, }},
                Center = Input {{ Value = {{ 0.5, {position_y} }}, }},
                Red1 = Input {{ Value = {r:.4f}, }},
                Green1 = Input {{ Value = {g:.4f}, }},
                Blue1 = Input {{ Value = {b:.4f}, }},
                Opacity = Input {{
                    SourceOp = "Sub_{i}_Opacity",
                    Source = "Value",
                }},
            }},
            ViewInfo = OperatorInfo {{ Pos = {{ {200 + (i % 5) * 150}, {50 + (i // 5) * 80} }} }},
        }},"""

            # Opacity keyframes for timing
            opacity_node = f"""
        Sub_{i}_Opacity = BezierSpline {{
            SplineColor = {{ Red = 0, Green = 255, Blue = 0 }},
            KeyFrames = {{
                [{max(0, start_f - 1)}] = {{ 0, Flags = {{ Linear = true }} }},
                [{start_f}] = {{ 1, Flags = {{ Linear = true }} }},
                [{end_f}] = {{ 1, Flags = {{ Linear = true }} }},
                [{end_f + 1}] = {{ 0, Flags = {{ Linear = true }} }},
            }},
        }},"""

            tool_defs.append(text_node)
            tool_defs.append(opacity_node)

            # Merge nodes to combine all texts
            if i == 1:
                # First text connects directly
                merge_chain.append(f"Sub_{i}")
            else:
                merge_name = f"Mrg_{i}"
                prev_output = merge_chain[-1]

                merge_node = f"""
        {merge_name} = Merge {{
            Inputs = {{
                Background = Input {{
                    SourceOp = "{prev_output}",
                    Source = "Output",
                }},
                Foreground = Input {{
                    SourceOp = "Sub_{i}",
                    Source = "Output",
                }},
            }},
            ViewInfo = OperatorInfo {{ Pos = {{ {350 + (i % 5) * 150}, {300 + (i // 5) * 60} }} }},
        }},"""
                tool_defs.append(merge_node)
                merge_chain.append(merge_name)

        # Background (transparent)
        bg_node = f"""
        Background1 = Background {{
            Inputs = {{
                GlobalIn = Input {{ Value = 0, }},
                GlobalOut = Input {{ Value = {total_frames}, }},
                Width = Input {{ Value = {width}, }},
                Height = Input {{ Value = {height}, }},
                UseFrameFormatSettings = Input {{ Value = 0, }},
                TopLeftAlpha = Input {{ Value = 0, }},
            }},
            ViewInfo = OperatorInfo {{ Pos = {{ 50, 300 }} }},
        }},"""

        # Final merge: background + all text
        final_source = merge_chain[-1] if merge_chain else "Sub_1"
        final_merge = f"""
        FinalMerge = Merge {{
            Inputs = {{
                Background = Input {{
                    SourceOp = "Background1",
                    Source = "Output",
                }},
                Foreground = Input {{
                    SourceOp = "{final_source}",
                    Source = "Output",
                }},
            }},
            ViewInfo = OperatorInfo {{ Pos = {{ 350, 500 }} }},
        }},"""

        # MediaOut
        media_out = f"""
        MediaOut1 = MediaOut {{
            Inputs = {{
                Index = Input {{ Value = "0", }},
                Input = Input {{
                    SourceOp = "FinalMerge",
                    Source = "Output",
                }},
            }},
            ViewInfo = OperatorInfo {{ Pos = {{ 550, 500 }} }},
        }},"""

        # Assemble full comp
        all_tools = bg_node + "".join(tool_defs) + final_merge + media_out

        comp = f"""{{
    Tools = ordered() {{{all_tools}
    }},
    ActiveTool = "MediaOut1",
    FrameRange = {{ 0, {total_frames} }},
}}
"""
        return comp

    @staticmethod
    def generate_resolve_script(segments: List[StyledSegment], fps: float = 30.0) -> str:
        """
        Generate a Python script to run inside DaVinci Resolve console.
        Workspace → Console → Py3 → paste and run.

        Args:
            segments: Styled subtitle segments
            fps: Timeline frame rate

        Returns:
            Python script as string
        """
        # Build subtitle data (skip zero-duration segments)
        subs_data = []
        for seg in segments:
            duration = seg.end_time - seg.start_time
            if duration < 0.01:
                continue

            word = seg.words[0] if seg.words else None
            r, g, b = FusionTextPlusExporter._hex_to_rgb(word.color if word else "#FFFFFF")
            size = 0.08
            if word:
                if word.size == "large":
                    size = 0.10
                elif word.size == "extra-large":
                    size = 0.13

            subs_data.append({
                "text": seg.raw_text,
                "start": round(seg.start_time, 3),
                "end": round(seg.end_time, 3),
                "r": round(r, 3),
                "g": round(g, 3),
                "b": round(b, 3),
                "size": size,
                "bold": word.font_weight == "bold" if word else False,
            })

        subs_json = json.dumps(subs_data, indent=4, ensure_ascii=False)

        script = f'''#!/usr/bin/env python3
"""
AutoSub Pro - DaVinci Resolve Text+ Generator
================================================
Run this script inside DaVinci Resolve:
  Workspace → Console → Py3

Creates Text+ clips directly on the timeline (Edit page).
"""

import json

# ===== SUBTITLE DATA =====
_SUBS_JSON = """{subs_json}"""
SUBTITLES = json.loads(_SUBS_JSON)

# ===== SETTINGS =====
FPS = {fps}
FONT = "Arial Black"
POSITION_Y = 0.5
MIN_DURATION_FRAMES = 6

import time

# ===== HELPER =====
def frame_to_tc(frame, fps):
    h = int(frame // (fps * 3600))
    m = int((frame % (fps * 3600)) // (fps * 60))
    s = int((frame % (fps * 60)) // fps)
    f = int(frame % fps)
    return f"{{h:02d}}:{{m:02d}}:{{s:02d}}:{{f:02d}}"

# ===== PRE-PROCESS: filter zero-duration entries =====
valid_subs = [s for s in SUBTITLES if s["end"] - s["start"] >= 0.01]
print(f"Filtered: {{len(SUBTITLES)}} -> {{len(valid_subs)}} valid subtitles")

# ===== SCRIPT =====
resolve.OpenPage("edit")
project = resolve.GetProjectManager().GetCurrentProject()
mediaPool = project.GetMediaPool()
timeline = project.GetCurrentTimeline()
fps = float(timeline.GetSetting("timelineFrameRate") or FPS)
startFrame = timeline.GetStartFrame()

timeline.AddTrack("video")
subTrack = timeline.GetTrackCount("video")

print(f"Creating {{len(valid_subs)}} Text+ clips on Video Track {{subTrack}}...")

created = 0
for i, sub in enumerate(valid_subs):
    absStart = startFrame + int(sub["start"] * fps)
    timeline.SetCurrentTimecode(frame_to_tc(absStart, fps))
    time.sleep(0.15)

    item = timeline.InsertFusionTitleIntoTimeline("Text+")
    if not item:
        print(f"  [{{i+1}}/{{len(valid_subs)}}] SKIP: {{sub['text']}}")
        continue

    dur_frames = max(int((sub["end"] - sub["start"]) * fps), MIN_DURATION_FRAMES)
    item.SetProperty("Duration", dur_frames)

    comp = item.GetFusionCompByIndex(1)
    if comp:
        comp.Lock()
        tools = comp.GetToolList(False, "TextPlus")
        if tools:
            tool = tools[1]
            tool.StyledText = sub["text"]
            tool.Font = FONT
            tool.Size = sub["size"]
            tool.Red1 = sub["r"]
            tool.Green1 = sub["g"]
            tool.Blue1 = sub["b"]
            tool.Center = [0.5, POSITION_Y]
        comp.Unlock()

    created += 1
    print(f"  [{{i+1}}/{{len(valid_subs)}}] {{sub['text']}} ({{dur_frames}}f)")
    time.sleep(0.1)

resolve.OpenPage("edit")
print(f"Done! {{created}}/{{len(valid_subs)}} Text+ clips on track {{subTrack}}.")
'''
        return script


class GenericExporter:
    """
    Generic export formats (ASS subtitles).
    """

    @staticmethod
    def generate_ass(segments: List[StyledSegment]) -> str:
        """
        Generate ASS/SSA format with styling.

        Args:
            segments: List of StyledSegment objects

        Returns:
            ASS formatted string
        """
        # ASS header
        lines = [
            "[Script Info]",
            "Title: AutoSub Pro Export",
            "ScriptType: v4.00+",
            "Collisions: Normal",
            "PlayResX: 1920",
            "PlayResY: 1080",
            "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
            "Style: Default,Arial,72,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,0,2,10,10,50,1",
            "Style: Emphasis,Arial,90,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,0,2,10,10,50,1",
            "Style: Strong,Arial,90,&H000066FF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,0,2,10,10,50,1",
            "Style: Emotion,Arial,90,&H000000FF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,0,2,10,10,50,1",
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"
        ]

        for seg in segments:
            start = GenericExporter._seconds_to_ass_time(seg.start_time)
            end = GenericExporter._seconds_to_ass_time(seg.end_time)

            # Determine style based on emphasis
            word = seg.words[0] if seg.words else None
            if word and word.emphasis:
                if word.color == "#FF0000":
                    style = "Emotion"
                elif word.color == "#FF6600":
                    style = "Strong"
                else:
                    style = "Emphasis"
            else:
                style = "Default"

            lines.append(
                f"Dialogue: 0,{start},{end},{style},,0,0,0,,{seg.raw_text}"
            )

        return "\n".join(lines)

    @staticmethod
    def _seconds_to_ass_time(seconds: float) -> str:
        """Convert seconds to ASS timestamp format (H:MM:SS.cc)"""
        hours = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centis = int((seconds - int(seconds)) * 100)
        return f"{hours}:{mins:02d}:{secs:02d}.{centis:02d}"


# Quick test
if __name__ == "__main__":
    from style_generator import StyleGenerator, StylePreset

    generator = StyleGenerator(preset=StylePreset.TIKTOK_VIRAL)
    segments = generator.process_segment("Isso é absolutamente incrível para vocês", 0.0, 3.0)

    print("DaVinci EDL:")
    print(DaVinciExporter.generate_edl_markers(segments))

    print("\nCapCut JSON:")
    print(CapCutExporter.generate_capcut_json(segments)[:500])

    print("\nPremiere Markers:")
    print(PremiereExporter.generate_premiere_markers(segments))
