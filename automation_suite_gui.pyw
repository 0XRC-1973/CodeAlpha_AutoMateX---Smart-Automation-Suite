import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import re
import csv
import html
import json
import shutil
import hashlib
import threading
import urllib.request
from pathlib import Path
from datetime import datetime

try:
    from PIL import Image, ImageDraw, ImageOps, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "automatex_users.json"
AVATAR_DIR = BASE_DIR / "avatars"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class AutoMateXProApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("AutoMateX Pro — Python Task Automation Suite")
        self.root.geometry("1040x700")
        self.root.minsize(960, 640)
        self.root.configure(bg="#F8FAFC")

        AVATAR_DIR.mkdir(exist_ok=True)
        self.users_db = self._load_users()
        self.current_user: str | None = None
        self.active_view = "workspace"  # "workspace" | "profile"
        self.active_tab = "organizer"   # "organizer" | "emails" | "scraper"
        self._image_refs: list = []

        self._setup_styles()
        self._show_auth_screen()

    # ── Persistence Layer ────────────────────────────────────────────────
    def _load_users(self) -> dict:
        if DATA_FILE.exists():
            try:
                return json.loads(DATA_FILE.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                pass

        default_db = {
            "demo": {
                "password": hash_password("1234"),
                "full_name": "Alex Mercer",
                "email": "alex@automatex.io",
                "bio": "Python Automation Developer",
                "avatar_path": "",
                "files_organized": 0,
                "emails_extracted": 0,
                "pages_scraped": 0,
                "joined": datetime.now().strftime("%d %b %Y"),
            }
        }
        self._save_users(default_db)
        return default_db

    def _save_users(self, db: dict | None = None):
        target = db if db is not None else self.users_db
        DATA_FILE.write_text(json.dumps(target, indent=2), encoding="utf-8")

    @property
    def user_data(self) -> dict:
        return self.users_db[self.current_user]

    def _get_initials(self) -> str:
        parts = self.user_data["full_name"].split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return self.user_data["full_name"][:2].upper()

    # ── Circular Avatar Renderer (With EXIF Auto-Fix) ────────────────────
    def _create_avatar_widget(self, parent, size: int, bg_parent: str, clickable: bool = True):
        avatar_rel = self.user_data.get("avatar_path", "")
        avatar_file = (BASE_DIR / avatar_rel) if avatar_rel else None

        if PIL_AVAILABLE and avatar_file and avatar_file.is_file():
            try:
                with Image.open(avatar_file) as opened:
                    img = ImageOps.exif_transpose(opened).convert("RGBA")
                img = ImageOps.fit(img, (size, size), method=Image.Resampling.LANCZOS)

                mask_scale = 4
                big_mask = Image.new("L", (size * mask_scale, size * mask_scale), 0)
                draw = ImageDraw.Draw(big_mask)
                draw.ellipse((0, 0, size * mask_scale - 1, size * mask_scale - 1), fill=255)
                mask = big_mask.resize((size, size), resample=Image.Resampling.LANCZOS)

                circular = Image.new("RGBA", (size, size), (0, 0, 0, 0))
                circular.paste(img, (0, 0), mask=mask)

                ring_draw = ImageDraw.Draw(circular)
                ring_draw.ellipse((1, 1, size - 2, size - 2), outline="#2563EB", width=2)

                photo = ImageTk.PhotoImage(circular)
                self._image_refs.append(photo)

                lbl = tk.Label(
                    parent,
                    image=photo,
                    bg=bg_parent,
                    bd=0,
                    cursor="hand2" if clickable else "arrow",
                )
                if clickable:
                    lbl.bind("<Button-1>", lambda _: self._switch_view("profile"))
                return lbl
            except Exception:
                pass

        canvas = tk.Canvas(
            parent,
            width=size,
            height=size,
            bg=bg_parent,
            highlightthickness=0,
            cursor="hand2" if clickable else "arrow",
        )
        canvas.create_oval(2, 2, size - 2, size - 2, fill="#2563EB", outline="#1D4ED8", width=1)
        font_sz = max(9, int(size * 0.34))
        canvas.create_text(
            size // 2,
            size // 2,
            text=self._get_initials(),
            fill="#FFFFFF",
            font=("Segoe UI", font_sz, "bold"),
        )
        if clickable:
            canvas.bind("<Button-1>", lambda _: self._switch_view("profile"))
        return canvas

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Clean.Treeview",
            background="#FFFFFF",
            foreground="#0F172A",
            fieldbackground="#FFFFFF",
            rowheight=32,
            font=("Segoe UI", 9),
            borderwidth=0,
        )
        style.configure(
            "Clean.Treeview.Heading",
            background="#F1F5F9",
            foreground="#475569",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padding=(8, 7),
        )
        style.map(
            "Clean.Treeview",
            background=[("selected", "#EFF6FF")],
            foreground=[("selected", "#1D4ED8")],
        )

    def _clear_root(self):
        self._image_refs.clear()
        for widget in self.root.winfo_children():
            widget.destroy()

    # ═════════════════════════════════════════════════════════════════════
    # 1. MODERN SPLIT-SCREEN AUTH (LOGIN & SIGN UP)
    # ═════════════════════════════════════════════════════════════════════
    def _show_auth_screen(self, mode: str = "login"):
        self._clear_root()
        self.auth_mode = mode

        container = tk.Frame(self.root, bg="#F8FAFC")
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=5)
        container.columnconfigure(1, weight=6)
        container.rowconfigure(0, weight=1)

        # Left Brand Hero Panel
        left = tk.Frame(container, bg="#0F172A", padx=42, pady=48)
        left.grid(row=0, column=0, sticky="nsew")

        tk.Label(
            left, text="⚡ AutoMateX", font=("Segoe UI", 22, "bold"), bg="#0F172A", fg="#FFFFFF"
        ).pack(anchor="w")

        tk.Label(
            left,
            text="WORKFLOW AUTOMATION SUITE",
            font=("Segoe UI", 9, "bold"),
            bg="#0F172A",
            fg="#60A5FA",
        ).pack(anchor="w", pady=(2, 28))

        tk.Label(
            left,
            text="Automate boring\nfile & web tasks\nin one click.",
            font=("Segoe UI", 24, "bold"),
            bg="#0F172A",
            fg="#F8FAFC",
            justify="left",
        ).pack(anchor="w", pady=(0, 18))

        tk.Label(
            left,
            text="Organize messy JPG folders, extract regex email lists from documents, and scrape webpage titles with saved user profiles.",
            font=("Segoe UI", 10),
            bg="#0F172A",
            fg="#94A3B8",
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(0, 32))

        features = [
            "✓  Smart .JPG / .JPEG file organizer (os + shutil)",
            "✓  Regex email address extractor & CSV/TXT export",
            "✓  Multi-URL webpage <title> scraper",
            "✓  Personal user profile, photo avatar & saved stats",
        ]
        for feat in features:
            tk.Label(
                left, text=feat, font=("Segoe UI", 10), bg="#0F172A", fg="#CBD5E1"
            ).pack(anchor="w", pady=4)

        tk.Label(
            left,
            text="Demo Login  →  Username: demo  |  Pass: 1234",
            font=("Consolas", 9),
            bg="#1E293B",
            fg="#60A5FA",
            padx=12,
            pady=8,
        ).pack(side="bottom", anchor="w", fill="x")

        # Right Auth Card
        right = tk.Frame(container, bg="#F8FAFC")
        right.grid(row=0, column=1, sticky="nsew")

        card = tk.Frame(
            right, bg="#FFFFFF", highlightbackground="#E2E8F0", highlightthickness=1, padx=38, pady=34
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=410)

        heading = "Welcome back" if mode == "login" else "Create your account"
        sub = (
            "Sign in to launch your Python automation workspace."
            if mode == "login"
            else "Create an account to save your profile & stats."
        )

        tk.Label(card, text=heading, font=("Segoe UI", 18, "bold"), bg="#FFFFFF", fg="#0F172A").pack(anchor="w")
        tk.Label(card, text=sub, font=("Segoe UI", 10), bg="#FFFFFF", fg="#64748B").pack(
            anchor="w", pady=(2, 20)
        )

        self.auth_fullname_var = tk.StringVar()
        self.auth_email_var = tk.StringVar()
        self.auth_user_var = tk.StringVar(value="demo" if mode == "login" else "")
        self.auth_pass_var = tk.StringVar(value="1234" if mode == "login" else "")

        if mode == "signup":
            self._build_input(card, "Full Name", self.auth_fullname_var)
            self._build_input(card, "Email Address", self.auth_email_var)

        self._build_input(card, "Username", self.auth_user_var)

        tk.Label(card, text="Password", font=("Segoe UI", 9, "bold"), bg="#FFFFFF", fg="#334155").pack(
            anchor="w", pady=(6, 4)
        )
        pass_wrap = tk.Frame(card, bg="#FFFFFF", highlightbackground="#CBD5E1", highlightthickness=1)
        pass_wrap.pack(fill="x", pady=(0, 18))

        self.show_pass = False
        self.pass_entry = tk.Entry(
            pass_wrap,
            textvariable=self.auth_pass_var,
            show="•",
            font=("Segoe UI", 10),
            bg="#FFFFFF",
            fg="#0F172A",
            relief="flat",
        )
        self.pass_entry.pack(side="left", fill="x", expand=True, padx=10, pady=8)
        self.pass_entry.bind("<Return>", lambda _: self._handle_auth_submit())

        self.eye_btn = tk.Button(
            pass_wrap,
            text="Show",
            font=("Segoe UI", 8, "bold"),
            bg="#F1F5F9",
            fg="#475569",
            relief="flat",
            cursor="hand2",
            padx=8,
            command=self._toggle_password,
        )
        self.eye_btn.pack(side="right", padx=6, pady=4)

        btn_text = "Sign In  →" if mode == "login" else "Create Account  →"
        tk.Button(
            card,
            text=btn_text,
            font=("Segoe UI", 10, "bold"),
            bg="#2563EB",
            fg="#FFFFFF",
            activebackground="#1D4ED8",
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            pady=10,
            command=self._handle_auth_submit,
        ).pack(fill="x", pady=(0, 14))

        switch_row = tk.Frame(card, bg="#FFFFFF")
        switch_row.pack()
        prompt_txt = "New to AutoMateX?" if mode == "login" else "Already have an account?"
        link_txt = "Create an account" if mode == "login" else "Sign in instead"
        next_mode = "signup" if mode == "login" else "login"

        tk.Label(switch_row, text=prompt_txt, font=("Segoe UI", 9), bg="#FFFFFF", fg="#64748B").pack(side="left")
        tk.Button(
            switch_row,
            text=link_txt,
            font=("Segoe UI", 9, "bold"),
            bg="#FFFFFF",
            fg="#2563EB",
            activebackground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            command=lambda: self._show_auth_screen(next_mode),
        ).pack(side="left", padx=(4, 0))

    def _build_input(self, parent, label: str, var: tk.StringVar):
        tk.Label(parent, text=label, font=("Segoe UI", 9, "bold"), bg="#FFFFFF", fg="#334155").pack(
            anchor="w", pady=(6, 4)
        )
        entry = tk.Entry(
            parent,
            textvariable=var,
            font=("Segoe UI", 10),
            bg="#FFFFFF",
            fg="#0F172A",
            relief="solid",
            bd=0,
            highlightthickness=1,
            highlightbackground="#CBD5E1",
            highlightcolor="#2563EB",
        )
        entry.pack(fill="x", ipady=7, pady=(0, 6))

    def _toggle_password(self):
        self.show_pass = not self.show_pass
        self.pass_entry.config(show="" if self.show_pass else "•")
        self.eye_btn.config(text="Hide" if self.show_pass else "Show")

    def _handle_auth_submit(self):
        username = self.auth_user_var.get().strip().lower()
        password = self.auth_pass_var.get().strip()

        if not username or not password:
            messagebox.showwarning("Missing Fields", "Please enter both username and password.")
            return

        if self.auth_mode == "login":
            user = self.users_db.get(username)
            if not user or user["password"] != hash_password(password):
                messagebox.showerror("Login Failed", "Invalid username or password.")
                return
            self.current_user = username
            self.active_view = "workspace"
            self._build_main_shell()
        else:
            full_name = self.auth_fullname_var.get().strip() or username.title()
            email = self.auth_email_var.get().strip() or f"{username}@automatex.io"
            if username in self.users_db:
                messagebox.showwarning("Username Taken", "That username already exists. Try another one.")
                return
            if len(password) < 4:
                messagebox.showwarning("Weak Password", "Password must be at least 4 characters.")
                return

            self.users_db[username] = {
                "password": hash_password(password),
                "full_name": full_name,
                "email": email,
                "bio": "Python Automation Developer",
                "avatar_path": "",
                "files_organized": 0,
                "emails_extracted": 0,
                "pages_scraped": 0,
                "joined": datetime.now().strftime("%d %b %Y"),
            }
            self._save_users()
            self.current_user = username
            self.active_view = "workspace"
            self._build_main_shell()

    # ═════════════════════════════════════════════════════════════════════
    # 2. MAIN APP SHELL (TOP NAVBAR + WORKSPACE / PROFILE SWITCHER)
    # ═════════════════════════════════════════════════════════════════════
    def _build_main_shell(self):
        self._clear_root()

        navbar = tk.Frame(
            self.root, bg="#FFFFFF", height=66, highlightbackground="#E2E8F0", highlightthickness=1
        )
        navbar.pack(fill="x", side="top")
        navbar.pack_propagate(False)

        brand = tk.Frame(navbar, bg="#FFFFFF")
        brand.pack(side="left", padx=24)
        tk.Label(
            brand, text="⚡ AutoMateX", font=("Segoe UI", 15, "bold"), bg="#FFFFFF", fg="#0F172A"
        ).pack(side="left")

        # Navigation Pills (Automation Suite | My Profile)
        nav_tabs = tk.Frame(navbar, bg="#F1F5F9", padx=4, pady=4)
        nav_tabs.pack(side="left", padx=28)

        ws_bg = "#FFFFFF" if self.active_view == "workspace" else "#F1F5F9"
        ws_fg = "#0F172A" if self.active_view == "workspace" else "#64748B"
        tk.Button(
            nav_tabs,
            text="Automation Suite",
            font=("Segoe UI", 9, "bold"),
            bg=ws_bg,
            fg=ws_fg,
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=5,
            command=lambda: self._switch_view("workspace"),
        ).pack(side="left")

        prof_bg = "#FFFFFF" if self.active_view == "profile" else "#F1F5F9"
        prof_fg = "#0F172A" if self.active_view == "profile" else "#64748B"
        tk.Button(
            nav_tabs,
            text="My Profile",
            font=("Segoe UI", 9, "bold"),
            bg=prof_bg,
            fg=prof_fg,
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=5,
            command=lambda: self._switch_view("profile"),
        ).pack(side="left", padx=(4, 0))

        # Right Circular Avatar + Name + Logout
        right_controls = tk.Frame(navbar, bg="#FFFFFF")
        right_controls.pack(side="right", padx=24)

        avatar_widget = self._create_avatar_widget(right_controls, size=34, bg_parent="#FFFFFF", clickable=True)
        avatar_widget.pack(side="left")

        user_lbl = tk.Label(
            right_controls,
            text=f"  {self.user_data['full_name']}  ",
            font=("Segoe UI", 10, "bold"),
            bg="#FFFFFF",
            fg="#0F172A",
            cursor="hand2",
        )
        user_lbl.pack(side="left")
        user_lbl.bind("<Button-1>", lambda _: self._switch_view("profile"))

        tk.Button(
            right_controls,
            text="Logout",
            font=("Segoe UI", 9, "bold"),
            bg="#FEF2F2",
            fg="#DC2626",
            activebackground="#FEE2E2",
            activeforeground="#B91C1C",
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=5,
            command=self._logout,
        ).pack(side="left", padx=(8, 0))

        self.body = tk.Frame(self.root, bg="#F8FAFC")
        self.body.pack(fill="both", expand=True, padx=24, pady=16)

        if self.active_view == "workspace":
            self._render_automation_workspace()
        else:
            self._render_profile()

    def _switch_view(self, view: str):
        self.active_view = view
        self._build_main_shell()

    def _logout(self):
        if messagebox.askyesno("Logout", f"Sign out of {self.user_data['full_name']}'s account?"):
            self.current_user = None
            self._show_auth_screen("login")

    # ═════════════════════════════════════════════════════════════════════
    # 3. AUTOMATION WORKSPACE VIEW (3 MODULES + KPI + LOG)
    # ═════════════════════════════════════════════════════════════════════
    def _render_automation_workspace(self):
        kpi_row = tk.Frame(self.body, bg="#F8FAFC")
        kpi_row.pack(fill="x", pady=(0, 12))
        kpi_row.columnconfigure((0, 1, 2), weight=1, uniform="kpi")

        self.kpi_files_var = tk.StringVar(value=f"{self.user_data['files_organized']} Files")
        self.kpi_emails_var = tk.StringVar(value=f"{self.user_data['emails_extracted']} Emails")
        self.kpi_pages_var = tk.StringVar(value=f"{self.user_data['pages_scraped']} Pages")

        self._create_kpi_card(kpi_row, 0, "JPG FILES ORGANIZED", self.kpi_files_var, "#059669", (0, 8))
        self._create_kpi_card(kpi_row, 1, "EMAILS EXTRACTED", self.kpi_emails_var, "#2563EB", (8, 8))
        self._create_kpi_card(kpi_row, 2, "WEBPAGES SCRAPED", self.kpi_pages_var, "#7C3AED", (8, 0))

        # Segmented Module Tabs
        nav_bar = tk.Frame(self.body, bg="#E2E8F0", padx=4, pady=4)
        nav_bar.pack(fill="x", pady=(0, 12))

        self.tab_buttons: dict[str, tk.Button] = {}
        tabs = [
            ("organizer", "📁  1. JPG Image Organizer"),
            ("emails", "📧  2. Email Address Extractor"),
            ("scraper", "🌐  3. Webpage Title Scraper"),
        ]
        for key, label in tabs:
            btn = tk.Button(
                nav_bar,
                text=label,
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                cursor="hand2",
                pady=7,
                command=lambda k=key: self._switch_tab(k),
            )
            btn.pack(side="left", fill="x", expand=True, padx=2)
            self.tab_buttons[key] = btn

        self.workspace_card = tk.Frame(
            self.body, bg="#FFFFFF", highlightbackground="#E2E8F0", highlightthickness=1, padx=20, pady=14
        )
        self.workspace_card.pack(fill="both", expand=True, pady=(0, 10))

        # Live Activity Console Log
        log_card = tk.Frame(
            self.body, bg="#FFFFFF", highlightbackground="#E2E8F0", highlightthickness=1, padx=14, pady=8
        )
        log_card.pack(fill="x")

        log_top = tk.Frame(log_card, bg="#FFFFFF")
        log_top.pack(fill="x", pady=(0, 4))
        tk.Label(
            log_top, text="LIVE AUTOMATION LOG", font=("Segoe UI", 8, "bold"), bg="#FFFFFF", fg="#64748B"
        ).pack(side="left")

        tk.Button(
            log_top,
            text="Clear Log",
            font=("Segoe UI", 8, "bold"),
            bg="#F1F5F9",
            fg="#475569",
            relief="flat",
            cursor="hand2",
            padx=8,
            pady=2,
            command=self._clear_log,
        ).pack(side="right")

        self.log_text = tk.Text(
            log_card,
            height=4,
            font=("Consolas", 9),
            bg="#F8FAFC",
            fg="#1E293B",
            relief="flat",
            state="disabled",
            wrap="word",
        )
        self.log_text.pack(fill="x")

        self._switch_tab(self.active_tab)
        self._log(f"Signed in as {self.user_data['full_name']}. Ready to automate tasks.")

    def _create_kpi_card(self, parent, col: int, title: str, var: tk.StringVar, accent: str, pad: tuple):
        card = tk.Frame(
            parent, bg="#FFFFFF", highlightbackground="#E2E8F0", highlightthickness=1, padx=16, pady=10
        )
        card.grid(row=0, column=col, sticky="ew", padx=pad)
        tk.Label(card, text=title, font=("Segoe UI", 8, "bold"), bg="#FFFFFF", fg="#64748B").pack(anchor="w")
        tk.Label(card, textvariable=var, font=("Segoe UI", 16, "bold"), bg="#FFFFFF", fg=accent).pack(
            anchor="w", pady=(3, 0)
        )

    def _log(self, message: str):
        if not hasattr(self, "log_text") or not self.log_text.winfo_exists():
            return
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"[{ts}] {message}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")

    def _switch_tab(self, key: str):
        self.active_tab = key
        for k, btn in self.tab_buttons.items():
            if k == key:
                btn.config(bg="#FFFFFF", fg="#0F172A")
            else:
                btn.config(bg="#E2E8F0", fg="#64748B")

        for w in self.workspace_card.winfo_children():
            w.destroy()

        if key == "organizer":
            self._render_jpg_organizer()
        elif key == "emails":
            self._render_email_extractor()
        else:
            self._render_webpage_scraper()

    # ── MODULE 1: .JPG FILE ORGANIZER ────────────────────────────────────
    def _render_jpg_organizer(self):
        top = tk.Frame(self.workspace_card, bg="#FFFFFF")
        top.pack(fill="x", pady=(0, 8))

        tk.Label(
            top,
            text="Smart .JPG / .JPEG File Organizer",
            font=("Segoe UI", 13, "bold"),
            bg="#FFFFFF",
            fg="#0F172A",
        ).pack(side="left")

        tk.Button(
            top,
            text="✨ Create Sample Test Folder",
            font=("Segoe UI", 8, "bold"),
            bg="#EFF6FF",
            fg="#1D4ED8",
            activebackground="#DBEAFE",
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=5,
            command=self._create_sample_jpg_folder,
        ).pack(side="right")

        tk.Label(
            self.workspace_card,
            text="Automatically scans a messy source folder and moves all .jpg / .jpeg images into a clean destination folder using os & shutil.",
            font=("Segoe UI", 9),
            bg="#FFFFFF",
            fg="#64748B",
        ).pack(anchor="w", pady=(0, 12))

        self.src_dir_var = tk.StringVar()
        self.dst_dir_var = tk.StringVar()

        self._build_path_picker(
            self.workspace_card, "Source Folder (Messy Directory)", self.src_dir_var, self._browse_src_dir
        )
        self._build_path_picker(
            self.workspace_card,
            "Destination Folder (Where .JPG files will move)",
            self.dst_dir_var,
            self._browse_dst_dir,
        )

        btn_row = tk.Frame(self.workspace_card, bg="#FFFFFF")
        btn_row.pack(fill="x", pady=(12, 0))

        tk.Button(
            btn_row,
            text="🔍 Preview .JPG Files",
            font=("Segoe UI", 9, "bold"),
            bg="#F1F5F9",
            fg="#0F172A",
            activebackground="#E2E8F0",
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=8,
            command=self._preview_jpg_files,
        ).pack(side="left")

        tk.Button(
            btn_row,
            text="🚀 Move All .JPG Files Now",
            font=("Segoe UI", 10, "bold"),
            bg="#10B981",
            fg="#FFFFFF",
            activebackground="#059669",
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            padx=20,
            pady=8,
            command=self._move_jpg_files,
        ).pack(side="right")

    def _build_path_picker(self, parent, label: str, var: tk.StringVar, cmd):
        tk.Label(parent, text=label, font=("Segoe UI", 9, "bold"), bg="#FFFFFF", fg="#334155").pack(
            anchor="w", pady=(4, 3)
        )
        row = tk.Frame(parent, bg="#FFFFFF")
        row.pack(fill="x", pady=(0, 6))

        entry = tk.Entry(
            row,
            textvariable=var,
            font=("Segoe UI", 10),
            bg="#F8FAFC",
            fg="#0F172A",
            relief="solid",
            bd=0,
            highlightthickness=1,
            highlightbackground="#CBD5E1",
        )
        entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))

        tk.Button(
            row,
            text="Browse...",
            font=("Segoe UI", 9, "bold"),
            bg="#0F172A",
            fg="#FFFFFF",
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=6,
            command=cmd,
        ).pack(side="right")

    def _browse_src_dir(self):
        folder = filedialog.askdirectory(title="Select Source Folder")
        if folder:
            self.src_dir_var.set(folder)
            if not self.dst_dir_var.get():
                self.dst_dir_var.set(str(Path(folder) / "Organized_JPGs"))

    def _browse_dst_dir(self):
        folder = filedialog.askdirectory(title="Select Destination Folder")
        if folder:
            self.dst_dir_var.set(folder)

    def _create_sample_jpg_folder(self):
        base = BASE_DIR / "Sample_Messy_Folder"
        base.mkdir(exist_ok=True)
        sample_files = [
            "vacation_goa.jpg",
            "college_fest_2026.jpeg",
            "profile_banner.JPG",
            "notes_summary.txt",
            "budget_sheet.csv",
        ]
        for name in sample_files:
            (base / name).write_text(f"Dummy sample content for {name}", encoding="utf-8")

        self.src_dir_var.set(str(base))
        self.dst_dir_var.set(str(base / "Organized_JPGs"))
        self._log(f"Created sample folder at '{base}' with 3 .jpg/.jpeg and 2 non-image files.")
        messagebox.showinfo(
            "Sample Folder Ready",
            f"Created test folder:\n{base}\n\nClick 'Move All .JPG Files Now' to test automation!",
        )

    def _preview_jpg_files(self):
        src = self.src_dir_var.get().strip()
        if not src or not os.path.isdir(src):
            messagebox.showwarning("Invalid Folder", "Please select a valid Source Folder first.")
            return

        jpgs = [
            f
            for f in os.listdir(src)
            if os.path.isfile(os.path.join(src, f)) and f.lower().endswith((".jpg", ".jpeg"))
        ]
        self._log(f"Preview scan in '{src}': Found {len(jpgs)} .jpg/.jpeg file(s).")
        if jpgs:
            messagebox.showinfo("Preview Results", f"Found {len(jpgs)} JPG file(s):\n\n• " + "\n• ".join(jpgs))
        else:
            messagebox.showinfo("Preview Results", "No .jpg or .jpeg files found in the selected folder.")

    def _move_jpg_files(self):
        src = self.src_dir_var.get().strip()
        dst = self.dst_dir_var.get().strip()

        if not src or not os.path.isdir(src):
            messagebox.showwarning("Invalid Source", "Please choose a valid Source Folder.")
            return
        if not dst:
            messagebox.showwarning("Missing Destination", "Please specify a Destination Folder.")
            return
        if os.path.abspath(src) == os.path.abspath(dst):
            messagebox.showwarning("Same Folder", "Source and Destination folders cannot be identical.")
            return

        os.makedirs(dst, exist_ok=True)
        moved = 0

        for filename in os.listdir(src):
            src_file = os.path.join(src, filename)
            if os.path.isfile(src_file) and filename.lower().endswith((".jpg", ".jpeg")):
                target_file = os.path.join(dst, filename)
                if os.path.exists(target_file):
                    stem, ext = os.path.splitext(filename)
                    counter = 1
                    while os.path.exists(os.path.join(dst, f"{stem}_{counter}{ext}")):
                        counter += 1
                    target_file = os.path.join(dst, f"{stem}_{counter}{ext}")

                shutil.move(src_file, target_file)
                moved += 1
                self._log(f"Moved: {filename}  →  {os.path.basename(target_file)}")

        self.user_data["files_organized"] += moved
        self._save_users()
        self.kpi_files_var.set(f"{self.user_data['files_organized']} Files")

        if moved > 0:
            messagebox.showinfo("Automation Complete", f"Successfully moved {moved} .JPG file(s) to:\n{dst}")
        else:
            messagebox.showinfo("Nothing to Move", "No .jpg / .jpeg files were found in the source folder.")

    # ── MODULE 2: EMAIL ADDRESS EXTRACTOR ────────────────────────────────
    def _render_email_extractor(self):
        self.extracted_emails: list[str] = []

        top = tk.Frame(self.workspace_card, bg="#FFFFFF")
        top.pack(fill="x", pady=(0, 6))

        tk.Label(
            top,
            text="Regex Email Address Extractor",
            font=("Segoe UI", 13, "bold"),
            bg="#FFFFFF",
            fg="#0F172A",
        ).pack(side="left")

        btn_group = tk.Frame(top, bg="#FFFFFF")
        btn_group.pack(side="right")

        tk.Button(
            btn_group,
            text="Load Sample Text",
            font=("Segoe UI", 8, "bold"),
            bg="#EFF6FF",
            fg="#1D4ED8",
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=5,
            command=self._load_sample_email_text,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            btn_group,
            text="📂 Load .TXT File",
            font=("Segoe UI", 8, "bold"),
            bg="#0F172A",
            fg="#FFFFFF",
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=5,
            command=self._load_txt_for_emails,
        ).pack(side="left")

        split = tk.Frame(self.workspace_card, bg="#FFFFFF")
        split.pack(fill="both", expand=True, pady=(4, 0))
        split.columnconfigure(0, weight=3)
        split.columnconfigure(1, weight=2)
        split.rowconfigure(0, weight=1)

        left = tk.Frame(split, bg="#FFFFFF")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        tk.Label(
            left, text="Raw Text / Document Content", font=("Segoe UI", 9, "bold"), bg="#FFFFFF", fg="#475569"
        ).pack(anchor="w", pady=(0, 4))

        self.raw_email_text = tk.Text(
            left,
            font=("Consolas", 9),
            bg="#F8FAFC",
            fg="#0F172A",
            relief="solid",
            bd=1,
            highlightthickness=0,
            wrap="word",
        )
        self.raw_email_text.pack(fill="both", expand=True)

        tk.Button(
            left,
            text="⚡ Extract Unique Emails",
            font=("Segoe UI", 9, "bold"),
            bg="#2563EB",
            fg="#FFFFFF",
            activebackground="#1D4ED8",
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            pady=7,
            command=self._run_email_extraction,
        ).pack(fill="x", pady=(6, 0))

        right = tk.Frame(split, bg="#FFFFFF")
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        tk.Label(
            right, text="Extracted Email IDs", font=("Segoe UI", 9, "bold"), bg="#FFFFFF", fg="#475569"
        ).pack(anchor="w", pady=(0, 4))

        self.email_listbox = tk.Listbox(
            right,
            font=("Consolas", 9),
            bg="#F8FAFC",
            fg="#059669",
            relief="solid",
            bd=1,
            selectbackground="#DBEAFE",
            selectforeground="#1E3A8A",
        )
        self.email_listbox.pack(fill="both", expand=True)

        save_row = tk.Frame(right, bg="#FFFFFF")
        save_row.pack(fill="x", pady=(6, 0))

        tk.Button(
            save_row,
            text="Save .TXT",
            font=("Segoe UI", 9, "bold"),
            bg="#10B981",
            fg="#FFFFFF",
            relief="flat",
            cursor="hand2",
            pady=7,
            command=lambda: self._save_extracted_emails("txt"),
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        tk.Button(
            save_row,
            text="Save .CSV",
            font=("Segoe UI", 9, "bold"),
            bg="#0F172A",
            fg="#FFFFFF",
            relief="flat",
            cursor="hand2",
            pady=7,
            command=lambda: self._save_extracted_emails("csv"),
        ).pack(side="right", fill="x", expand=True, padx=(4, 0))

    def _load_sample_email_text(self):
        sample = (
            "Internship Coordinator: services@codealpha.tech\n"
            "Backup Support: services.codealpha@gmail.com\n"
            "HR Lead: hr.team@techcorp.in | Candidate: rimish.dev@outlook.com\n"
            "Duplicate entry check: services@codealpha.tech\n"
            "Invalid noise: user@@domain..com, hello@world"
        )
        self.raw_email_text.delete("1.0", "end")
        self.raw_email_text.insert("1.0", sample)
        self._log("Loaded sample text into Email Extractor.")

    def _load_txt_for_emails(self):
        path = filedialog.askopenfilename(
            title="Select Text File",
            filetypes=[("Text & Log Files", "*.txt *.log *.csv *.md"), ("All Files", "*.*")],
        )
        if not path:
            return
        try:
            content = Path(path).read_text(encoding="utf-8", errors="ignore")
            self.raw_email_text.delete("1.0", "end")
            self.raw_email_text.insert("1.0", content)
            self._log(f"Loaded file '{os.path.basename(path)}' ({len(content)} chars).")
        except OSError as exc:
            messagebox.showerror("Read Error", f"Could not open file:\n{exc}")

    def _run_email_extraction(self):
        text = self.raw_email_text.get("1.0", "end")
        pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
        found = re.findall(pattern, text)

        seen = set()
        unique_emails = []
        for email in found:
            low = email.lower()
            if low not in seen:
                seen.add(low)
                unique_emails.append(email)

        self.extracted_emails = unique_emails
        self.email_listbox.delete(0, "end")
        for em in unique_emails:
            self.email_listbox.insert("end", em)

        self.user_data["emails_extracted"] += len(unique_emails)
        self._save_users()
        self.kpi_emails_var.set(f"{self.user_data['emails_extracted']} Emails")
        self._log(f"Regex scan extracted {len(unique_emails)} unique email address(es).")

        if not unique_emails:
            messagebox.showinfo("No Emails Found", "No valid email addresses matched in the text.")

    def _save_extracted_emails(self, fmt: str):
        if not self.extracted_emails:
            messagebox.showwarning("Nothing to Save", "Extract emails first before saving.")
            return

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            defaultextension=f".{fmt}",
            initialfile=f"{self.current_user}_emails_{ts}.{fmt}",
            filetypes=[(f"{fmt.upper()} Files", f"*.{fmt}")],
        )
        if not path:
            return

        if fmt == "csv":
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["S.No", "Extracted Email Address"])
                for idx, em in enumerate(self.extracted_emails, start=1):
                    writer.writerow([idx, em])
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(self.extracted_emails) + "\n")

        self._log(f"Saved {len(self.extracted_emails)} emails to '{os.path.basename(path)}'.")
        messagebox.showinfo("Export Complete", f"Saved {len(self.extracted_emails)} email(s) to:\n{path}")

    # ── MODULE 3: WEBPAGE TITLE SCRAPER ──────────────────────────────────
    def _render_webpage_scraper(self):
        self.scraped_results: list[tuple[str, str, str]] = []

        tk.Label(
            self.workspace_card,
            text="Webpage Title Scraper",
            font=("Segoe UI", 13, "bold"),
            bg="#FFFFFF",
            fg="#0F172A",
        ).pack(anchor="w")

        tk.Label(
            self.workspace_card,
            text="Fetches live HTML headers from any URL (or multiple comma-separated URLs) and extracts the webpage <title>.",
            font=("Segoe UI", 9),
            bg="#FFFFFF",
            fg="#64748B",
        ).pack(anchor="w", pady=(2, 8))

        input_row = tk.Frame(self.workspace_card, bg="#FFFFFF")
        input_row.pack(fill="x", pady=(0, 10))

        self.url_var = tk.StringVar(value="https://www.codealpha.tech, https://www.python.org")
        url_entry = tk.Entry(
            input_row,
            textvariable=self.url_var,
            font=("Segoe UI", 10),
            bg="#F8FAFC",
            fg="#0F172A",
            relief="solid",
            bd=0,
            highlightthickness=1,
            highlightbackground="#CBD5E1",
        )
        url_entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 10))
        url_entry.bind("<Return>", lambda _: self._start_scrape_thread())

        self.scrape_btn = tk.Button(
            input_row,
            text="🌐 Fetch & Scrape Title",
            font=("Segoe UI", 9, "bold"),
            bg="#7C3AED",
            fg="#FFFFFF",
            activebackground="#6D28D9",
            activeforeground="#FFFFFF",
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=8,
            command=self._start_scrape_thread,
        )
        self.scrape_btn.pack(side="right")

        tbl_wrap = tk.Frame(
            self.workspace_card, bg="#FFFFFF", highlightbackground="#E2E8F0", highlightthickness=1
        )
        tbl_wrap.pack(fill="both", expand=True)

        cols = ("url", "title", "status")
        self.scrape_tree = ttk.Treeview(tbl_wrap, columns=cols, show="headings", style="Clean.Treeview")
        self.scrape_tree.heading("url", text="WEBPAGE URL")
        self.scrape_tree.heading("title", text="EXTRACTED <TITLE>")
        self.scrape_tree.heading("status", text="STATUS")

        self.scrape_tree.column("url", width=260, anchor="w")
        self.scrape_tree.column("title", width=420, anchor="w")
        self.scrape_tree.column("status", width=110, anchor="center")

        sb = ttk.Scrollbar(tbl_wrap, orient="vertical", command=self.scrape_tree.yview)
        self.scrape_tree.configure(yscrollcommand=sb.set)
        self.scrape_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        bottom = tk.Frame(self.workspace_card, bg="#FFFFFF")
        bottom.pack(fill="x", pady=(8, 0))

        tk.Button(
            bottom,
            text="💾 Save Scraped Titles (.TXT)",
            font=("Segoe UI", 9, "bold"),
            bg="#0F172A",
            fg="#FFFFFF",
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=7,
            command=self._save_scraped_titles,
        ).pack(side="right")

    def _start_scrape_thread(self):
        raw = self.url_var.get().strip()
        if not raw:
            messagebox.showwarning("Empty URL", "Enter at least one webpage URL.")
            return

        urls = [u.strip() for u in raw.split(",") if u.strip()]
        self.scrape_btn.config(state="disabled", text="Scraping...")
        threading.Thread(target=self._scrape_worker, args=(urls,), daemon=True).start()

    def _scrape_worker(self, urls: list[str]):
        for url in urls:
            normalized = url if url.startswith(("http://", "https://")) else f"https://{url}"
            try:
                req = urllib.request.Request(
                    normalized,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AutoMateX/1.0"},
                )
                with urllib.request.urlopen(req, timeout=8) as resp:
                    raw_html = resp.read().decode("utf-8", errors="ignore")

                match = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.IGNORECASE | re.DOTALL)
                if match:
                    clean_title = " ".join(html.unescape(match.group(1)).split())
                    status = "Success"
                else:
                    clean_title = "(No <title> tag found)"
                    status = "No Title"
            except Exception as exc:
                clean_title = f"Error: {exc}"
                status = "Failed"

            self.root.after(0, self._append_scrape_row, normalized, clean_title, status)

        self.root.after(0, lambda: self.scrape_btn.config(state="normal", text="🌐 Fetch & Scrape Title"))

    def _append_scrape_row(self, url: str, title: str, status: str):
        self.scraped_results.append((url, title, status))
        self.scrape_tree.insert("", "end", values=(url, title, status))
        if status == "Success":
            self.user_data["pages_scraped"] += 1
            self._save_users()
            self.kpi_pages_var.set(f"{self.user_data['pages_scraped']} Pages")
        self._log(f"Scraped [{status}] {url} → {title[:60]}")

    def _save_scraped_titles(self):
        if not self.scraped_results:
            messagebox.showwarning("No Data", "Scrape at least one webpage before saving.")
            return

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=f"{self.current_user}_scraped_titles_{ts}.txt",
            filetypes=[("Text Files", "*.txt")],
        )
        if not path:
            return

        with open(path, "w", encoding="utf-8") as f:
            f.write("===================================================\n")
            f.write("       AUTOMATEX PRO — WEBPAGE TITLE REPORT        \n")
            f.write(f"  Operator : {self.user_data['full_name']} (@{self.current_user})\n")
            f.write(f"  Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}\n")
            f.write("===================================================\n\n")
            for url, title, status in self.scraped_results:
                f.write(f"URL    : {url}\n")
                f.write(f"TITLE  : {title}\n")
                f.write(f"STATUS : {status}\n")
                f.write("-" * 51 + "\n")

        self._log(f"Exported {len(self.scraped_results)} scraped record(s) to '{os.path.basename(path)}'.")
        messagebox.showinfo("Saved", f"Scraped webpage titles saved to:\n{path}")

    # ═════════════════════════════════════════════════════════════════════
    # 4. MODERN USER PROFILE & CIRCULAR PHOTO AVATAR VIEW
    # ═════════════════════════════════════════════════════════════════════
    def _render_profile(self):
        wrap = tk.Frame(self.body, bg="#F8FAFC")
        wrap.pack(fill="both", expand=True)
        wrap.columnconfigure(0, weight=2)
        wrap.columnconfigure(1, weight=3)
        wrap.rowconfigure(0, weight=1)

        # Left Profile Identity Card
        id_card = tk.Frame(
            wrap, bg="#FFFFFF", highlightbackground="#E2E8F0", highlightthickness=1, padx=28, pady=22
        )
        id_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        avatar_big = self._create_avatar_widget(id_card, size=104, bg_parent="#FFFFFF", clickable=False)
        avatar_big.pack(pady=(4, 10))

        # Upload / Rotate / Remove Photo Buttons
        photo_btns = tk.Frame(id_card, bg="#FFFFFF")
        photo_btns.pack(pady=(0, 12))

        tk.Button(
            photo_btns,
            text="📷 Upload Photo",
            font=("Segoe UI", 8, "bold"),
            bg="#EFF6FF",
            fg="#1D4ED8",
            activebackground="#DBEAFE",
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=4,
            command=self._upload_avatar,
        ).pack(side="left")

        if self.user_data.get("avatar_path"):
            tk.Button(
                photo_btns,
                text="↻ Rotate",
                font=("Segoe UI", 8, "bold"),
                bg="#F1F5F9",
                fg="#334155",
                activebackground="#E2E8F0",
                relief="flat",
                cursor="hand2",
                padx=8,
                pady=4,
                command=self._rotate_avatar,
            ).pack(side="left", padx=(6, 0))

            tk.Button(
                photo_btns,
                text="Remove",
                font=("Segoe UI", 8, "bold"),
                bg="#FEF2F2",
                fg="#DC2626",
                activebackground="#FEE2E2",
                relief="flat",
                cursor="hand2",
                padx=8,
                pady=4,
                command=self._remove_avatar,
            ).pack(side="left", padx=(6, 0))

        tk.Label(
            id_card,
            text=self.user_data["full_name"],
            font=("Segoe UI", 16, "bold"),
            bg="#FFFFFF",
            fg="#0F172A",
        ).pack()

        tk.Label(
            id_card,
            text=f"@{self.current_user}  •  {self.user_data['email']}",
            font=("Segoe UI", 9),
            bg="#FFFFFF",
            fg="#64748B",
        ).pack(pady=(2, 8))

        tk.Label(
            id_card,
            text=self.user_data["bio"],
            font=("Segoe UI", 9, "bold"),
            bg="#EFF6FF",
            fg="#1D4ED8",
            padx=12,
            pady=5,
        ).pack(pady=(0, 14))

        tk.Frame(id_card, bg="#E2E8F0", height=1).pack(fill="x", pady=8)

        stats = [
            ("Member Since", self.user_data["joined"]),
            ("JPGs Organized", f"{self.user_data['files_organized']} Files"),
            ("Emails Extracted", f"{self.user_data['emails_extracted']} Emails"),
            ("Webpages Scraped", f"{self.user_data['pages_scraped']} Pages"),
        ]
        for lbl, val in stats:
            row = tk.Frame(id_card, bg="#FFFFFF")
            row.pack(fill="x", pady=4)
            tk.Label(row, text=lbl, font=("Segoe UI", 9), bg="#FFFFFF", fg="#64748B").pack(side="left")
            tk.Label(row, text=val, font=("Segoe UI", 9, "bold"), bg="#FFFFFF", fg="#0F172A").pack(
                side="right"
            )

        # Right Edit Profile Card
        edit_card = tk.Frame(
            wrap, bg="#FFFFFF", highlightbackground="#E2E8F0", highlightthickness=1, padx=28, pady=24
        )
        edit_card.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        tk.Label(
            edit_card,
            text="Profile & Account Settings",
            font=("Segoe UI", 14, "bold"),
            bg="#FFFFFF",
            fg="#0F172A",
        ).pack(anchor="w", pady=(0, 14))

        self.prof_name_var = tk.StringVar(value=self.user_data["full_name"])
        self.prof_email_var = tk.StringVar(value=self.user_data["email"])
        self.prof_bio_var = tk.StringVar(value=self.user_data["bio"])

        self._build_input(edit_card, "Display Name", self.prof_name_var)
        self._build_input(edit_card, "Email Address", self.prof_email_var)
        self._build_input(edit_card, "Role / Bio Tag", self.prof_bio_var)

        tk.Button(
            edit_card,
            text="Save Profile Changes",
            font=("Segoe UI", 10, "bold"),
            bg="#0F172A",
            fg="#FFFFFF",
            relief="flat",
            cursor="hand2",
            pady=9,
            command=self._save_profile_updates,
        ).pack(fill="x", pady=(12, 20))

        tk.Frame(edit_card, bg="#E2E8F0", height=1).pack(fill="x", pady=(0, 14))

        tk.Label(
            edit_card,
            text="Automation Lifetime Stats",
            font=("Segoe UI", 10, "bold"),
            bg="#FFFFFF",
            fg="#0F172A",
        ).pack(anchor="w", pady=(0, 6))

        tk.Button(
            edit_card,
            text="Reset Automation Counters to Zero",
            font=("Segoe UI", 9, "bold"),
            bg="#FEF2F2",
            fg="#DC2626",
            activebackground="#FEE2E2",
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=8,
            command=self._reset_stats,
        ).pack(anchor="w")

    def _upload_avatar(self):
        if not PIL_AVAILABLE:
            messagebox.showwarning(
                "Pillow Required",
                "Run 'pip install pillow' in your terminal to enable profile picture cropping.",
            )
            return

        file_path = filedialog.askopenfilename(
            title="Choose Profile Picture",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.webp *.bmp")],
        )
        if not file_path:
            return

        try:
            with Image.open(file_path) as raw_img:
                src = ImageOps.exif_transpose(raw_img).convert("RGBA")

            src = ImageOps.fit(src, (256, 256), method=Image.Resampling.LANCZOS)
            dest_rel = f"avatars/{self.current_user}_avatar.png"
            src.save(BASE_DIR / dest_rel, format="PNG")

            self.user_data["avatar_path"] = dest_rel
            self._save_users()
            self._build_main_shell()
        except Exception as exc:
            messagebox.showerror("Upload Failed", f"Could not load image:\n{exc}")

    def _rotate_avatar(self):
        rel = self.user_data.get("avatar_path", "")
        if not (PIL_AVAILABLE and rel):
            return
        avatar_file = BASE_DIR / rel
        if not avatar_file.is_file():
            return
        try:
            with Image.open(avatar_file) as img:
                rotated = img.rotate(-90, expand=True)
            rotated.save(avatar_file, format="PNG")
            self._build_main_shell()
        except Exception as exc:
            messagebox.showerror("Rotate Failed", f"Could not rotate image:\n{exc}")

    def _remove_avatar(self):
        rel = self.user_data.get("avatar_path", "")
        if rel:
            old_file = BASE_DIR / rel
            if old_file.exists():
                try:
                    old_file.unlink()
                except OSError:
                    pass
        self.user_data["avatar_path"] = ""
        self._save_users()
        self._build_main_shell()

    def _save_profile_updates(self):
        self.user_data["full_name"] = self.prof_name_var.get().strip() or self.user_data["full_name"]
        self.user_data["email"] = self.prof_email_var.get().strip() or self.user_data["email"]
        self.user_data["bio"] = self.prof_bio_var.get().strip() or self.user_data["bio"]
        self._save_users()
        messagebox.showinfo("Profile Updated", "Your profile details have been saved.")
        self._build_main_shell()

    def _reset_stats(self):
        if messagebox.askyesno("Reset Stats", "Reset your lifetime automation counters to 0?"):
            self.user_data["files_organized"] = 0
            self.user_data["emails_extracted"] = 0
            self.user_data["pages_scraped"] = 0
            self._save_users()
            self._build_main_shell()


if __name__ == "__main__":
    root = tk.Tk()
    AutoMateXProApp(root)
    root.mainloop()