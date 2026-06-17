import sys
import os
import socket
import sqlite3
import json
import time
import subprocess
import threading
import urllib.request
import customtkinter as ctk
from tkinter import messagebox, filedialog

# Configure CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# Custom GUI Application class running the server status and logs dashboard
class WaifuLogPanel(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Window settings
        self.title("WAIFU System Monitor & Control Hub 2.0")
        self.geometry("1200x700")
        self.minsize(1000, 600)
        
        self.db_path = "waifu_memory.db"
        self.log_path = "waifu_server.log"
        self.server_thread = None
        self.server_loop = None
        self.selected_filter = "ALL"
        self.search_query = ""
        self.selected_event_payload = None
        self.last_timeline_text = ""
        self.last_memories_text = ""

        # Custom UI Palette (Cyberpunk Theme)
        self.bg_color = "#070B19"
        self.card_color = "#0F162E"
        self.accent_cyan = "#00FFCC"
        self.accent_purple = "#8A2BE2"
        self.accent_red = "#FF3366"
        self.accent_green = "#00FF66"
        self.accent_yellow = "#FFCC00"
        self.text_dim = "#A0A5C0"

        # Apply root background
        self.configure(fg_color=self.bg_color)
        
        self._build_ui()
        self._check_initial_server_status()
        self._refresh_memories_list()
        self._start_update_loop()

    # Build GUI tabs, layouts, frames, and styling configurations
    def _build_ui(self):
        # Grid Configuration
        self.grid_columnconfigure(0, weight=5) # Left side (Events/Timeline)
        self.grid_columnconfigure(1, weight=6) # Right side (Playground/Console/Details)
        self.grid_rowconfigure(1, weight=1)    # Main content row
        
        # ---------------- 1. HEADER FRAME ----------------
        self.header_frame = ctk.CTkFrame(self, fg_color=self.card_color, height=120, corner_radius=8, border_width=1, border_color=self.accent_purple)
        self.header_frame.grid(row=0, column=0, columnspan=2, padx=15, pady=10, sticky="nsew")
        self.header_frame.grid_propagate(False)
        self.header_frame.grid_columnconfigure(0, weight=1)
        
        # Title
        self.title_label = ctk.CTkLabel(
            self.header_frame, 
            text="WAIFU COMPANION SYSTEM HUB 2.0", 
            font=ctk.CTkFont(family="Courier", size=18, weight="bold"),
            text_color=self.accent_cyan
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(8, 2), sticky="w")
        
        # Server Status Card
        self.status_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.status_frame.grid(row=0, column=1, padx=20, pady=(8, 2), sticky="e")
        
        self.status_dot = ctk.CTkLabel(
            self.status_frame, 
            text="●", 
            font=ctk.CTkFont(size=20),
            text_color=self.accent_red
        )
        self.status_dot.grid(row=0, column=0, padx=5)
        
        self.status_label = ctk.CTkLabel(
            self.status_frame, 
            text="SERVER: STOPPED", 
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.text_dim
        )
        self.status_label.grid(row=0, column=1, padx=5, sticky="w")
        
        self.server_btn = ctk.CTkButton(
            self.status_frame,
            text="START SERVER",
            fg_color=self.accent_purple,
            hover_color="#6D1EBF",
            width=110,
            height=28,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._toggle_server
        )
        self.server_btn.grid(row=0, column=2, padx=15)
        
        self.diagnostics_btn = ctk.CTkButton(
            self.status_frame,
            text="HEALTH CHECK",
            fg_color=self.card_color,
            hover_color="#18234B",
            border_width=1,
            border_color=self.accent_cyan,
            text_color=self.accent_cyan,
            width=110,
            height=28,
            font=ctk.CTkFont(size=10, weight="bold"),
            command=self._run_diagnostics
        )
        self.diagnostics_btn.grid(row=0, column=3, padx=5)

        # Status HUD Bar (Layered Details)
        self.hud_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.hud_frame.grid(row=1, column=0, columnspan=2, padx=20, pady=(2, 5), sticky="w")
        
        # Link Dots & Info
        self.phone_dot = ctk.CTkLabel(self.hud_frame, text="●", font=ctk.CTkFont(size=14), text_color=self.accent_red)
        self.phone_dot.grid(row=0, column=0, padx=(0, 2))
        self.phone_lbl = ctk.CTkLabel(self.hud_frame, text="PHONE: DISCONNECTED", font=ctk.CTkFont(size=10, weight="bold"), text_color=self.text_dim)
        self.phone_lbl.grid(row=0, column=1, padx=(0, 15))
        
        self.llama_dot = ctk.CTkLabel(self.hud_frame, text="●", font=ctk.CTkFont(size=14), text_color=self.accent_red)
        self.llama_dot.grid(row=0, column=2, padx=(0, 2))
        self.llama_lbl = ctk.CTkLabel(self.hud_frame, text="LLAMA: OFFLINE", font=ctk.CTkFont(size=10, weight="bold"), text_color=self.text_dim)
        self.llama_lbl.grid(row=0, column=3, padx=(0, 15))
        
        self.tts_dot = ctk.CTkLabel(self.hud_frame, text="●", font=ctk.CTkFont(size=14), text_color=self.accent_red)
        self.tts_dot.grid(row=0, column=4, padx=(0, 2))
        self.tts_lbl = ctk.CTkLabel(self.hud_frame, text="SOVITS: OFFLINE", font=ctk.CTkFont(size=10, weight="bold"), text_color=self.text_dim)
        self.tts_lbl.grid(row=0, column=5, padx=(0, 15))
        
        self.vlm_dot = ctk.CTkLabel(self.hud_frame, text="●", font=ctk.CTkFont(size=14), text_color=self.text_dim)
        self.vlm_dot.grid(row=0, column=6, padx=(0, 2))
        self.vlm_lbl = ctk.CTkLabel(self.hud_frame, text="VLM: DISABLED", font=ctk.CTkFont(size=10, weight="bold"), text_color=self.text_dim)
        self.vlm_lbl.grid(row=0, column=7, padx=(0, 15))

        self.db_dot = ctk.CTkLabel(self.hud_frame, text="●", font=ctk.CTkFont(size=14), text_color=self.accent_red)
        self.db_dot.grid(row=0, column=8, padx=(0, 2))
        self.db_lbl = ctk.CTkLabel(self.hud_frame, text="SQLITE: OFFLINE", font=ctk.CTkFont(size=10, weight="bold"), text_color=self.text_dim)
        self.db_lbl.grid(row=0, column=9, padx=(0, 15))

        self.chroma_dot = ctk.CTkLabel(self.hud_frame, text="●", font=ctk.CTkFont(size=14), text_color=self.accent_red)
        self.chroma_dot.grid(row=0, column=10, padx=(0, 2))
        self.chroma_lbl = ctk.CTkLabel(self.hud_frame, text="CHROMA: OFFLINE", font=ctk.CTkFont(size=10, weight="bold"), text_color=self.text_dim)
        self.chroma_lbl.grid(row=0, column=11, padx=(0, 15))

        # Model & Session Info
        self.info_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.info_frame.grid(row=2, column=0, columnspan=2, padx=20, pady=(0, 8), sticky="w")
        self.model_lbl = ctk.CTkLabel(self.info_frame, text="ACTIVE MODEL: Qwen3-4B-Q4", font=ctk.CTkFont(family="Consolas", size=9), text_color=self.accent_cyan)
        self.model_lbl.grid(row=0, column=0, padx=(0, 30))
        self.session_lbl = ctk.CTkLabel(self.info_frame, text="ACTIVE SESSION: None", font=ctk.CTkFont(family="Consolas", size=9), text_color=self.accent_yellow)
        self.session_lbl.grid(row=0, column=1, padx=(0, 30))

        # Display laptop IP address
        local_ip = "127.0.0.1"
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except Exception:
            pass
        self.ip_lbl = ctk.CTkLabel(self.info_frame, text=f"LAPTOP IP: {local_ip}", font=ctk.CTkFont(family="Consolas", size=9), text_color=self.accent_purple)
        self.ip_lbl.grid(row=0, column=2)

        # ---------------- 2. LEFT PANEL (LOGS & TIMELINE) ----------------
        self.left_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.left_frame.grid(row=1, column=0, padx=15, pady=5, sticky="nsew")
        
        self.left_tabs = ctk.CTkTabview(self.left_frame, fg_color=self.card_color, border_width=1, border_color="#18234B")
        self.left_tabs.pack(fill="both", expand=True)
        
        self.tab_db_events = self.left_tabs.add("DB Eventlog")
        self.tab_chat_timeline = self.left_tabs.add("Live Chat Timeline")

        # --- DB Eventlog Sub-tab ---
        self.tab_db_events.grid_columnconfigure(0, weight=1)
        self.tab_db_events.grid_rowconfigure(1, weight=1)
        
        # Search & Filter Frame
        self.search_frame = ctk.CTkFrame(self.tab_db_events, fg_color="transparent", height=35)
        self.search_frame.grid(row=0, column=0, pady=(5, 5), padx=5, sticky="ew")
        
        self.event_search_entry = ctk.CTkEntry(self.search_frame, placeholder_text="Search logs...", height=26, font=ctk.CTkFont(size=11))
        self.event_search_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.event_search_entry.bind("<KeyRelease>", self._on_search_change)
        
        self.filter_val = ctk.CTkComboBox(self.search_frame, values=["ALL", "SPEECH", "COMMAND", "HEARTBEAT"], width=100, height=26, font=ctk.CTkFont(size=10), command=self._set_filter)
        self.filter_val.set("ALL")
        self.filter_val.pack(side="left", padx=(0, 5))

        self.events_scroll = ctk.CTkScrollableFrame(
            self.tab_db_events, 
            fg_color="#0A0F24", 
            border_width=0,
            label_text="DATABASE LOGGED EVENTS (LIMIT 50)",
            label_text_color=self.accent_cyan,
            label_font=ctk.CTkFont(family="Courier", size=11, weight="bold")
        )
        self.events_scroll.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.events_scroll.grid_columnconfigure(0, weight=1)

        # --- Live Chat Timeline Sub-tab ---
        self.tab_chat_timeline.grid_columnconfigure(0, weight=1)
        self.tab_chat_timeline.grid_rowconfigure(0, weight=1)
        
        self.chat_timeline_box = ctk.CTkTextbox(
            self.tab_chat_timeline,
            fg_color="#060914",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Consolas", size=10),
            wrap="word"
        )
        self.chat_timeline_box.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.chat_timeline_box.configure(state="disabled")

        # ---------------- 3. RIGHT PANEL (DETAILS, SETTINGS, PLAYGROUND) ----------------
        self.right_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.right_frame.grid(row=1, column=1, padx=(0, 15), pady=5, sticky="nsew")
        
        self.right_tabs = ctk.CTkTabview(self.right_frame, fg_color=self.card_color, border_width=1, border_color="#18234B")
        self.right_tabs.pack(fill="both", expand=True)
        
        self.tab_details = self.right_tabs.add("Payload Details")
        self.tab_settings = self.right_tabs.add("Settings")
        self.tab_memories = self.right_tabs.add("User Facts")
        self.tab_playground = self.right_tabs.add("Playground")
        self.tab_console = self.right_tabs.add("Console Logs")

        # --- Payload Details Tab ---
        self.tab_details.grid_columnconfigure(0, weight=1)
        self.tab_details.grid_rowconfigure(1, weight=1)
        
        self.detail_header = ctk.CTkLabel(
            self.tab_details,
            text="CLICK EVENT IN THE LEFT EVENTLOG TO SHOW PAYLOAD",
            font=ctk.CTkFont(family="Courier", size=11, weight="bold"),
            text_color=self.accent_cyan,
            anchor="w"
        )
        self.detail_header.grid(row=0, column=0, padx=15, pady=8, sticky="ew")
        
        self.detail_textbox = ctk.CTkTextbox(
            self.tab_details,
            fg_color="#090E20",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Consolas", size=10)
        )
        self.detail_textbox.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.detail_textbox.configure(state="disabled")

        # --- Settings Tab ---
        self.tab_settings_scroll = ctk.CTkScrollableFrame(self.tab_settings, fg_color="transparent")
        self.tab_settings_scroll.pack(fill="both", expand=True, padx=5, pady=5)
        self.tab_settings_scroll.grid_columnconfigure(1, weight=1)

        # Load existing config
        self.config_data = {}
        self._load_current_config()

        row_idx = 0

        # Personality Config Editor
        ctk.CTkLabel(self.tab_settings_scroll, text="Override Personality:", font=ctk.CTkFont(weight="bold")).grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_personality = ctk.CTkComboBox(self.tab_settings_scroll, values=["tsundere", "yandere", "kuudere", "dandere", "custom"], command=self._on_personality_selected)
        self.opt_personality.set(self.config_data.get("personality", "tsundere"))
        self.opt_personality.grid(row=row_idx, column=1, padx=10, pady=5, sticky="ew")
        
        row_idx += 1

        # Personality description prompt textbox
        ctk.CTkLabel(self.tab_settings_scroll, text="Personality Prompt:", font=ctk.CTkFont(size=11)).grid(row=row_idx, column=0, padx=10, pady=5, sticky="nw")
        self.personality_prompt_text = ctk.CTkTextbox(self.tab_settings_scroll, height=80, fg_color="#090E20", font=ctk.CTkFont(size=10))
        self.personality_prompt_text.grid(row=row_idx, column=1, padx=10, pady=5, sticky="ew")
        
        row_idx += 1

        ctk.CTkLabel(self.tab_settings_scroll, text="Behavior Intensity:", font=ctk.CTkFont(weight="bold")).grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_intensity = ctk.CTkComboBox(self.tab_settings_scroll, values=["calm", "playful", "energetic", "quiet"])
        self.opt_intensity.set(self.config_data.get("behavior_intensity", "playful"))
        self.opt_intensity.grid(row=row_idx, column=1, padx=10, pady=5, sticky="ew")
        
        row_idx += 1

        ctk.CTkLabel(self.tab_settings_scroll, text="Custom Prefix Prompt:", font=ctk.CTkFont(weight="bold")).grid(row=row_idx, column=0, padx=10, pady=5, sticky="nw")
        self.opt_prefix = ctk.CTkTextbox(self.tab_settings_scroll, height=60, fg_color="#090E20", font=ctk.CTkFont(size=10))
        self.opt_prefix.insert("1.0", self.config_data.get("prefix_prompt", ""))
        self.opt_prefix.grid(row=row_idx, column=1, padx=10, pady=5, sticky="ew")
        
        row_idx += 1

        # Proactive frequency
        ctk.CTkLabel(self.tab_settings_scroll, text="Proactive Frequency (Heartbeats):").grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_frequency = ctk.CTkEntry(self.tab_settings_scroll, height=26)
        self.opt_frequency.insert(0, str(self.config_data.get("proactive_frequency", 6)))
        self.opt_frequency.grid(row=row_idx, column=1, padx=10, pady=5, sticky="ew")
        
        row_idx += 1

        # Quiet Hours Config
        ctk.CTkLabel(self.tab_settings_scroll, text="Enable Quiet Hours:", font=ctk.CTkFont(weight="bold")).grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_quiet_enabled = ctk.CTkCheckBox(self.tab_settings_scroll, text="Suppress Proactive Speech & Whisper responses", height=20)
        if self.config_data.get("quiet_hours_enabled", False):
            self.opt_quiet_enabled.select()
        self.opt_quiet_enabled.grid(row=row_idx, column=1, padx=10, pady=5, sticky="w")
        
        row_idx += 1

        ctk.CTkLabel(self.tab_settings_scroll, text="Quiet Hours Start (HH:MM):").grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_quiet_start = ctk.CTkEntry(self.tab_settings_scroll, height=26)
        self.opt_quiet_start.insert(0, self.config_data.get("quiet_hours_start", "22:00"))
        self.opt_quiet_start.grid(row=row_idx, column=1, padx=10, pady=5, sticky="ew")
        
        row_idx += 1

        ctk.CTkLabel(self.tab_settings_scroll, text="Quiet Hours End (HH:MM):").grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_quiet_end = ctk.CTkEntry(self.tab_settings_scroll, height=26)
        self.opt_quiet_end.insert(0, self.config_data.get("quiet_hours_end", "08:00"))
        self.opt_quiet_end.grid(row=row_idx, column=1, padx=10, pady=5, sticky="ew")
        
        row_idx += 1

        # Focus / Meeting Suppression Toggles
        ctk.CTkLabel(self.tab_settings_scroll, text="Focus App Suppression:", font=ctk.CTkFont(weight="bold")).grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_focus_enabled = ctk.CTkCheckBox(self.tab_settings_scroll, text="Slow down chatter during focus tasks", height=20)
        if self.config_data.get("suppression_focus_enabled", False):
            self.opt_focus_enabled.select()
        self.opt_focus_enabled.grid(row=row_idx, column=1, padx=10, pady=5, sticky="w")
        
        row_idx += 1

        ctk.CTkLabel(self.tab_settings_scroll, text="Meeting App Suppression:", font=ctk.CTkFont(weight="bold")).grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_meeting_enabled = ctk.CTkCheckBox(self.tab_settings_scroll, text="Mute completely during video calls", height=20)
        if self.config_data.get("suppression_meeting_enabled", False):
            self.opt_meeting_enabled.select()
        self.opt_meeting_enabled.grid(row=row_idx, column=1, padx=10, pady=5, sticky="w")
        
        row_idx += 1

        # Do Not Disturb (DND)
        ctk.CTkLabel(self.tab_settings_scroll, text="Do Not Disturb (DND):", font=ctk.CTkFont(weight="bold")).grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_dnd_enabled = ctk.CTkCheckBox(self.tab_settings_scroll, text="Mute all proactive speech and reminders", height=20)
        if self.config_data.get("dnd_enabled", False):
            self.opt_dnd_enabled.select()
        self.opt_dnd_enabled.grid(row=row_idx, column=1, padx=10, pady=5, sticky="w")
        
        row_idx += 1

        # Coding Companion
        ctk.CTkLabel(self.tab_settings_scroll, text="Coding Companion:", font=ctk.CTkFont(weight="bold")).grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_coding_enabled = ctk.CTkCheckBox(self.tab_settings_scroll, text="Enable developer rubber-duck prompts in IDEs", height=20)
        if self.config_data.get("coding_companion_enabled", True):
            self.opt_coding_enabled.select()
        self.opt_coding_enabled.grid(row=row_idx, column=1, padx=10, pady=5, sticky="w")
        
        row_idx += 1

        # Notification Allowlist
        ctk.CTkLabel(self.tab_settings_scroll, text="Notification Allowlist:", font=ctk.CTkFont(weight="bold")).grid(row=row_idx, column=0, padx=10, pady=5, sticky="w")
        self.opt_allowlist_enabled = ctk.CTkCheckBox(self.tab_settings_scroll, text="Filter phone notifications by package name", height=20)
        if self.config_data.get("notification_allowlist_enabled", False):
            self.opt_allowlist_enabled.select()
        self.opt_allowlist_enabled.grid(row=row_idx, column=1, padx=10, pady=5, sticky="w")
        
        row_idx += 1

        # Allowed Packages prefixes
        ctk.CTkLabel(self.tab_settings_scroll, text="Allowed Packages (one per line):", font=ctk.CTkFont(size=11)).grid(row=row_idx, column=0, padx=10, pady=5, sticky="nw")
        self.opt_allowlist = ctk.CTkTextbox(self.tab_settings_scroll, height=60, fg_color="#090E20", font=ctk.CTkFont(size=10))
        allowlist_vals = "\n".join(self.config_data.get("notification_allowlist", []))
        self.opt_allowlist.insert("1.0", allowlist_vals)
        self.opt_allowlist.grid(row=row_idx, column=1, padx=10, pady=5, sticky="ew")
        
        row_idx += 1

        # Save Settings Button
        self.save_settings_btn = ctk.CTkButton(
            self.tab_settings_scroll,
            text="SAVE SYSTEM SETTINGS",
            fg_color=self.accent_purple,
            hover_color="#6D1EBF",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._save_advanced_config
        )
        self.save_settings_btn.grid(row=row_idx, column=0, columnspan=2, padx=10, pady=15, sticky="ew")

        row_idx += 1

        # Active Scheduled Reminders Viewer
        ctk.CTkLabel(self.tab_settings_scroll, text="ACTIVE SCHEDULED REMINDERS:", font=ctk.CTkFont(weight="bold", size=12)).grid(row=row_idx, column=0, columnspan=2, padx=10, pady=(20, 5), sticky="w")
        
        row_idx += 1
        self.reminders_viewer = ctk.CTkTextbox(self.tab_settings_scroll, height=100, fg_color="#090E20", font=ctk.CTkFont(family="Consolas", size=10))
        self.reminders_viewer.grid(row=row_idx, column=0, columnspan=2, padx=10, pady=5, sticky="ew")
        self.reminders_viewer.configure(state="disabled")

        # Load personality text initially
        self._on_personality_selected(self.opt_personality.get())

        # --- User Facts Tab ---
        self.tab_memories.grid_columnconfigure(0, weight=1)
        self.tab_memories.grid_rowconfigure(1, weight=1)
        
        self.memory_header_frame = ctk.CTkFrame(self.tab_memories, fg_color="transparent")
        self.memory_header_frame.grid(row=0, column=0, padx=10, pady=5, sticky="ew")
        
        self.memory_title = ctk.CTkLabel(
            self.memory_header_frame, 
            text="LONG-TERM FACTS (SEMANTIC MEMORY)", 
            font=ctk.CTkFont(family="Courier", size=11, weight="bold"), 
            text_color=self.accent_cyan
        )
        self.memory_title.pack(side="left")
        
        # Fact Keyword Filter
        self.fact_search_entry = ctk.CTkEntry(self.memory_header_frame, placeholder_text="Filter facts...", width=150, height=24, font=ctk.CTkFont(size=10))
        self.fact_search_entry.pack(side="right", padx=(5, 0))
        self.fact_search_entry.bind("<KeyRelease>", lambda e: self._refresh_memories_list())
        
        self.memory_textbox = ctk.CTkTextbox(
            self.tab_memories, 
            fg_color="#090E20", 
            text_color="#FFFFFF", 
            font=ctk.CTkFont(family="Consolas", size=9),
            height=120
        )
        self.memory_textbox.grid(row=1, column=0, padx=10, pady=5, sticky="nsew")
        self.memory_textbox.configure(state="disabled")
        
        self.mem_control_frame = ctk.CTkFrame(self.tab_memories, fg_color="transparent")
        self.mem_control_frame.grid(row=2, column=0, padx=10, pady=5, sticky="ew")
        self.mem_control_frame.grid_columnconfigure(0, weight=1)
        
        # Add fact input
        self.entry_add_fact = ctk.CTkEntry(self.mem_control_frame, placeholder_text="Enter new fact to remember (e.g. User likes sushi)", height=26, font=ctk.CTkFont(size=10))
        self.entry_add_fact.grid(row=0, column=0, padx=(0, 5), pady=2, sticky="ew")
        
        self.btn_add_fact = ctk.CTkButton(self.mem_control_frame, text="ADD FACT", width=80, height=26, fg_color=self.accent_purple, hover_color="#6D1EBF", font=ctk.CTkFont(size=9, weight="bold"), command=self._add_memory_fact)
        self.btn_add_fact.grid(row=0, column=1, padx=2, pady=2, sticky="e")
        
        # Forget fact input
        self.entry_delete_fact = ctk.CTkEntry(self.mem_control_frame, placeholder_text="Fact ID to forget (e.g. 5)", height=26, font=ctk.CTkFont(size=10))
        self.entry_delete_fact.grid(row=1, column=0, padx=(0, 5), pady=2, sticky="ew")
        
        self.btn_delete_fact = ctk.CTkButton(self.mem_control_frame, text="FORGET ID", width=80, height=26, fg_color=self.accent_red, hover_color="#C01040", font=ctk.CTkFont(size=9, weight="bold"), command=self._delete_memory_fact)
        self.btn_delete_fact.grid(row=1, column=1, padx=2, pady=2, sticky="e")

        # --- Playground Tab ---
        self.playground_scroll = ctk.CTkScrollableFrame(self.tab_playground, fg_color="transparent")
        self.playground_scroll.pack(fill="both", expand=True, padx=5, pady=5)
        self.playground_scroll.grid_columnconfigure(0, weight=1)

        # LLM Test Box
        llm_frame = ctk.CTkFrame(self.playground_scroll, fg_color="#0A1024", border_width=1, border_color="#18234B", corner_radius=6)
        llm_frame.grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        llm_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(llm_frame, text="TEST LLM GENERATION TURN", font=ctk.CTkFont(weight="bold", size=11), text_color=self.accent_cyan).grid(row=0, column=0, padx=10, pady=5, sticky="w")
        self.llm_test_entry = ctk.CTkEntry(llm_frame, placeholder_text="Enter prompt to Waifu...", height=26, font=ctk.CTkFont(size=11))
        self.llm_test_entry.grid(row=1, column=0, padx=10, pady=5, sticky="ew")
        self.llm_test_btn = ctk.CTkButton(llm_frame, text="GENERATE RESP", width=120, height=26, font=ctk.CTkFont(size=10, weight="bold"), fg_color=self.accent_purple, command=self._run_llm_test)
        self.llm_test_btn.grid(row=1, column=1, padx=10, pady=5, sticky="e")

        # TTS Test Box
        tts_frame = ctk.CTkFrame(self.playground_scroll, fg_color="#0A1024", border_width=1, border_color="#18234B", corner_radius=6)
        tts_frame.grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        tts_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(tts_frame, text="TEST TTS SYNTHESIS (LOCAL GPT-SOVITS)", font=ctk.CTkFont(weight="bold", size=11), text_color=self.accent_cyan).grid(row=0, column=0, padx=10, pady=5, sticky="w")
        self.tts_test_entry = ctk.CTkEntry(tts_frame, placeholder_text="Enter text to synthesize...", height=26, font=ctk.CTkFont(size=11))
        self.tts_test_entry.grid(row=1, column=0, padx=10, pady=5, sticky="ew")
        self.tts_test_btn = ctk.CTkButton(tts_frame, text="SYNTHESIZE", width=120, height=26, font=ctk.CTkFont(size=10, weight="bold"), fg_color=self.accent_purple, command=self._run_tts_test)
        self.tts_test_btn.grid(row=1, column=1, padx=10, pady=5, sticky="e")

        # VLM Test Box
        vlm_frame = ctk.CTkFrame(self.playground_scroll, fg_color="#0A1024", border_width=1, border_color="#18234B", corner_radius=6)
        vlm_frame.grid(row=2, column=0, padx=5, pady=5, sticky="ew")
        vlm_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(vlm_frame, text="TEST VLM Surroundings Analysis", font=ctk.CTkFont(weight="bold", size=11), text_color=self.accent_cyan).grid(row=0, column=0, padx=10, pady=5, sticky="w")
        self.vlm_test_btn = ctk.CTkButton(vlm_frame, text="CHOOSE LOCAL IMAGE FILE", height=26, font=ctk.CTkFont(size=10, weight="bold"), fg_color=self.card_color, border_width=1, border_color=self.accent_cyan, text_color=self.accent_cyan, command=self._run_vlm_test)
        self.vlm_test_btn.grid(row=1, column=0, padx=10, pady=8, sticky="w")

        # Playground output box
        ctk.CTkLabel(self.playground_scroll, text="PLAYGROUND OUTPUT LOG:", font=ctk.CTkFont(size=10)).grid(row=3, column=0, padx=10, pady=(5, 0), sticky="w")
        self.playground_output = ctk.CTkTextbox(self.playground_scroll, height=120, fg_color="#060914", font=ctk.CTkFont(family="Consolas", size=9))
        self.playground_output.grid(row=4, column=0, padx=5, pady=5, sticky="ew")
        self.playground_output.configure(state="disabled")

        # --- Console Logs Tab ---
        self.tab_console.grid_columnconfigure(0, weight=1)
        self.tab_console.grid_rowconfigure(0, weight=1)
        self.console_scroll = ctk.CTkTextbox(
            self.tab_console, 
            fg_color="#030611", 
            border_width=0,
            text_color="#C0C7E2",
            font=ctk.CTkFont(family="Consolas", size=10)
        )
        self.console_scroll.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        # ---------------- 4. FOOTER CONTROLS ----------------
        self.footer_frame = ctk.CTkFrame(self, fg_color="transparent", height=40)
        self.footer_frame.grid(row=2, column=0, columnspan=2, padx=15, pady=10, sticky="ew")
        self.footer_frame.grid_columnconfigure(1, weight=1)
        
        self.clear_btn = ctk.CTkButton(
            self.footer_frame,
            text="CLEAR DATABASE",
            fg_color="#2A1625",
            border_width=1,
            border_color=self.accent_red,
            text_color=self.accent_red,
            hover_color="#4F1022",
            width=120,
            command=self._clear_database
        )
        self.clear_btn.grid(row=0, column=0, sticky="w")
        
        self.refresh_lbl = ctk.CTkLabel(
            self.footer_frame, 
            text="Auto-refreshing status & timeline...", 
            font=ctk.CTkFont(size=10, slant="italic"),
            text_color="#707693"
        )
        self.refresh_lbl.grid(row=0, column=1, sticky="w", padx=20)

    # ---------------- DYNAMIC CONFIG METHODS ----------------

    def _load_current_config(self):
        config_path = "config.json"
        if os.path.exists(config_path):
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    self.config_data = json.load(f)
            except Exception as e:
                self._log_local_message(f"Error loading config: {e}")

    def _on_personality_selected(self, personality):
        # Load the corresponding text from personalities.json
        personalities_path = "personalities.json"
        if os.path.exists(personalities_path):
            try:
                with open(personalities_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    prompt = data.get(personality.lower(), "")
                    self.personality_prompt_text.delete("1.0", "end")
                    self.personality_prompt_text.insert("1.0", prompt)
            except Exception as e:
                self._log_local_message(f"Failed to load personality prompt: {e}")

    # Save updated GUI settings properties back to config.json
    def _save_advanced_config(self):
        # Collect values from GUI elements
        self.config_data["personality"] = self.opt_personality.get()
        self.config_data["behavior_intensity"] = self.opt_intensity.get()
        self.config_data["prefix_prompt"] = self.opt_prefix.get("1.0", "end-1c").strip()
        
        # Save edited personality prompt back to personalities.json
        p_name = self.opt_personality.get().lower()
        p_prompt = self.personality_prompt_text.get("1.0", "end-1c").strip()
        personalities_path = "personalities.json"
        if os.path.exists(personalities_path) and p_prompt:
            try:
                with open(personalities_path, "r", encoding="utf-8") as f:
                    p_data = json.load(f)
                p_data[p_name] = p_prompt
                with open(personalities_path, "w", encoding="utf-8") as f:
                    json.dump(p_data, f, indent=4)
                self._log_local_message(f"[Config] Saved personality prompt for '{p_name}' to personalities.json")
            except Exception as e:
                self._log_local_message(f"[Config] Error saving personalities.json: {e}")
        
        try:
            self.config_data["proactive_frequency"] = int(self.opt_frequency.get())
        except ValueError:
            messagebox.showerror("Error", "Proactive Frequency must be a valid integer.")
            return

        self.config_data["quiet_hours_enabled"] = bool(self.opt_quiet_enabled.get())
        self.config_data["quiet_hours_start"] = self.opt_quiet_start.get().strip()
        self.config_data["quiet_hours_end"] = self.opt_quiet_end.get().strip()
        self.config_data["suppression_focus_enabled"] = bool(self.opt_focus_enabled.get())
        self.config_data["suppression_meeting_enabled"] = bool(self.opt_meeting_enabled.get())
        
        self.config_data["dnd_enabled"] = bool(self.opt_dnd_enabled.get())
        self.config_data["coding_companion_enabled"] = bool(self.opt_coding_enabled.get())
        self.config_data["notification_allowlist_enabled"] = bool(self.opt_allowlist_enabled.get())
        
        # Parse allowed packages from textbox (one package per line)
        allowlist_text = self.opt_allowlist.get("1.0", "end-1c").strip()
        allowlist_lines = [line.strip() for line in allowlist_text.split("\n") if line.strip()]
        self.config_data["notification_allowlist"] = allowlist_lines
        
        # Write config.json
        try:
            with open("config.json", "w", encoding="utf-8") as f:
                json.dump(self.config_data, f, indent=4)
            messagebox.showinfo("Success", "System settings successfully updated!")
            self._log_local_message("[Config] Saved advanced settings to config.json.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")

    # ---------------- DIAGNOSTICS & PLAYGROUND METHODS ----------------

    def _run_diagnostics(self):
        """Runs quick port & db checks and pops up a diagnostics summary window."""
        self._log_local_message("[Diagnostics] Running health check diagnostic analysis...")
        
        llama_port = self.config_data.get("llm_port", 8080)
        tts_url = self.config_data.get("gpt_sovits_url", "http://127.0.0.1:9880/tts")
        
        # Check ports
        ws_open = self._is_port_active(8765)
        llama_open = self._is_port_active(llama_port)
        
        tts_port = 9880
        try:
            parts = tts_url.split(":")
            if len(parts) >= 3:
                tts_port = int(parts[2].split("/")[0])
        except: pass
        tts_open = self._is_port_active(tts_port)
        
        # Check SQLite db size
        db_size = 0
        db_valid = False
        if os.path.exists(self.db_path):
            db_size = os.path.getsize(self.db_path)
            try:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT COUNT(*) FROM events")
                    count = cursor.fetchone()[0]
                    db_valid = True
            except: pass
            
        # Check Chroma db directory
        chroma_exists = os.path.exists("chroma_db")
        
        diag_msg = (
            f"=== WAIFU DIAGNOSTICS SUMMARY ===\n\n"
            f"Port status:\n"
            f" - WebSocket Port 8765: {'ONLINE' if ws_open else 'OFFLINE (Stopped)'}\n"
            f" - llama-server Port {llama_port}: {'ONLINE' if llama_open else 'OFFLINE (Subprocess error?)'}\n"
            f" - GPT-SoVITS Port {tts_port}: {'ONLINE' if tts_open else 'OFFLINE (Subprocess error?)'}\n\n"
            f"Database status:\n"
            f" - SQLite waifu_memory.db: {'ONLINE' if db_valid else 'OFFLINE/CORRUPT'} ({db_size/1024:.1f} KB)\n"
            f" - Chroma Vector Database: {'ONLINE (Directory exists)' if chroma_exists else 'OFFLINE'}\n\n"
            f"Recommendation:\n"
            f"{'System is healthy!' if (ws_open and llama_open and tts_open and db_valid) else 'Please check offline modules in command line logs.'}"
        )
        
        # Show message dialog
        diag_win = ctk.CTkToplevel(self)
        diag_win.title("System Diagnostic Report")
        diag_win.geometry("450x320")
        diag_win.configure(fg_color=self.bg_color)
        
        lbl = ctk.CTkLabel(diag_win, text="DIAGNOSTIC HEALTH REPORT", font=ctk.CTkFont(family="Courier", size=13, weight="bold"), text_color=self.accent_cyan)
        lbl.pack(pady=10)
        
        txt = ctk.CTkTextbox(diag_win, fg_color="#0A1024", text_color="#FFFFFF", font=ctk.CTkFont(family="Consolas", size=10))
        txt.pack(fill="both", expand=True, padx=15, pady=10)
        txt.insert("1.0", diag_msg)
        txt.configure(state="disabled")
        
        btn = ctk.CTkButton(diag_win, text="CLOSE", fg_color=self.accent_purple, hover_color="#6D1EBF", width=100, command=diag_win.destroy)
        btn.pack(pady=10)

    def _log_playground(self, text):
        self.playground_output.configure(state="normal")
        self.playground_output.insert("end", f"\n>> {text}")
        self.playground_output.see("end")
        self.playground_output.configure(state="disabled")

    def _run_llm_test(self):
        prompt = self.llm_test_entry.get().strip()
        if not prompt:
            return
        self._log_playground(f"Sending prompt to LLM: '{prompt}'...")
        
        def task():
            try:
                sys.path.append(os.getcwd())
                from brain_client import BrainClient
                brain = BrainClient()
                
                start = time.time()
                response = brain.generate_response(prompt, personality=self.opt_personality.get())
                elapsed = time.time() - start
                
                pretty_resp = json.dumps(response, indent=2)
                self.after(0, lambda: self._log_playground(f"LLM Response received in {elapsed:.2f}s:\n{pretty_resp}"))
            except Exception as e:
                self.after(0, lambda: self._log_playground(f"LLM Test Failed: {e}"))
                
        threading.Thread(target=task, daemon=True).start()

    def _run_tts_test(self):
        text = self.tts_test_entry.get().strip()
        if not text:
            return
        self._log_playground(f"Sending text to GPT-SoVITS: '{text}'...")
        
        def task():
            try:
                sys.path.append(os.getcwd())
                from tts_engine import TTSEngine
                tts_eng = TTSEngine()
                
                start = time.time()
                chunks_count = 0
                total_bytes = 0
                
                # We consume the generator stream to count chunks
                import asyncio
                async def consume_stream():
                    nonlocal chunks_count, total_bytes
                    async for chunk in tts_eng.generate_speech_stream(text):
                        chunks_count += 1
                        total_bytes += len(chunk)
                        
                asyncio.run(consume_stream())
                elapsed = time.time() - start
                
                self.after(0, lambda: self._log_playground(
                    f"TTS Synthesis completed in {elapsed:.2f}s!\n"
                    f" - Received Chunks: {chunks_count}\n"
                    f" - Total Bytes: {total_bytes} bytes PCM audio"
                ))
            except Exception as e:
                self.after(0, lambda: self._log_playground(f"TTS Test Failed: {e}"))
                
        threading.Thread(target=task, daemon=True).start()

    def _run_vlm_test(self):
        # Open file dialog picker
        img_path = filedialog.askopenfilename(
            title="Select Test Surroundings Image",
            filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.webp")]
        )
        if not img_path:
            return
            
        self._log_playground(f"Running VLM analysis on selected image: '{os.path.basename(img_path)}'...")
        
        def task():
            try:
                # Encode picked image to base64
                import base64
                with open(img_path, "rb") as image_file:
                    encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                    
                sys.path.append(os.getcwd())
                from vlm_engine import VLMEngine
                vlm_eng = VLMEngine(vlm_enabled=True, model_id=self.config_data.get("vlm_model_id", "vikhyatk/moondream2"))
                
                start = time.time()
                description = vlm_eng.describe_frame(encoded_string)
                elapsed = time.time() - start
                
                self.after(0, lambda: self._log_playground(
                    f"VLM Surrounding Description ({elapsed:.2f}s):\n"
                    f"\"{description}\""
                ))
            except Exception as e:
                self.after(0, lambda: self._log_playground(f"VLM Test Failed: {e}"))
                
        threading.Thread(target=task, daemon=True).start()

    # ---------------- DATABASE EVENTSEARCH & TIMELINE METHODS ----------------

    def _on_search_change(self, event):
        self.search_query = self.event_search_entry.get().strip()
        self._refresh_events_list()

    def _refresh_chat_timeline(self):
        """Queries database turns and displays in chat logs bubbles view."""
        if not os.path.exists(self.db_path):
            return
            
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                # Get last 30 conversation speech and command events
                cursor.execute(
                    "SELECT type, payload, timestamp FROM events WHERE type IN ('speech', 'command') ORDER BY id DESC LIMIT 30"
                )
                rows = [dict(row) for row in cursor.fetchall()]
        except Exception:
            return
            
        if not rows:
            return
            
        rows.reverse() # Chronological order
        
        timeline_text = ""
        for row in rows:
            ev_type = row.get("type").upper()
            payload_str = row.get("payload", "{}")
            t_val = row.get("timestamp", 0)
            t_str = time.strftime('%H:%M:%S', time.localtime(t_val))
            
            try:
                payload = json.loads(payload_str)
                if ev_type == "SPEECH":
                    timeline_text += f"\n[{t_str}] USER:\n  \"{payload.get('transcript', '')}\"\n"
                elif ev_type == "COMMAND" and payload.get("text"):
                    timeline_text += f"\n[{t_str}] WAIFU ({payload.get('emotion', 'neutral')}):\n  \"{payload.get('text', '')}\"\n"
            except Exception:
                pass
                
        if timeline_text == self.last_timeline_text:
            return
        self.last_timeline_text = timeline_text
        
        self.chat_timeline_box.configure(state="normal")
        self.chat_timeline_box.delete("1.0", "end")
        self.chat_timeline_box.insert("1.0", timeline_text)
        self.chat_timeline_box.see("end")
        self.chat_timeline_box.configure(state="disabled")

    # ---------------- BASE FUNCTIONALITY ----------------

    def _check_initial_server_status(self):
        if self._is_port_active(8765):
            self.status_dot.configure(text_color=self.accent_green)
            self.status_label.configure(text="SERVER: RUNNING (PORT 8765)", text_color=self.accent_green)
            self.server_btn.configure(text="STOP SERVER", fg_color=self.accent_red, hover_color="#C01040")
        else:
            self.status_dot.configure(text_color=self.accent_red)
            self.status_label.configure(text="SERVER: STOPPED", text_color=self.text_dim)
            self.server_btn.configure(text="START SERVER", fg_color=self.accent_purple, hover_color="#6D1EBF")

    def _is_port_active(self, port):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.1)
        try:
            s.connect(("127.0.0.1", port))
            s.close()
            return True
        except Exception:
            return False

    def _set_filter(self, filter_name):
        self.selected_filter = filter_name
        self._refresh_events_list()

    def _toggle_server(self):
        if self.status_label.cget("text").startswith("SERVER: RUNNING"):
            # Stop server
            if self.server_loop:
                self._log_local_message("[System Monitor] Stopping backend server loop...")
                try:
                    import server
                    self.server_loop.call_soon_threadsafe(server.shutdown)
                except Exception as shutdown_e:
                    self._log_local_message(f"[System Monitor] Shutdown error: {shutdown_e}")
                if self.server_thread:
                    self.server_thread.join(timeout=3.0)
                self.server_loop = None
                self.server_thread = None
                self._log_local_message("[System Monitor] Backend server stopped.")
            else:
                # Fallback: kill port process
                try:
                    if sys.platform == "win32":
                        out = subprocess.check_output("netstat -ano | findstr :8765", shell=True).decode()
                        pids = set([line.strip().split()[-1] for line in out.splitlines() if line.strip()])
                        for pid in pids:
                            subprocess.call(f"taskkill /PID {pid} /F", shell=True)
                    self._log_local_message("[System Monitor] Port 8765 cleared via taskkill.")
                except Exception as e:
                    self._log_local_message(f"[System Monitor] Error killing port process: {e}")
            
            self.status_dot.configure(text_color=self.accent_red)
            self.status_label.configure(text="SERVER: STOPPED", text_color=self.text_dim)
            self.server_btn.configure(text="START SERVER", fg_color=self.accent_purple, hover_color="#6D1EBF")
        else:
            # Start server
            try:
                self._log_local_message("[System Monitor] Starting backend server thread...")
                import server
                import asyncio
                
                def run_loop():
                    self.server_loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(self.server_loop)
                    try:
                        self.server_loop.run_until_complete(server.main())
                    except Exception as loop_e:
                        self._log_local_message(f"[Server Thread Error] {loop_e}")
                    finally:
                        self.server_loop.close()
                
                self.server_thread = threading.Thread(target=run_loop, daemon=True)
                self.server_thread.start()
                
                time.sleep(1.5) # Allow port binding
                self._check_initial_server_status()
            except Exception as e:
                self._log_local_message(f"[System Monitor] Failed to start server thread: {e}")

    def _log_local_message(self, msg):
        self.console_scroll.configure(state="normal")
        self.console_scroll.insert("end", f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}")
        self.console_scroll.see("end")
        self.console_scroll.configure(state="disabled")

    def _clear_database(self):
        confirm = messagebox.askyesno(
            "Clear Database Confirmation",
            "Are you absolutely sure you want to delete all conversation logs, sessions, and long-term user memories/facts? This cannot be undone.",
            parent=self
        )
        if not confirm:
            return

        try:
            from db_manager import DBManager
            db = DBManager()
            db.delete_all_memories_and_facts()
            self._log_local_message("[Database] Cleared all databases and Chroma memories successfully.")
            self._refresh_events_list()
            self._refresh_memories_list()
            self._refresh_chat_timeline()
        except Exception as e:
            self._log_local_message(f"[Database] Error clearing database: {e}")

    def _refresh_memories_list(self):
        """Fetches all facts from database, applies keyword filter, and displays them."""
        try:
            from db_manager import DBManager
            db = DBManager()
            facts = db.get_all_facts()
            
            filter_text = self.fact_search_entry.get().strip().lower()
            
            text = ""
            if not facts:
                text = "No user facts recorded yet. Converse with your Waifu or add one manually above!"
            else:
                match_count = 0
                for f in facts:
                    fact_content = f['fact'].lower()
                    if filter_text and filter_text not in fact_content:
                        continue
                    text += f"ID: {f['id']} | Fact: \"{f['fact']}\"\nConfidence: {f['confidence']} | Session: {f['source_session_id']}\n---\n"
                    match_count += 1
                if filter_text and match_count == 0:
                    text = f"No facts matched filter: '{filter_text}'"
            
            if text == self.last_memories_text:
                return
            self.last_memories_text = text
            self.memory_textbox.configure(state="normal")
            self.memory_textbox.delete("1.0", "end")
            self.memory_textbox.insert("1.0", text)
            self.memory_textbox.configure(state="disabled")
        except Exception as e:
            pass

    def _add_memory_fact(self):
        fact = self.entry_add_fact.get().strip()
        if not fact:
            return
        try:
            from db_manager import DBManager
            db = DBManager()
            db.add_user_fact(fact, "monitor_manual")
            self.entry_add_fact.delete(0, "end")
            self._refresh_memories_list()
            self._log_local_message(f"[Memory Manager] Added fact: '{fact}'")
        except Exception as e:
            self._log_local_message(f"[Memory Manager] Error adding fact: {e}")

    def _delete_memory_fact(self):
        fact_id_str = self.entry_delete_fact.get().strip()
        if not fact_id_str:
            return
        try:
            fact_id = int(fact_id_str)
            from db_manager import DBManager
            db = DBManager()
            db.remove_user_fact(fact_id)
            self.entry_delete_fact.delete(0, "end")
            self._refresh_memories_list()
            self._log_local_message(f"[Memory Manager] Deleted fact ID {fact_id}")
        except ValueError:
            self._log_local_message(f"[Memory Manager] Invalid fact ID: {fact_id_str}")
        except Exception as e:
            self._log_local_message(f"[Memory Manager] Error deleting fact: {e}")

    def _refresh_events_list(self):
        """Fetches from SQLite, filters by search query and tag, and rebuilds the scrollable event list."""
        if not os.path.exists(self.db_path):
            for widget in self.events_scroll.winfo_children():
                widget.destroy()
            empty_lbl = ctk.CTkLabel(self.events_scroll, text="Database not created yet.", text_color=self.text_dim)
            empty_lbl.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
            self.last_event_ids = None
            return

        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query_str = "SELECT * FROM events"
                params = []
                where_clauses = []
                
                if self.selected_filter != "ALL":
                    where_clauses.append("UPPER(type) = ?")
                    params.append(self.selected_filter)
                    
                if self.search_query:
                    where_clauses.append("(type LIKE ? OR payload LIKE ?)")
                    like_val = f"%{self.search_query}%"
                    params.append(like_val)
                    params.append(like_val)
                    
                if where_clauses:
                    query_str += " WHERE " + " AND ".join(where_clauses)
                    
                query_str += " ORDER BY id DESC LIMIT 50"
                cursor.execute(query_str, params)
                rows = [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            for widget in self.events_scroll.winfo_children():
                widget.destroy()
            err_lbl = ctk.CTkLabel(self.events_scroll, text=f"Error querying DB: {e}", text_color=self.accent_red)
            err_lbl.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
            self.last_event_ids = None
            return

        # Check if list of events has actually changed
        current_event_ids = [row.get("id") for row in rows]
        if (getattr(self, "last_event_ids", None) == current_event_ids and
            getattr(self, "last_filter", None) == self.selected_filter and
            getattr(self, "last_search", None) == self.search_query):
            # Skip rebuild to prevent flickering since nothing changed
            return

        self.last_event_ids = current_event_ids
        self.last_filter = self.selected_filter
        self.last_search = self.search_query

        # Clear current child widgets in scroll frame
        for widget in self.events_scroll.winfo_children():
            widget.destroy()

        if not rows:
            empty_lbl = ctk.CTkLabel(self.events_scroll, text="No events matched filters.", text_color=self.text_dim)
            empty_lbl.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
            return

        # Populating events list
        for idx, row in enumerate(rows):
            ev_id = row.get("id")
            ev_type = row.get("type", "unknown").upper()
            ev_time_raw = row.get("timestamp", 0)
            payload_str = row.get("payload", "{}")
            
            # Format time
            ev_time = time.strftime('%H:%M:%S', time.localtime(ev_time_raw))
            
            # Extract short preview text depending on type
            preview = ""
            try:
                payload = json.loads(payload_str)
                if ev_type == "SPEECH":
                    preview = f"Transcript: \"{payload.get('transcript', '')}\""
                elif ev_type == "COMMAND":
                    preview = f"Text: \"{payload.get('text', '')}\" [{payload.get('emotion', 'neutral')}]"
                elif ev_type == "HEARTBEAT":
                    preview = f"User Present: {payload.get('user_present', False)} | Activity: {payload.get('activity', 'idle')}"
                else:
                    preview = payload_str[:40]
            except Exception:
                preview = payload_str[:40]

            # Colors for tags
            tag_color = self.accent_cyan
            if ev_type == "SPEECH":
                tag_color = self.accent_cyan
            elif ev_type == "COMMAND":
                tag_color = self.accent_purple
            elif ev_type == "HEARTBEAT":
                tag_color = "#E0AA3E"

            # Individual Event Item Box
            item_frame = ctk.CTkFrame(
                self.events_scroll, 
                fg_color="#121B3A" if idx % 2 == 0 else "#0A1024",
                corner_radius=4,
                cursor="hand2"
            )
            item_frame.grid(row=idx, column=0, padx=5, pady=2, sticky="ew")
            item_frame.grid_columnconfigure(2, weight=1)
            
            # Click binding to load details
            def make_click_handler(p=payload_str, t=ev_type, idx_id=ev_id):
                return lambda event: self._display_event_details(idx_id, t, p)

            item_frame.bind("<Button-1>", make_click_handler())

            # Time label
            time_lbl = ctk.CTkLabel(item_frame, text=ev_time, font=ctk.CTkFont(size=9), text_color="#6A718E")
            time_lbl.grid(row=0, column=0, padx=5, pady=6, sticky="w")
            time_lbl.bind("<Button-1>", make_click_handler())
            
            # Tag Label
            tag_lbl = ctk.CTkLabel(
                item_frame, 
                text=f"[{ev_type}]", 
                font=ctk.CTkFont(size=9, weight="bold"), 
                text_color=tag_color
            )
            tag_lbl.grid(row=0, column=1, padx=5, pady=6, sticky="w")
            tag_lbl.bind("<Button-1>", make_click_handler())
            
            # Preview label
            preview_lbl = ctk.CTkLabel(
                item_frame, 
                text=preview, 
                font=ctk.CTkFont(size=10), 
                text_color="#CBD2E8", 
                anchor="w"
            )
            preview_lbl.grid(row=0, column=2, padx=10, pady=6, sticky="ew")
            preview_lbl.bind("<Button-1>", make_click_handler())

    def _display_event_details(self, event_id, event_type, payload_str):
        self.detail_header.configure(text=f"EVENT #{event_id} [{event_type}] PAYLOAD")
        self.detail_textbox.configure(state="normal")
        self.detail_textbox.delete("1.0", "end")
        
        try:
            parsed = json.loads(payload_str)
            pretty = json.dumps(parsed, indent=2)
            self.detail_textbox.insert("1.0", pretty)
        except Exception:
            self.detail_textbox.insert("1.0", payload_str)
            
        self.detail_textbox.configure(state="disabled")

    def _tail_console_logs(self):
        if not os.path.exists(self.log_path):
            return
        
        try:
            with open(self.log_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
                log_text = "".join(lines[-80:])
                
            self.console_scroll.configure(state="normal")
            self.console_scroll.delete("1.0", "end")
            self.console_scroll.insert("1.0", log_text)
            self.console_scroll.see("end")
            self.console_scroll.configure(state="disabled")
        except Exception:
            pass

    def _refresh_scheduled_reminders(self):
        try:
            import server
            if hasattr(server, 'scheduler') and server.scheduler:
                tasks = server.scheduler.tasks
                text_lines = []
                now = time.time()
                for i, t in enumerate(tasks):
                    time_left = max(0.0, t['trigger_time'] - now)
                    text_lines.append(f"[{i+1}] In {int(time_left)}s: {t['message']}")
                
                content = "\n".join(text_lines) if text_lines else "No active reminders."
            else:
                content = "Scheduler not running."
        except Exception as e:
            content = f"Error reading tasks: {e}"
            
        self.reminders_viewer.configure(state="normal")
        self.reminders_viewer.delete("1.0", "end")
        self.reminders_viewer.insert("1.0", content)
        self.reminders_viewer.configure(state="disabled")

    def _get_phone_connection(self):
        try:
            out = subprocess.check_output("netstat -ano", shell=True).decode()
            for line in out.splitlines():
                if ":8765" in line and "ESTABLISHED" in line:
                    parts = line.strip().split()
                    if len(parts) >= 3:
                        remote_addr = parts[2]
                        ip = remote_addr.split(":")[0]
                        if ip != "127.0.0.1": 
                            return ip
        except Exception:
            pass
        return None

    def _check_llama_server(self):
        try:
            port = self.config_data.get("llm_port", 8080)
            url = f"http://localhost:{port}/v1/models"
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=0.2) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode())
                    models = data.get("data", [])
                    if models:
                        model_name = models[0].get("id", "Unknown")
                        if "/" in model_name:
                            model_name = model_name.split("/")[-1]
                        if "\\" in model_name:
                            model_name = model_name.split("\\")[-1]
                        return model_name
                    return "Online"
        except Exception:
            pass
        return None

    def _check_tts_status(self):
        port = 9880
        try:
            url = self.config_data.get("gpt_sovits_url", "http://127.0.0.1:9880/tts")
            parts = url.split(":")
            if len(parts) >= 3:
                port = int(parts[2].split("/")[0])
        except Exception:
            pass
        if self._is_port_active(port):
            return "GPT-SoVITS"
        return "Offline"

    def _check_vlm_status(self):
        try:
            import server
            if server.vlm:
                return server.vlm.status
        except Exception:
            pass
        return "disabled"

    def _check_sqlite_db_status(self):
        if not os.path.exists(self.db_path):
            return False
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = cursor.fetchall()
                return len(tables) > 0
        except Exception:
            return False

    def _check_chroma_db_status(self):
        return os.path.exists("chroma_db")

    def _get_last_session_id(self):
        if not os.path.exists(self.db_path):
            return "None"
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT session_id FROM events ORDER BY id DESC LIMIT 1")
                row = cursor.fetchone()
                if row and row[0]:
                    return row[0]
        except Exception:
            pass
        return "None"

    def _start_update_loop(self):
        def loop():
            mem_counter = 0
            while True:
                # 1. Query status metrics
                active = self._is_port_active(8765)
                phone_ip = self._get_phone_connection()
                llama_model = self._check_llama_server()
                tts_mode = self._check_tts_status()
                vlm_status = self._check_vlm_status()
                sqlite_active = self._check_sqlite_db_status()
                chroma_active = self._check_chroma_db_status()
                last_session = self._get_last_session_id()
                
                # Update UI
                try:
                    self.after(0, lambda: self._update_status_ui(
                        active, phone_ip, llama_model, tts_mode, vlm_status, 
                        sqlite_active, chroma_active, last_session
                    ))
                except Exception:
                    break
                
                # 2. Refresh database grid & chat timeline & scheduled reminders
                try:
                    self.after(0, self._refresh_events_list)
                    self.after(0, self._refresh_chat_timeline)
                    self.after(0, self._refresh_scheduled_reminders)
                except Exception:
                    break
                    
                # 3. Tail log files
                try:
                    self.after(0, self._tail_console_logs)
                except Exception:
                    break

                # 4. Refresh memories list periodically (every 5 seconds)
                mem_counter += 1
                if mem_counter >= 5:
                    mem_counter = 0
                    try:
                        self.after(0, self._refresh_memories_list)
                    except Exception:
                        break
                    
                time.sleep(1.0)
                
        t = threading.Thread(target=loop, daemon=True)
        t.start()

    def _update_status_ui(self, active, phone_ip, llama_model, tts_mode, vlm_status, sqlite_active, chroma_active, last_session):
        # Server Port Status
        if active:
            self.status_dot.configure(text_color=self.accent_green)
            self.status_label.configure(text="SERVER: RUNNING (PORT 8765)", text_color=self.accent_green)
            self.server_btn.configure(text="STOP SERVER", fg_color=self.accent_red, hover_color="#C01040")
        else:
            self.status_dot.configure(text_color=self.accent_red)
            self.status_label.configure(text="SERVER: STOPPED", text_color=self.text_dim)
            self.server_btn.configure(text="START SERVER", fg_color=self.accent_purple, hover_color="#6D1EBF")

        # Phone Link Status
        if phone_ip:
            self.phone_dot.configure(text_color=self.accent_green)
            self.phone_lbl.configure(text=f"PHONE: CONNECTED ({phone_ip})", text_color=self.accent_green)
        else:
            self.phone_dot.configure(text_color=self.accent_red)
            self.phone_lbl.configure(text="PHONE: DISCONNECTED", text_color=self.text_dim)

        # Llama Server Status
        if llama_model:
            self.llama_dot.configure(text_color=self.accent_green)
            self.llama_lbl.configure(text=f"LLAMA: ONLINE ({llama_model})", text_color=self.accent_green)
        else:
            self.llama_dot.configure(text_color=self.accent_red)
            self.llama_lbl.configure(text="LLAMA: OFFLINE", text_color=self.text_dim)

        # TTS Engine Status
        if tts_mode == "GPT-SoVITS":
            self.tts_dot.configure(text_color=self.accent_green)
            self.tts_lbl.configure(text="SOVITS: ONLINE (9880)", text_color=self.accent_green)
        else:
            self.tts_dot.configure(text_color=self.accent_red)
            self.tts_lbl.configure(text="SOVITS: OFFLINE", text_color=self.text_dim)

        # VLM Engine Status
        if vlm_status == "ready":
            self.vlm_dot.configure(text_color=self.accent_green)
            self.vlm_lbl.configure(text="VLM: READY", text_color=self.accent_green)
        elif vlm_status == "loading":
            self.vlm_dot.configure(text_color=self.accent_yellow)
            self.vlm_lbl.configure(text="VLM: LOADING...", text_color=self.accent_yellow)
        elif vlm_status == "failed":
            self.vlm_dot.configure(text_color=self.accent_red)
            self.vlm_lbl.configure(text="VLM: FAILED", text_color=self.accent_red)
        else:
            self.vlm_dot.configure(text_color=self.text_dim)
            self.vlm_lbl.configure(text="VLM: DISABLED", text_color=self.text_dim)

        # SQLite status
        if sqlite_active:
            self.db_dot.configure(text_color=self.accent_green)
            self.db_lbl.configure(text="SQLITE: ONLINE", text_color=self.accent_green)
        else:
            self.db_dot.configure(text_color=self.accent_red)
            self.db_lbl.configure(text="SQLITE: OFFLINE", text_color=self.text_dim)

        # Chroma status
        if chroma_active:
            self.chroma_dot.configure(text_color=self.accent_green)
            self.chroma_lbl.configure(text="CHROMA: ONLINE", text_color=self.accent_green)
        else:
            self.chroma_dot.configure(text_color=self.accent_red)
            self.chroma_lbl.configure(text="CHROMA: OFFLINE", text_color=self.text_dim)

        # Model / Session HUD labels
        if llama_model:
            self.model_lbl.configure(text=f"ACTIVE MODEL: {llama_model}")
        else:
            self.model_lbl.configure(text="ACTIVE MODEL: None")
            
        self.session_lbl.configure(text=f"ACTIVE SESSION: {last_session}")

    def destroy(self):
        if self.server_loop:
            try:
                import server
                self.server_loop.call_soon_threadsafe(server.shutdown)
            except Exception:
                pass
        super().destroy()

if __name__ == "__main__":
    app = WaifuLogPanel()
    app.mainloop()
