#!/usr/bin/env python3
"""
AutoSub Pro GUI - Modern Interface with Retention Editing
==========================================================
Sleek dark theme GUI with card-based layout.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
import threading
import os
import sys
from pathlib import Path

# Fix encoding for Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Import Pro modules
from autosub_pro import AutoSubPro, load_config, get_preset
from style_generator import StylePreset


# =============================================================================
# MODERN THEME
# =============================================================================

COLORS = {
    "bg_main": "#0f0f0f",
    "bg_card": "#1a1a1a",
    "bg_card_hover": "#222222",
    "bg_input": "#252525",
    "bg_input_focus": "#2a2a2a",
    "fg_title": "#ffffff",
    "fg_primary": "#e0e0e0",
    "fg_secondary": "#888888",
    "fg_muted": "#555555",
    "accent": "#6366f1",
    "accent_hover": "#818cf8",
    "accent_muted": "#4f46e5",
    "success": "#22c55e",
    "success_bg": "#052e16",
    "warning": "#f59e0b",
    "danger": "#ef4444",
    "border": "#2a2a2a",
    "border_light": "#333333",
}

FONTS = {
    "title": ("Segoe UI", 24, "bold"),
    "subtitle": ("Segoe UI", 10),
    "heading": ("Segoe UI", 11, "bold"),
    "body": ("Segoe UI", 10),
    "small": ("Segoe UI", 9),
    "mono": ("Cascadia Code", 9),
    "button": ("Segoe UI", 10, "bold"),
}


# =============================================================================
# CUSTOM WIDGETS
# =============================================================================

class Card(tk.Frame):
    """Modern card container with subtle border."""

    def __init__(self, parent, title=None, **kwargs):
        super().__init__(parent, bg=COLORS["bg_card"], **kwargs)

        self.configure(highlightbackground=COLORS["border"],
                      highlightthickness=1)

        if title:
            header = tk.Frame(self, bg=COLORS["bg_card"])
            header.pack(fill="x", padx=16, pady=(16, 8))

            tk.Label(header, text=title,
                    font=FONTS["heading"],
                    bg=COLORS["bg_card"],
                    fg=COLORS["fg_title"]).pack(anchor="w")

            self.content = tk.Frame(self, bg=COLORS["bg_card"])
            self.content.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        else:
            self.content = self


class ModernButton(tk.Canvas):
    """Modern button with hover effects."""

    def __init__(self, parent, text, command=None, primary=False, width=140, height=40, **kwargs):
        super().__init__(parent, width=width, height=height,
                        bg=COLORS["bg_card"], highlightthickness=0, **kwargs)

        self.text = text
        self.command = command
        self.width = width
        self.height = height
        self.primary = primary
        self.enabled = True

        self._draw_normal()

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def _draw_normal(self):
        self.delete("all")
        bg = COLORS["accent"] if self.primary else COLORS["bg_input"]
        fg = "#ffffff" if self.primary else COLORS["fg_primary"]

        # Rounded rectangle
        self._round_rect(2, 2, self.width-2, self.height-2, 8, fill=bg, outline="")
        self.create_text(self.width//2, self.height//2, text=self.text,
                        font=FONTS["button"], fill=fg)

    def _draw_hover(self):
        self.delete("all")
        bg = COLORS["accent_hover"] if self.primary else COLORS["border_light"]
        fg = "#ffffff" if self.primary else COLORS["fg_title"]

        self._round_rect(2, 2, self.width-2, self.height-2, 8, fill=bg, outline="")
        self.create_text(self.width//2, self.height//2, text=self.text,
                        font=FONTS["button"], fill=fg)

    def _round_rect(self, x1, y1, x2, y2, radius, **kwargs):
        points = [
            x1+radius, y1, x2-radius, y1,
            x2, y1, x2, y1+radius,
            x2, y2-radius, x2, y2,
            x2-radius, y2, x1+radius, y2,
            x1, y2, x1, y2-radius,
            x1, y1+radius, x1, y1,
        ]
        return self.create_polygon(points, smooth=True, **kwargs)

    def _on_enter(self, e):
        if self.enabled:
            self._draw_hover()
            self.config(cursor="hand2")

    def _on_leave(self, e):
        if self.enabled:
            self._draw_normal()

    def _on_click(self, e):
        if self.enabled and self.command:
            self.command()

    def set_enabled(self, enabled):
        self.enabled = enabled
        if not enabled:
            self.delete("all")
            self._round_rect(2, 2, self.width-2, self.height-2, 8,
                           fill=COLORS["bg_input"], outline="")
            self.create_text(self.width//2, self.height//2, text=self.text,
                           font=FONTS["button"], fill=COLORS["fg_muted"])
        else:
            self._draw_normal()


class ModernEntry(tk.Frame):
    """Modern styled entry field."""

    def __init__(self, parent, textvariable=None, placeholder="", width=200, **kwargs):
        super().__init__(parent, bg=COLORS["bg_card"])

        self.placeholder = placeholder
        self.has_focus = False

        self.container = tk.Frame(self, bg=COLORS["bg_input"],
                                 highlightbackground=COLORS["border"],
                                 highlightthickness=1)
        self.container.pack(fill="x")

        self.entry = tk.Entry(self.container,
                             textvariable=textvariable,
                             bg=COLORS["bg_input"],
                             fg=COLORS["fg_primary"],
                             font=FONTS["body"],
                             relief="flat",
                             insertbackground=COLORS["fg_primary"],
                             width=width//8)
        self.entry.pack(fill="x", padx=10, pady=8)

        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)

    def _on_focus_in(self, e):
        self.container.config(highlightbackground=COLORS["accent"])

    def _on_focus_out(self, e):
        self.container.config(highlightbackground=COLORS["border"])


class ModernCombobox(tk.Frame):
    """Modern styled combobox."""

    def __init__(self, parent, values, default=0, width=200, on_change=None, **kwargs):
        super().__init__(parent, bg=COLORS["bg_card"])

        self.values = values
        self.current_index = default
        self.on_change = on_change

        self.container = tk.Frame(self, bg=COLORS["bg_input"],
                                 highlightbackground=COLORS["border"],
                                 highlightthickness=1)
        self.container.pack(fill="x")

        inner = tk.Frame(self.container, bg=COLORS["bg_input"])
        inner.pack(fill="x", padx=10, pady=6)

        self.label = tk.Label(inner, text=values[default] if values else "",
                             bg=COLORS["bg_input"],
                             fg=COLORS["fg_primary"],
                             font=FONTS["body"],
                             anchor="w")
        self.label.pack(side="left", fill="x", expand=True)

        self.arrow = tk.Label(inner, text="",
                             bg=COLORS["bg_input"],
                             fg=COLORS["fg_secondary"],
                             font=("Segoe UI", 8))
        self.arrow.pack(side="right")

        # Bind click to show menu
        for widget in [self.container, inner, self.label, self.arrow]:
            widget.bind("<Button-1>", self._show_menu)
            widget.bind("<Enter>", lambda e: self.container.config(highlightbackground=COLORS["border_light"]))
            widget.bind("<Leave>", lambda e: self.container.config(highlightbackground=COLORS["border"]))

    def _show_menu(self, e):
        menu = tk.Menu(self, tearoff=0, bg=COLORS["bg_input"], fg=COLORS["fg_primary"],
                      activebackground=COLORS["accent"], activeforeground="#ffffff",
                      font=FONTS["body"], relief="flat")

        for i, value in enumerate(self.values):
            menu.add_command(label=value, command=lambda idx=i: self._select(idx))

        menu.tk_popup(self.winfo_rootx(), self.winfo_rooty() + self.winfo_height())

    def _select(self, index):
        self.current_index = index
        self.label.config(text=self.values[index])
        if self.on_change:
            self.on_change(index)

    def get(self):
        return self.current_index

    def get_value(self):
        return self.values[self.current_index] if self.values else ""


class ModernCheckbox(tk.Frame):
    """Modern styled checkbox."""

    def __init__(self, parent, text, variable=None, **kwargs):
        super().__init__(parent, bg=COLORS["bg_card"])

        self.variable = variable or tk.BooleanVar()
        self.text = text

        self.box = tk.Canvas(self, width=18, height=18,
                            bg=COLORS["bg_card"], highlightthickness=0)
        self.box.pack(side="left")

        self.label = tk.Label(self, text=text,
                             bg=COLORS["bg_card"],
                             fg=COLORS["fg_primary"],
                             font=FONTS["small"])
        self.label.pack(side="left", padx=(8, 0))

        self._draw()

        self.box.bind("<Button-1>", self._toggle)
        self.label.bind("<Button-1>", self._toggle)
        self.variable.trace_add("write", lambda *args: self._draw())

    def _draw(self):
        self.box.delete("all")
        checked = self.variable.get()

        bg = COLORS["accent"] if checked else COLORS["bg_input"]
        border = COLORS["accent"] if checked else COLORS["border"]

        # Draw rounded box
        self.box.create_rectangle(2, 2, 16, 16, fill=bg, outline=border, width=1)

        if checked:
            # Draw checkmark
            self.box.create_line(5, 9, 8, 12, fill="#ffffff", width=2)
            self.box.create_line(8, 12, 14, 5, fill="#ffffff", width=2)

    def _toggle(self, e=None):
        self.variable.set(not self.variable.get())


class ModernRadio(tk.Frame):
    """Modern styled radio buttons."""

    def __init__(self, parent, options, variable=None, **kwargs):
        super().__init__(parent, bg=COLORS["bg_card"])

        self.variable = variable or tk.StringVar()
        self.options = options
        self.radios = []

        for value, text in options:
            radio = tk.Frame(self, bg=COLORS["bg_card"])
            radio.pack(side="left", padx=(0, 16))

            circle = tk.Canvas(radio, width=18, height=18,
                              bg=COLORS["bg_card"], highlightthickness=0)
            circle.pack(side="left")

            label = tk.Label(radio, text=text,
                            bg=COLORS["bg_card"],
                            fg=COLORS["fg_primary"],
                            font=FONTS["small"])
            label.pack(side="left", padx=(6, 0))

            self.radios.append((circle, value))

            circle.bind("<Button-1>", lambda e, v=value: self._select(v))
            label.bind("<Button-1>", lambda e, v=value: self._select(v))

        self._draw()
        self.variable.trace_add("write", lambda *args: self._draw())

    def _draw(self):
        current = self.variable.get()
        for circle, value in self.radios:
            circle.delete("all")
            selected = (value == current)

            border = COLORS["accent"] if selected else COLORS["border"]
            circle.create_oval(2, 2, 16, 16, fill=COLORS["bg_input"], outline=border, width=1)

            if selected:
                circle.create_oval(5, 5, 13, 13, fill=COLORS["accent"], outline="")

    def _select(self, value):
        self.variable.set(value)


# =============================================================================
# MAIN GUI
# =============================================================================

class AutoSubProGUI:
    """Modern GUI with retention editing features."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AutoSub Pro")
        self.root.geometry("850x780")
        self.root.configure(bg=COLORS["bg_main"])
        self.root.resizable(True, True)
        self.root.minsize(800, 700)

        # State
        self.selected_files = []
        self.processor = None
        self.processing = False
        self.config = load_config()

        # Setup
        self._setup_styles()
        self._create_widgets()

    def _setup_styles(self):
        """Configure ttk styles for tabs."""
        style = ttk.Style()
        style.theme_use('default')

        # Tab styling
        style.configure("TNotebook", background=COLORS["bg_main"], borderwidth=0)
        style.configure("TNotebook.Tab",
                       background=COLORS["bg_card"],
                       foreground=COLORS["fg_secondary"],
                       padding=[20, 10],
                       font=FONTS["body"])
        style.map("TNotebook.Tab",
                 background=[("selected", COLORS["bg_card_hover"])],
                 foreground=[("selected", COLORS["fg_title"])])

        # Progress bar
        style.configure("Modern.Horizontal.TProgressbar",
                       background=COLORS["accent"],
                       troughcolor=COLORS["bg_input"],
                       borderwidth=0,
                       lightcolor=COLORS["accent"],
                       darkcolor=COLORS["accent"])

    def _create_widgets(self):
        """Create all widgets."""

        # ===== HEADER =====
        header = tk.Frame(self.root, bg=COLORS["bg_main"])
        header.pack(fill="x", padx=30, pady=(25, 20))

        title_row = tk.Frame(header, bg=COLORS["bg_main"])
        title_row.pack(fill="x")

        tk.Label(title_row, text="AutoSub",
                font=FONTS["title"],
                bg=COLORS["bg_main"],
                fg=COLORS["fg_title"]).pack(side="left")

        tk.Label(title_row, text=" Pro",
                font=FONTS["title"],
                bg=COLORS["bg_main"],
                fg=COLORS["accent"]).pack(side="left")

        tk.Label(header, text="AI-powered subtitle generator with retention editing",
                font=FONTS["subtitle"],
                bg=COLORS["bg_main"],
                fg=COLORS["fg_secondary"]).pack(anchor="w", pady=(4, 0))

        # ===== MAIN CONTENT =====
        main = tk.Frame(self.root, bg=COLORS["bg_main"])
        main.pack(fill="both", expand=True, padx=30)

        # Left column (main controls)
        left = tk.Frame(main, bg=COLORS["bg_main"])
        left.pack(side="left", fill="both", expand=True)

        # File Selection Card
        self._create_file_card(left)

        # Settings Card with Tabs
        self._create_settings_card(left)

        # Right column (status & actions)
        right = tk.Frame(main, bg=COLORS["bg_main"], width=250)
        right.pack(side="right", fill="both", padx=(15, 0), pady=(0, 15))
        right.pack_propagate(False)

        # Status Card
        self._create_status_card(right)

        # Actions Card
        self._create_actions_card(right)

    def _create_file_card(self, parent):
        """Create file selection card."""
        card = Card(parent, title="Video File")
        card.pack(fill="x", pady=(0, 15))

        # Drop zone
        drop_zone = tk.Frame(card.content, bg=COLORS["bg_input"],
                            highlightbackground=COLORS["border"],
                            highlightthickness=1)
        drop_zone.pack(fill="x", pady=(0, 10))

        inner = tk.Frame(drop_zone, bg=COLORS["bg_input"])
        inner.pack(fill="x", padx=15, pady=15)

        self.file_icon = tk.Label(inner, text="",
                                  font=("Segoe UI", 24),
                                  bg=COLORS["bg_input"],
                                  fg=COLORS["fg_muted"])
        self.file_icon.pack()

        self.file_label = tk.Label(inner, text="No file selected",
                                   font=FONTS["body"],
                                   bg=COLORS["bg_input"],
                                   fg=COLORS["fg_secondary"])
        self.file_label.pack(pady=(5, 0))

        self.file_path = tk.Label(inner, text="Click Browse to select a video",
                                  font=FONTS["small"],
                                  bg=COLORS["bg_input"],
                                  fg=COLORS["fg_muted"])
        self.file_path.pack()

        # Browse button
        btn_frame = tk.Frame(card.content, bg=COLORS["bg_card"])
        btn_frame.pack(fill="x")

        self.browse_btn = ModernButton(btn_frame, "Browse Files",
                                       command=self._select_file, width=120, height=36)
        self.browse_btn.pack(side="left")

    def _create_settings_card(self, parent):
        """Create settings card with tabs."""
        card = Card(parent)
        card.pack(fill="both", expand=True, pady=(0, 15))

        # Notebook
        notebook = ttk.Notebook(card.content)
        notebook.pack(fill="both", expand=True)

        # Tab 1: Transcription
        tab1 = tk.Frame(notebook, bg=COLORS["bg_card"])
        notebook.add(tab1, text="  Transcription  ")
        self._create_transcription_tab(tab1)

        # Tab 2: Retention
        tab2 = tk.Frame(notebook, bg=COLORS["bg_card"])
        notebook.add(tab2, text="  Retention  ")
        self._create_retention_tab(tab2)

        # Tab 3: Keywords
        tab3 = tk.Frame(notebook, bg=COLORS["bg_card"])
        notebook.add(tab3, text="  Keywords  ")
        self._create_keywords_tab(tab3)

        # Tab 4: Export
        tab4 = tk.Frame(notebook, bg=COLORS["bg_card"])
        notebook.add(tab4, text="  Export  ")
        self._create_export_tab(tab4)

    def _create_transcription_tab(self, parent):
        """Transcription settings tab."""
        content = tk.Frame(parent, bg=COLORS["bg_card"])
        content.pack(fill="both", expand=True, padx=20, pady=20)

        # Language
        lang_section = tk.Frame(content, bg=COLORS["bg_card"])
        lang_section.pack(fill="x", pady=(0, 20))

        tk.Label(lang_section, text="Language",
                font=FONTS["small"],
                bg=COLORS["bg_card"],
                fg=COLORS["fg_secondary"]).pack(anchor="w")

        self.languages = [
            ("pt", "Portuguese"),
            ("en", "English"),
            ("es", "Spanish"),
            ("fr", "French"),
            ("de", "German"),
            ("ja", "Japanese"),
        ]
        self.language_var = tk.StringVar(value="pt")
        self.lang_combo = ModernCombobox(lang_section,
                                         [f"{name}" for code, name in self.languages],
                                         default=0,
                                         on_change=lambda i: self.language_var.set(self.languages[i][0]))
        self.lang_combo.pack(fill="x", pady=(6, 0))

        # Model
        model_section = tk.Frame(content, bg=COLORS["bg_card"])
        model_section.pack(fill="x", pady=(0, 20))

        tk.Label(model_section, text="AI Model",
                font=FONTS["small"],
                bg=COLORS["bg_card"],
                fg=COLORS["fg_secondary"]).pack(anchor="w")

        tk.Label(model_section, text="Larger models are more accurate but slower",
                font=("Segoe UI", 8),
                bg=COLORS["bg_card"],
                fg=COLORS["fg_muted"]).pack(anchor="w")

        self.models = [
            ("tiny", "Tiny - Fastest"),
            ("base", "Base - Balanced"),
            ("small", "Small - Better"),
            ("medium", "Medium - Best"),
        ]
        self.model_var = tk.StringVar(value="base")
        self.model_combo = ModernCombobox(model_section,
                                          [name for code, name in self.models],
                                          default=1,
                                          on_change=lambda i: self.model_var.set(self.models[i][0]))
        self.model_combo.pack(fill="x", pady=(6, 0))

        # NLP Option
        nlp_section = tk.Frame(content, bg=COLORS["bg_card"])
        nlp_section.pack(fill="x", pady=(0, 10))

        self.nlp_var = tk.BooleanVar(value=True)
        ModernCheckbox(nlp_section, "Enable NLP keyword detection",
                      variable=self.nlp_var).pack(anchor="w")

        tk.Label(nlp_section, text="Uses spaCy to detect emphasis words for retention editing",
                font=("Segoe UI", 8),
                bg=COLORS["bg_card"],
                fg=COLORS["fg_muted"]).pack(anchor="w", padx=(26, 0))

    def _create_retention_tab(self, parent):
        """Retention editing settings tab."""
        content = tk.Frame(parent, bg=COLORS["bg_card"])
        content.pack(fill="both", expand=True, padx=20, pady=20)

        # Preset
        preset_section = tk.Frame(content, bg=COLORS["bg_card"])
        preset_section.pack(fill="x", pady=(0, 20))

        tk.Label(preset_section, text="Style Preset",
                font=FONTS["small"],
                bg=COLORS["bg_card"],
                fg=COLORS["fg_secondary"]).pack(anchor="w")

        self.presets = [
            ("tiktok_viral", "TikTok Viral"),
            ("youtube_shorts", "YouTube Shorts"),
            ("instagram_reels", "Instagram Reels"),
            ("minimal", "Minimal"),
        ]
        self.preset_var = tk.StringVar(value="tiktok_viral")
        self.preset_combo = ModernCombobox(preset_section,
                                           [name for code, name in self.presets],
                                           default=0,
                                           on_change=lambda i: self.preset_var.set(self.presets[i][0]))
        self.preset_combo.pack(fill="x", pady=(6, 0))

        # Preset descriptions
        preset_info = tk.Frame(content, bg=COLORS["bg_input"],
                              highlightbackground=COLORS["border"],
                              highlightthickness=1)
        preset_info.pack(fill="x", pady=(0, 20))

        info_content = tk.Frame(preset_info, bg=COLORS["bg_input"])
        info_content.pack(fill="x", padx=12, pady=10)

        presets_desc = [
            ("TikTok Viral", "1-2 words, bounce animation, 0.4-0.8s"),
            ("YouTube Shorts", "2-3 words, fade animation, 0.5-1.0s"),
            ("Instagram Reels", "2 words, slide animation, 0.4-0.7s"),
            ("Minimal", "5 words, no animation, 0.5-2.0s"),
        ]

        for name, desc in presets_desc:
            row = tk.Frame(info_content, bg=COLORS["bg_input"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text=name, font=FONTS["small"],
                    bg=COLORS["bg_input"], fg=COLORS["fg_primary"],
                    width=15, anchor="w").pack(side="left")
            tk.Label(row, text=desc, font=("Segoe UI", 8),
                    bg=COLORS["bg_input"], fg=COLORS["fg_muted"]).pack(side="left")

        # Max words
        words_section = tk.Frame(content, bg=COLORS["bg_card"])
        words_section.pack(fill="x", pady=(0, 15))

        tk.Label(words_section, text="Max words per segment",
                font=FONTS["small"],
                bg=COLORS["bg_card"],
                fg=COLORS["fg_secondary"]).pack(anchor="w")

        self.max_words_var = tk.StringVar(value="2")
        words_combo = ModernCombobox(words_section,
                                     ["1 word", "2 words", "3 words", "4 words", "5 words"],
                                     default=1,
                                     on_change=lambda i: self.max_words_var.set(str(i + 1)))
        words_combo.pack(fill="x", pady=(6, 0))

        # Sensitivity
        sens_section = tk.Frame(content, bg=COLORS["bg_card"])
        sens_section.pack(fill="x", pady=(0, 10))

        tk.Label(sens_section, text="Keyword sensitivity",
                font=FONTS["small"],
                bg=COLORS["bg_card"],
                fg=COLORS["fg_secondary"]).pack(anchor="w", pady=(0, 8))

        self.sensitivity_var = tk.StringVar(value="medium")
        ModernRadio(sens_section,
                   [("low", "Low"), ("medium", "Medium"), ("high", "High")],
                   variable=self.sensitivity_var).pack(anchor="w")

    def _create_keywords_tab(self, parent):
        """Keyword categories configuration tab."""
        content = tk.Frame(parent, bg=COLORS["bg_card"])
        content.pack(fill="both", expand=True, padx=20, pady=15)

        tk.Label(content, text="Keyword Categories",
                font=FONTS["small"],
                bg=COLORS["bg_card"],
                fg=COLORS["fg_secondary"]).pack(anchor="w")

        tk.Label(content, text="Enable/disable categories and customize color and size",
                font=("Segoe UI", 8),
                bg=COLORS["bg_card"],
                fg=COLORS["fg_muted"]).pack(anchor="w", pady=(0, 10))

        # Category definitions: (key, label, default_color, default_size)
        categories = [
            ("emphasis", "Emphasis (intensifiers)", "#FFFF00", "large"),
            ("strong",   "Strong (actions)",       "#FF6600", "large"),
            ("emotion",  "Emotion",                "#FF0000", "large"),
            ("name",     "Names (proper nouns)",   "#FF00FF", "extra-large"),
            ("number",   "Numbers",                "#00FFFF", "normal"),
            ("highlight","Highlight (concepts)",   "#00FF00", "normal"),
        ]

        size_options = ["normal", "large", "extra-large"]

        self.keyword_config = {}
        self._kw_color_buttons = {}

        for key, label, default_color, default_size in categories:
            enabled_var = tk.BooleanVar(value=True)
            color_var = tk.StringVar(value=default_color)
            size_var = tk.StringVar(value=default_size)

            self.keyword_config[key] = {
                "enabled_var": enabled_var,
                "color_var": color_var,
                "size_var": size_var,
            }

            row = tk.Frame(content, bg=COLORS["bg_card"])
            row.pack(fill="x", pady=3)

            # Checkbox (enable/disable)
            ModernCheckbox(row, label, variable=enabled_var).pack(side="left")

            # Size combobox (right side)
            size_frame = tk.Frame(row, bg=COLORS["bg_card"])
            size_frame.pack(side="right", padx=(5, 0))

            size_idx = size_options.index(default_size)
            size_combo = ModernCombobox(size_frame, size_options, default=size_idx,
                                        on_change=lambda i, sv=size_var: sv.set(size_options[i]))
            size_combo.config(width=10)
            size_combo.pack()

            # Color button
            color_btn = tk.Button(row, bg=default_color, width=3, height=1,
                                  relief="flat", cursor="hand2",
                                  highlightthickness=1,
                                  highlightbackground=COLORS["border"])
            color_btn.pack(side="right", padx=(5, 5))
            self._kw_color_buttons[key] = color_btn

            def pick_color(k=key, btn=color_btn, cv=color_var):
                result = colorchooser.askcolor(color=cv.get(), title=f"Color for {k}")
                if result[1]:
                    cv.set(result[1])
                    btn.configure(bg=result[1])

            color_btn.configure(command=pick_color)

    def _create_export_tab(self, parent):
        """Export settings tab."""
        content = tk.Frame(parent, bg=COLORS["bg_card"])
        content.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(content, text="Output Formats",
                font=FONTS["small"],
                bg=COLORS["bg_card"],
                fg=COLORS["fg_secondary"]).pack(anchor="w", pady=(0, 10))

        self.export_vars = {}

        exports = [
            ("srt", "Standard SRT", True),
            ("styled_srt", "Styled SRT (with metadata)", True),
            ("keywords", "Keywords List", True),
            ("report", "JSON Report", True),
            ("davinci", "DaVinci Resolve (EDL)", True),
            ("fusion_textplus", "DaVinci Text+ (.comp)", True),
            ("capcut", "CapCut JSON", True),
            ("premiere", "Premiere Markers", True),
            ("ass", "ASS Subtitles", False),
        ]

        # Create two columns
        grid = tk.Frame(content, bg=COLORS["bg_card"])
        grid.pack(fill="x")

        left_col = tk.Frame(grid, bg=COLORS["bg_card"])
        left_col.pack(side="left", fill="y")

        right_col = tk.Frame(grid, bg=COLORS["bg_card"])
        right_col.pack(side="left", fill="y", padx=(30, 0))

        for i, (key, text, default) in enumerate(exports):
            var = tk.BooleanVar(value=default)
            self.export_vars[key] = var

            col = left_col if i < 5 else right_col
            ModernCheckbox(col, text, variable=var).pack(anchor="w", pady=4)

    def _create_status_card(self, parent):
        """Create status and log card."""
        card = Card(parent, title="Status")
        card.pack(fill="both", expand=True, pady=(0, 15))

        # Progress
        progress_frame = tk.Frame(card.content, bg=COLORS["bg_card"])
        progress_frame.pack(fill="x", pady=(0, 10))

        self.progress = ttk.Progressbar(progress_frame,
                                        style="Modern.Horizontal.TProgressbar",
                                        mode="determinate",
                                        length=240)
        self.progress.pack(fill="x")

        self.status_var = tk.StringVar(value="Ready")
        self.status_label = tk.Label(progress_frame,
                                    textvariable=self.status_var,
                                    font=FONTS["small"],
                                    bg=COLORS["bg_card"],
                                    fg=COLORS["fg_secondary"])
        self.status_label.pack(anchor="w", pady=(6, 0))

        # Log
        log_frame = tk.Frame(card.content, bg=COLORS["bg_input"],
                            highlightbackground=COLORS["border"],
                            highlightthickness=1)
        log_frame.pack(fill="both", expand=True)

        self.log_text = tk.Text(log_frame,
                               bg=COLORS["bg_input"],
                               fg=COLORS["fg_secondary"],
                               font=FONTS["mono"],
                               height=12,
                               relief="flat",
                               state="disabled",
                               wrap="word")
        self.log_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _create_actions_card(self, parent):
        """Create actions card."""
        card = Card(parent)
        card.pack(fill="x", pady=(0, 15))

        # Process button - full width
        process_frame = tk.Frame(card.content, bg=COLORS["bg_card"])
        process_frame.pack(fill="x", pady=(0, 10))

        self.process_btn = tk.Button(process_frame, text="Process Video",
                                     command=self._start_processing,
                                     bg=COLORS["accent"],
                                     fg="#ffffff",
                                     font=FONTS["button"],
                                     relief="flat",
                                     cursor="hand2",
                                     activebackground=COLORS["accent_hover"],
                                     activeforeground="#ffffff")
        self.process_btn.pack(fill="x", ipady=12)
        self.process_btn.bind("<Enter>", lambda e: self.process_btn.config(bg=COLORS["accent_hover"]))
        self.process_btn.bind("<Leave>", lambda e: self.process_btn.config(bg=COLORS["accent"]))

        # Open folder button - full width
        folder_frame = tk.Frame(card.content, bg=COLORS["bg_card"])
        folder_frame.pack(fill="x")

        self.folder_btn = tk.Button(folder_frame, text="Open Output Folder",
                                    command=self._open_folder,
                                    bg=COLORS["bg_input"],
                                    fg=COLORS["fg_primary"],
                                    font=FONTS["button"],
                                    relief="flat",
                                    cursor="hand2",
                                    activebackground=COLORS["border_light"],
                                    activeforeground=COLORS["fg_title"])
        self.folder_btn.pack(fill="x", ipady=10)
        self.folder_btn.bind("<Enter>", lambda e: self.folder_btn.config(bg=COLORS["border_light"]))
        self.folder_btn.bind("<Leave>", lambda e: self.folder_btn.config(bg=COLORS["bg_input"]))

    def _select_file(self):
        """Open file dialog."""
        filename = filedialog.askopenfilename(
            title="Select Video",
            filetypes=[("Videos", "*.mp4 *.mkv *.avi *.mov *.webm"), ("All", "*.*")]
        )
        if filename:
            self.selected_files = [filename]
            name = Path(filename).name
            self.file_label.config(text=name, fg=COLORS["fg_title"])
            self.file_path.config(text=filename)
            self.file_icon.config(text="", fg=COLORS["success"])
            self._log(f"Selected: {name}")

    def _log(self, message):
        """Add message to log."""
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"{message}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")
        self.root.update()

    def _start_processing(self):
        """Start video processing."""
        if not self.selected_files:
            messagebox.showwarning("No File", "Please select a video file first.")
            return

        if self.processing:
            return

        self.processing = True
        self.process_btn.config(state="disabled", bg=COLORS["bg_input"])
        self.progress["value"] = 0

        thread = threading.Thread(target=self._process_video)
        thread.daemon = True
        thread.start()

    def _process_video(self):
        """Process video (background thread)."""
        try:
            video_path = self.selected_files[0]

            # Build config from GUI
            config = load_config()
            config['transcription']['language'] = self.language_var.get()
            config['transcription']['model'] = self.model_var.get()
            config['retention']['preset'] = self.preset_var.get()
            config['retention']['max_words_per_segment'] = int(self.max_words_var.get())
            config['nlp']['enabled'] = self.nlp_var.get()
            config['nlp']['sensitivity'] = self.sensitivity_var.get()

            # Keyword categories
            kw_cats = {}
            for key, vars_dict in self.keyword_config.items():
                kw_cats[key] = {
                    "enabled": vars_dict["enabled_var"].get(),
                    "color": vars_dict["color_var"].get(),
                    "size": vars_dict["size_var"].get(),
                }
            config['nlp']['keyword_categories'] = kw_cats

            # Set exports
            config['output']['styled_srt'] = self.export_vars['styled_srt'].get()
            config['output']['keywords_list'] = self.export_vars['keywords'].get()
            config['output']['report_json'] = self.export_vars['report'].get()
            config['output']['exports']['davinci_resolve'] = self.export_vars['davinci'].get()
            config['output']['exports']['fusion_textplus'] = self.export_vars['fusion_textplus'].get()
            config['output']['exports']['capcut'] = self.export_vars['capcut'].get()
            config['output']['exports']['premiere'] = self.export_vars['premiere'].get()
            config['output']['exports']['ass_subtitles'] = self.export_vars['ass'].get()

            self.status_var.set("Initializing...")
            self._log(f"\nProcessing: {Path(video_path).name}")
            self._log(f"Preset: {self.preset_var.get()}")
            self.progress["value"] = 5

            # Create processor
            processor = AutoSubPro(config=config)

            self.status_var.set("Loading AI model...")
            self.progress["value"] = 10

            # Process
            result = processor.process_video(video_path)

            self.progress["value"] = 100

            if result['success']:
                report = result.get('report', {})
                raw_score = report.get('retention', {}).get('score', None)
                score = f"{raw_score:.0f}" if isinstance(raw_score, (int, float)) else "N/A"
                segments = report.get('statistics', {}).get('total_segments', 'N/A')
                keywords = report.get('statistics', {}).get('emphasis_words', 'N/A')
                files = len(result.get('outputs', {}))

                self.status_var.set(f"Concluído! Score: {score}/100")
                self._log(f"\n{'='*30}")
                self._log(f"Retention Score: {score}/100")
                self._log(f"Segments: {segments}")
                self._log(f"Keywords: {keywords}")
                self._log(f"Files: {files}")
                self._log(f"{'='*30}")

                messagebox.showinfo("Sucesso",
                    f"Vídeo processado com sucesso!\n\n"
                    f"Retention Score: {score}/100\n"
                    f"Segmentos: {segments}\n"
                    f"Arquivos gerados: {files}")
            else:
                raise Exception(result.get('error', 'Unknown error'))

        except Exception as e:
            self.status_var.set("Error occurred")
            self._log(f"\nERROR: {e}")
            messagebox.showerror("Error", str(e))

        finally:
            self.processing = False
            self.process_btn.config(state="normal", bg=COLORS["accent"])

    def _open_folder(self):
        """Open output folder."""
        if self.selected_files:
            folder = Path(self.selected_files[0]).parent
            os.startfile(folder)
        else:
            messagebox.showinfo("Info", "Select a file first")

    def run(self):
        """Start GUI."""
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - 850) // 2
        y = (self.root.winfo_screenheight() - 780) // 2
        self.root.geometry(f"850x780+{x}+{y}")
        self._log("AutoSub Pro ready!")
        self._log("Select a video and click Process")
        self.root.mainloop()


if __name__ == "__main__":
    app = AutoSubProGUI()
    app.run()
