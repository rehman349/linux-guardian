import os
import sys
import re
import time
import queue
import ctypes
import threading
import subprocess

try:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog, scrolledtext
except ImportError:
    tk_usr = os.path.expanduser("~/.local/tk_lib")
    lib_dir = os.path.join(tk_usr, "usr/lib/x86_64-linux-gnu")
    if os.path.exists(lib_dir):
        try:
            ctypes.CDLL(os.path.join(lib_dir, "libXss.so.1"))
            ctypes.CDLL(os.path.join(lib_dir, "libtk8.6.so"))
        except Exception:
            pass
    py_lib = os.path.join(tk_usr, "usr/lib/python3.14")
    py_dyn = os.path.join(tk_usr, "usr/lib/python3.14/lib-dynload")
    if os.path.exists(py_lib):
        sys.path.insert(0, py_lib)
    if os.path.exists(py_dyn):
        sys.path.insert(0, py_dyn)
    tk_share = os.path.join(tk_usr, "usr/share/tcltk/tk8.6")
    if os.path.exists(tk_share):
        os.environ.setdefault("TK_LIBRARY", tk_share)
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog, scrolledtext

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BASH_SCRIPT = os.path.join(BASE_DIR, "linux_guardian.sh")
CONFIG_DIR = os.path.join(BASE_DIR, "config")
CONFIG_FILE = os.path.join(CONFIG_DIR, "linux_guardian.conf")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOGS_DIR, "linux_guardian.log")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
DEFAULT_BACKUP_DIR = os.path.join(BASE_DIR, "backups")
DEFAULT_PROTECTED_DIR = os.path.join(BASE_DIR, "test_data")

def log_app_activity(message):
    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{timestamp} - {message}\n")
    except Exception:
        pass

def clean_ansi(text):
    return re.sub(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])", "", text)

def run_bash_cmd(inputs=""):
    try:
        proc = subprocess.run(
            ["bash", BASH_SCRIPT],
            input=inputs,
            capture_output=True,
            text=True,
            cwd=BASE_DIR
        )
        return clean_ansi(proc.stdout)
    except Exception as e:
        return str(e)

def run_bash_auto_backup():
    try:
        proc = subprocess.run(
            ["bash", BASH_SCRIPT, "--auto-backup"],
            capture_output=True,
            text=True,
            cwd=BASE_DIR
        )
        return proc.returncode == 0
    except Exception:
        return False

def load_config():
    config = {
        "BACKUP_DIR": DEFAULT_BACKUP_DIR,
        "PROTECTED_DIR": DEFAULT_PROTECTED_DIR,
        "AUTO_BACKUP_ENABLED": "false",
        "BACKUP_INTERVAL": "30",
        "LAST_BACKUP": "Never"
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip("\"'")
                    if key in config:
                        config[key] = val
        except Exception:
            pass
    return config

class LinuxGuardianApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Linux Guardian - System Health & File Protection")
        self.root.geometry("1020x700")
        self.root.minsize(920, 620)

        self.queue = queue.Queue()
        self.process_queue()

        self.setup_styles()

        # Live File Editor state
        self.editor_file_path = None
        self.editor_auto_save_timer = None
        self.editor_is_dirty = False
        self.editor_is_loading = False
        self.editor_last_saved = None

        self.create_layout()

        self.current_page = None
        self.pages = {}
        self.recovery_backups_list = []
        self.report_files = []
        self.all_log_lines = []

        self.init_pages()
        self.show_page("dashboard")

        self.root.protocol("WM_DELETE_WINDOW", self.confirm_exit)

    def process_queue(self):
        try:
            while True:
                callback = self.queue.get_nowait()
                callback()
        except queue.Empty:
            pass
        self.root.after(50, self.process_queue)

    def dispatch(self, callback):
        self.queue.put(callback)

    def setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.bg_main = "#f8fafc"
        self.bg_sidebar = "#0f172a"
        self.bg_card = "#ffffff"
        self.color_primary = "#2563eb"
        self.color_accent = "#38bdf8"
        self.text_dark = "#1e293b"
        self.text_light = "#f8fafc"
        self.text_muted = "#64748b"

        self.root.configure(bg=self.bg_main)

        self.style.configure("TFrame", background=self.bg_main)
        self.style.configure("Card.TFrame", background=self.bg_card, relief="ridge", borderwidth=1)
        self.style.configure("TLabel", background=self.bg_main, foreground=self.text_dark, font=("Helvetica", 10))
        self.style.configure("Card.TLabel", background=self.bg_card, foreground=self.text_dark, font=("Helvetica", 10))
        self.style.configure("CardTitle.TLabel", background=self.bg_card, foreground=self.text_dark, font=("Helvetica", 11, "bold"))
        self.style.configure("PageTitle.TLabel", background=self.bg_main, foreground=self.text_dark, font=("Helvetica", 16, "bold"))
        self.style.configure("BigStat.TLabel", background=self.bg_card, foreground=self.color_primary, font=("Helvetica", 20, "bold"))

        self.style.configure("TButton", font=("Helvetica", 10), padding=5)
        self.style.configure("Primary.TButton", font=("Helvetica", 10, "bold"), background=self.color_primary, foreground="#ffffff", padding=6)
        self.style.map("Primary.TButton", background=[("active", "#1d4ed8")])

        self.style.configure("Green.Horizontal.TProgressbar", troughcolor="#e2e8f0", background="#16a34a")
        self.style.configure("Yellow.Horizontal.TProgressbar", troughcolor="#e2e8f0", background="#d97706")
        self.style.configure("Red.Horizontal.TProgressbar", troughcolor="#e2e8f0", background="#dc2626")
        self.style.configure("Blue.Horizontal.TProgressbar", troughcolor="#e2e8f0", background="#2563eb")

        self.style.configure("Treeview", font=("Helvetica", 10), rowheight=24)
        self.style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"))

    def create_layout(self):
        self.sidebar = tk.Frame(self.root, bg=self.bg_sidebar, width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand_frame = tk.Frame(self.sidebar, bg=self.bg_sidebar, padx=15, pady=18)
        brand_frame.pack(fill="x")

        tk.Label(brand_frame, text="LINUX GUARDIAN", font=("Helvetica", 13, "bold"), bg=self.bg_sidebar, fg=self.color_accent).pack(anchor="w")
        tk.Label(brand_frame, text="Security & Health Monitor", font=("Helvetica", 9), bg=self.bg_sidebar, fg="#94a3b8").pack(anchor="w")

        nav_sep = tk.Frame(self.sidebar, bg="#1e293b", height=1)
        nav_sep.pack(fill="x", pady=5)

        self.nav_buttons = {}
        nav_items = [
            ("dashboard", "📊 Dashboard"),
            ("health", "🩺 System Health"),
            ("analyzer", "📁 File Analyzer"),
            ("editor", "📝 Live File Editor"),
            ("scanner", "🛡️ File Risk Scanner"),
            ("integrity", "🎯 Integrity Score"),
            ("backup", "💾 Backup Manager"),
            ("auto_backup", "⏱️ Automatic Backup"),
            ("recovery", "🔄 Recovery Center"),
            ("logs", "📜 Activity Logs"),
            ("reports", "📄 Report Generator"),
            ("settings", "⚙️ Guardian Settings"),
            ("exit", "🚪 Exit Application")
        ]

        nav_container = tk.Frame(self.sidebar, bg=self.bg_sidebar)
        nav_container.pack(fill="both", expand=True, padx=8, pady=5)

        for page_id, text in nav_items:
            if page_id == "exit":
                btn = tk.Button(
                    nav_container,
                    text=text,
                    font=("Helvetica", 10),
                    bg="#7f1d1d",
                    fg="#fecaca",
                    activebackground="#991b1b",
                    activeforeground="#ffffff",
                    relief="flat",
                    anchor="w",
                    padx=12,
                    pady=6,
                    cursor="hand2",
                    command=self.confirm_exit
                )
                btn.pack(side="bottom", fill="x", pady=4)
            else:
                btn = tk.Button(
                    nav_container,
                    text=text,
                    font=("Helvetica", 10),
                    bg=self.bg_sidebar,
                    fg="#cbd5e1",
                    activebackground="#1e293b",
                    activeforeground="#ffffff",
                    relief="flat",
                    anchor="w",
                    padx=12,
                    pady=6,
                    cursor="hand2",
                    command=lambda p=page_id: self.show_page(p)
                )
                btn.pack(fill="x", pady=2)
                self.nav_buttons[page_id] = btn

        self.main_container = tk.Frame(self.root, bg=self.bg_main)
        self.main_container.pack(side="right", fill="both", expand=True)

        self.status_bar = tk.Frame(self.main_container, bg="#e2e8f0", height=24, padx=10)
        self.status_bar.pack(side="bottom", fill="x")

        self.status_label = tk.Label(self.status_bar, text="Ready", font=("Helvetica", 9), bg="#e2e8f0", fg=self.text_dark)
        self.status_label.pack(side="left")

        self.time_label = tk.Label(self.status_bar, text="", font=("Helvetica", 9), bg="#e2e8f0", fg=self.text_muted)
        self.time_label.pack(side="right")
        self.update_clock()

        self.content_area = tk.Frame(self.main_container, bg=self.bg_main, padx=20, pady=15)
        self.content_area.pack(side="top", fill="both", expand=True)

    def set_status(self, msg):
        self.status_label.config(text=msg)

    def update_clock(self):
        cur_time = time.strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=cur_time)
        self.root.after(1000, self.update_clock)

    def confirm_exit(self):
        if messagebox.askyesno("Exit Confirmation", "Are you sure you want to exit Linux Guardian?"):
            self.editor_flush_unsaved()
            self.root.quit()

    def show_page(self, page_id):
        if page_id != self.current_page:
            self.editor_flush_unsaved()

        for pid, btn in self.nav_buttons.items():
            if pid == page_id:
                btn.config(bg="#1e293b", fg=self.color_accent, font=("Helvetica", 10, "bold"))
            else:
                btn.config(bg=self.bg_sidebar, fg="#cbd5e1", font=("Helvetica", 10))

        if self.current_page:
            self.pages[self.current_page].pack_forget()

        self.current_page = page_id
        page = self.pages.get(page_id)
        if page:
            page.pack(fill="both", expand=True)
            refresh_fn = getattr(self, f"refresh_{page_id}", None)
            if refresh_fn:
                refresh_fn()

    def init_pages(self):
        self.pages["dashboard"] = self.build_dashboard_page()
        self.pages["health"] = self.build_health_page()
        self.pages["analyzer"] = self.build_analyzer_page()
        self.pages["editor"] = self.build_editor_page()
        self.pages["scanner"] = self.build_scanner_page()
        self.pages["integrity"] = self.build_integrity_page()
        self.pages["backup"] = self.build_backup_page()
        self.pages["auto_backup"] = self.build_auto_backup_page()
        self.pages["recovery"] = self.build_recovery_page()
        self.pages["logs"] = self.build_logs_page()
        self.pages["reports"] = self.build_reports_page()
        self.pages["settings"] = self.build_settings_page()

    def build_dashboard_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="System Dashboard", style="PageTitle.TLabel").pack(side="left")
        ttk.Button(header_frame, text="🔄 Refresh All", style="Primary.TButton", command=self.refresh_dashboard).pack(side="right")

        cards_frame = ttk.Frame(page)
        cards_frame.pack(fill="x", pady=(0, 15))
        cards_frame.columnconfigure((0, 1, 2, 3), weight=1, uniform="dash_cards")

        c1 = ttk.Frame(cards_frame, style="Card.TFrame", padding=12)
        c1.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        ttk.Label(c1, text="Disk Usage (/)", style="CardTitle.TLabel").pack(anchor="w")
        self.dash_disk_lbl = ttk.Label(c1, text="--%", style="BigStat.TLabel")
        self.dash_disk_lbl.pack(anchor="w", pady=4)
        self.dash_disk_sub = ttk.Label(c1, text="Loading...", style="Card.TLabel")
        self.dash_disk_sub.pack(anchor="w")

        c2 = ttk.Frame(cards_frame, style="Card.TFrame", padding=12)
        c2.grid(row=0, column=1, padx=6, sticky="nsew")
        ttk.Label(c2, text="Memory Usage", style="CardTitle.TLabel").pack(anchor="w")
        self.dash_mem_lbl = ttk.Label(c2, text="--%", style="BigStat.TLabel")
        self.dash_mem_lbl.pack(anchor="w", pady=4)
        self.dash_mem_sub = ttk.Label(c2, text="Loading...", style="Card.TLabel")
        self.dash_mem_sub.pack(anchor="w")

        c3 = ttk.Frame(cards_frame, style="Card.TFrame", padding=12)
        c3.grid(row=0, column=2, padx=6, sticky="nsew")
        ttk.Label(c3, text="Integrity Score", style="CardTitle.TLabel").pack(anchor="w")
        self.dash_int_lbl = ttk.Label(c3, text="-- / 100", style="BigStat.TLabel")
        self.dash_int_lbl.pack(anchor="w", pady=4)
        self.dash_int_sub = ttk.Label(c3, text="Status: --", style="Card.TLabel")
        self.dash_int_sub.pack(anchor="w")

        c4 = ttk.Frame(cards_frame, style="Card.TFrame", padding=12)
        c4.grid(row=0, column=3, padx=(6, 0), sticky="nsew")
        ttk.Label(c4, text="Backup Status", style="CardTitle.TLabel").pack(anchor="w")
        self.dash_bak_lbl = ttk.Label(c4, text="--", style="BigStat.TLabel")
        self.dash_bak_lbl.pack(anchor="w", pady=4)
        self.dash_bak_sub = ttk.Label(c4, text="Available: --", style="Card.TLabel")
        self.dash_bak_sub.pack(anchor="w")

        mid_frame = ttk.Frame(page)
        mid_frame.pack(fill="x", pady=(0, 15))
        mid_frame.columnconfigure((0, 1), weight=1, uniform="mid_cards")

        sys_card = ttk.Frame(mid_frame, style="Card.TFrame", padding=14)
        sys_card.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        ttk.Label(sys_card, text="🖥️ System Overview", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))
        self.dash_os_lbl = ttk.Label(sys_card, text="Operating System: --", style="Card.TLabel")
        self.dash_os_lbl.pack(anchor="w", pady=2)
        self.dash_kernel_lbl = ttk.Label(sys_card, text="Kernel: --", style="Card.TLabel")
        self.dash_kernel_lbl.pack(anchor="w", pady=2)
        self.dash_uptime_lbl = ttk.Label(sys_card, text="Uptime: --", style="Card.TLabel")
        self.dash_uptime_lbl.pack(anchor="w", pady=2)

        quick_card = ttk.Frame(mid_frame, style="Card.TFrame", padding=14)
        quick_card.grid(row=0, column=1, padx=(6, 0), sticky="nsew")
        ttk.Label(quick_card, text="⚡ Quick Actions", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))
        q_btns = ttk.Frame(quick_card, style="Card.TFrame")
        q_btns.pack(fill="x", pady=2)
        ttk.Button(q_btns, text="💾 Run Backup Now", command=lambda: self.run_quick_action("backup")).pack(side="left", padx=(0, 6))
        ttk.Button(q_btns, text="📄 Generate Report", command=lambda: self.run_quick_action("report")).pack(side="left", padx=6)
        ttk.Button(q_btns, text="🛡️ Risk Scanner", command=lambda: self.show_page("scanner")).pack(side="left", padx=6)

        act_frame = ttk.Frame(page, style="Card.TFrame", padding=14)
        act_frame.pack(fill="both", expand=True)
        ttk.Label(act_frame, text="📜 Recent Activity", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))

        self.dash_logs_text = scrolledtext.ScrolledText(act_frame, height=8, font=("Courier", 9), bg="#f1f5f9", fg=self.text_dark, relief="flat")
        self.dash_logs_text.pack(fill="both", expand=True)

        return page

    def run_quick_action(self, action_type):
        if action_type == "backup":
            self.set_status("Creating automatic backup...")
            def worker():
                run_bash_auto_backup()
                def on_done():
                    self.set_status("Backup completed.")
                    messagebox.showinfo("Backup", "Automatic backup completed successfully!")
                    self.refresh_dashboard()
                self.dispatch(on_done)
            threading.Thread(target=worker, daemon=True).start()
        elif action_type == "report":
            self.set_status("Generating report...")
            def worker():
                run_bash_cmd("9\n\n11\n")
                def on_done():
                    self.set_status("Report generated.")
                    messagebox.showinfo("Report", "System report generated successfully!")
                    self.refresh_dashboard()
                self.dispatch(on_done)
            threading.Thread(target=worker, daemon=True).start()

    def refresh_dashboard(self):
        self.set_status("Refreshing dashboard data...")
        def worker():
            out_h = run_bash_cmd("1\n\n11\n")
            out_i = run_bash_cmd("4\n\n11\n")
            cfg = load_config()

            disk_pct = "--%"
            disk_info = ""
            mem_pct = "--%"
            mem_info = ""
            uptime_str = "--"
            os_str = "--"
            kernel_str = "--"

            for line in out_h.splitlines():
                if "Operating System:" in line:
                    os_str = line.split("Operating System:", 1)[1].strip()
                elif "Kernel Version:" in line:
                    kernel_str = line.split("Kernel Version:", 1)[1].strip()
                elif "System Uptime:" in line:
                    uptime_str = line.split("System Uptime:", 1)[1].strip()
                elif "Used Memory:" in line:
                    m = re.search(r"\((\d+)%\)", line)
                    if m:
                        mem_pct = f"{m.group(1)}%"
                    mem_info = line.strip()
                elif "Used Space:" in line:
                    m = re.search(r"\((\d+%)\)", line)
                    if m:
                        disk_pct = m.group(1)
                    disk_info = line.strip()

            score_str = "-- / 100"
            status_str = "Status: --"
            for line in out_i.splitlines():
                if "Integrity Score:" in line:
                    score_str = line.split("Integrity Score:", 1)[1].strip()
                elif "Health Status:" in line:
                    status_str = "Status: " + line.split("Health Status:", 1)[1].strip()

            bdir = cfg.get("BACKUP_DIR", DEFAULT_BACKUP_DIR)
            bcount = 0
            if os.path.exists(bdir):
                bcount = len([d for d in os.listdir(bdir) if d.startswith("backup_") and os.path.isdir(os.path.join(bdir, d))])
            auto_b = "ON" if cfg.get("AUTO_BACKUP_ENABLED") == "true" else "OFF"
            last_b = cfg.get("LAST_BACKUP", "Never")

            recent_logs = []
            if os.path.exists(LOG_FILE):
                try:
                    with open(LOG_FILE, "r") as f:
                        lines = [l.strip() for l in f if l.strip()]
                        recent_logs = lines[-12:]
                except Exception:
                    pass

            def update_ui():
                self.dash_disk_lbl.config(text=disk_pct)
                self.dash_disk_sub.config(text=disk_info if disk_info else "Root partition (/)")
                self.dash_mem_lbl.config(text=mem_pct)
                self.dash_mem_sub.config(text=mem_info if mem_info else "Physical Memory")
                self.dash_int_lbl.config(text=score_str)
                self.dash_int_sub.config(text=status_str)
                self.dash_bak_lbl.config(text=f"Auto: {auto_b}")
                self.dash_bak_sub.config(text=f"Total: {bcount} | Last: {last_b}")
                self.dash_os_lbl.config(text=f"Operating System: {os_str}")
                self.dash_kernel_lbl.config(text=f"Kernel Version: {kernel_str}")
                self.dash_uptime_lbl.config(text=f"System Uptime: {uptime_str}")

                self.dash_logs_text.delete("1.0", tk.END)
                if recent_logs:
                    self.dash_logs_text.insert(tk.END, "\n".join(recent_logs))
                    self.dash_logs_text.see(tk.END)
                else:
                    self.dash_logs_text.insert(tk.END, "No recent activity logs available.")
                self.set_status("Dashboard refreshed.")

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def build_health_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="System Health Monitor", style="PageTitle.TLabel").pack(side="left")
        ttk.Button(header_frame, text="🔄 Refresh System Health", style="Primary.TButton", command=self.refresh_health).pack(side="right")

        sys_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        sys_card.pack(fill="x", pady=(0, 12))
        ttk.Label(sys_card, text="🖥️ Operating System & Hardware", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))
        self.health_os = ttk.Label(sys_card, text="Operating System: Loading...", style="Card.TLabel")
        self.health_os.pack(anchor="w", pady=2)
        self.health_kernel = ttk.Label(sys_card, text="Kernel Version: Loading...", style="Card.TLabel")
        self.health_kernel.pack(anchor="w", pady=2)
        self.health_uptime = ttk.Label(sys_card, text="System Uptime: Loading...", style="Card.TLabel")
        self.health_uptime.pack(anchor="w", pady=2)

        mem_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        mem_card.pack(fill="x", pady=(0, 12))
        ttk.Label(mem_card, text="🧠 Memory (RAM) Usage", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))
        self.health_mem_bar = ttk.Progressbar(mem_card, style="Blue.Horizontal.TProgressbar", length=400, mode="determinate")
        self.health_mem_bar.pack(fill="x", pady=4)
        self.health_mem_details = ttk.Label(mem_card, text="Total: -- | Used: -- | Free: -- | Available: --", style="Card.TLabel")
        self.health_mem_details.pack(anchor="w", pady=2)
        self.health_mem_status = ttk.Label(mem_card, text="Memory Status: --", style="Card.TLabel")
        self.health_mem_status.pack(anchor="w", pady=2)

        disk_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        disk_card.pack(fill="x", pady=(0, 12))
        ttk.Label(disk_card, text="💾 Disk Usage (Root Partition /)", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))
        self.health_disk_bar = ttk.Progressbar(disk_card, style="Blue.Horizontal.TProgressbar", length=400, mode="determinate")
        self.health_disk_bar.pack(fill="x", pady=4)
        self.health_disk_details = ttk.Label(disk_card, text="Total Size: -- | Used Space: -- | Available Space: --", style="Card.TLabel")
        self.health_disk_details.pack(anchor="w", pady=2)
        self.health_disk_status = ttk.Label(disk_card, text="Disk Status: --", style="Card.TLabel")
        self.health_disk_status.pack(anchor="w", pady=2)

        return page

    def refresh_health(self):
        self.set_status("Querying system health...")
        def worker():
            out = run_bash_cmd("1\n\n11\n")
            os_val = "--"
            kernel_val = "--"
            uptime_val = "--"
            mem_tot = "--"
            mem_used = "--"
            mem_free = "--"
            mem_avail = "--"
            mem_pct = 0
            mem_stat = "--"
            disk_tot = "--"
            disk_used = "--"
            disk_avail = "--"
            disk_pct = 0
            disk_stat = "--"

            for line in out.splitlines():
                if "Operating System:" in line:
                    os_val = line.split("Operating System:", 1)[1].strip()
                elif "Kernel Version:" in line:
                    kernel_val = line.split("Kernel Version:", 1)[1].strip()
                elif "System Uptime:" in line:
                    uptime_val = line.split("System Uptime:", 1)[1].strip()
                elif "Total Memory:" in line:
                    mem_tot = line.split("Total Memory:", 1)[1].strip()
                elif "Used Memory:" in line:
                    mem_used = line.split("Used Memory:", 1)[1].strip()
                    m = re.search(r"\((\d+)%\)", line)
                    if m:
                        mem_pct = int(m.group(1))
                elif "Free Memory:" in line:
                    mem_free = line.split("Free Memory:", 1)[1].strip()
                elif "Available Memory:" in line:
                    mem_avail = line.split("Available Memory:", 1)[1].strip()
                elif "Memory Status:" in line:
                    mem_stat = line.split("Memory Status:", 1)[1].strip()
                elif "Total Size:" in line:
                    disk_tot = line.split("Total Size:", 1)[1].strip()
                elif "Used Space:" in line:
                    disk_used = line.split("Used Space:", 1)[1].strip()
                    m = re.search(r"\((\d+)%\)", line)
                    if m:
                        disk_pct = int(m.group(1))
                elif "Available Space:" in line:
                    disk_avail = line.split("Available Space:", 1)[1].strip()
                elif "Disk Status:" in line:
                    disk_stat = line.split("Disk Status:", 1)[1].strip()

            def update_ui():
                self.health_os.config(text=f"Operating System: {os_val}")
                self.health_kernel.config(text=f"Kernel Version: {kernel_val}")
                self.health_uptime.config(text=f"System Uptime: {uptime_val}")

                self.health_mem_bar["value"] = mem_pct
                if mem_pct >= 80:
                    self.health_mem_bar.configure(style="Red.Horizontal.TProgressbar")
                elif mem_pct >= 60:
                    self.health_mem_bar.configure(style="Yellow.Horizontal.TProgressbar")
                else:
                    self.health_mem_bar.configure(style="Green.Horizontal.TProgressbar")
                self.health_mem_details.config(text=f"Total: {mem_tot} | Used: {mem_used} | Free: {mem_free} | Available: {mem_avail}")
                self.health_mem_status.config(text=f"Memory Status: {mem_stat}")

                self.health_disk_bar["value"] = disk_pct
                if disk_pct >= 80:
                    self.health_disk_bar.configure(style="Red.Horizontal.TProgressbar")
                elif disk_pct >= 60:
                    self.health_disk_bar.configure(style="Yellow.Horizontal.TProgressbar")
                else:
                    self.health_disk_bar.configure(style="Green.Horizontal.TProgressbar")
                self.health_disk_details.config(text=f"Total Size: {disk_tot} | Used Space: {disk_used} | Available Space: {disk_avail}")
                self.health_disk_status.config(text=f"Disk Status: {disk_stat}")
                self.set_status("System health updated.")

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def build_analyzer_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="File Analyzer", style="PageTitle.TLabel").pack(side="left")

        ctrl_card = ttk.Frame(page, style="Card.TFrame", padding=12)
        ctrl_card.pack(fill="x", pady=(0, 12))

        ttk.Label(ctrl_card, text="Directory to Analyze:", style="Card.TLabel").pack(side="left", padx=(0, 8))
        cfg = load_config()
        self.analyzer_dir_var = tk.StringVar(value=cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))
        dir_entry = ttk.Entry(ctrl_card, textvariable=self.analyzer_dir_var, width=45)
        dir_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ttk.Button(ctrl_card, text="📂 Browse...", command=self.browse_analyzer_dir).pack(side="left", padx=(0, 8))
        ttk.Button(ctrl_card, text="🔍 Analyze", style="Primary.TButton", command=self.run_file_analyzer).pack(side="left")

        stats_frame = ttk.Frame(page)
        stats_frame.pack(fill="x", pady=(0, 10))
        stats_frame.columnconfigure((0, 1, 2, 3), weight=1, uniform="fa_stats")

        s1 = ttk.Frame(stats_frame, style="Card.TFrame", padding=8)
        s1.grid(row=0, column=0, padx=(0, 4), sticky="nsew")
        self.fa_files_lbl = ttk.Label(s1, text="Files: 0", style="Card.TLabel")
        self.fa_files_lbl.pack()

        s2 = ttk.Frame(stats_frame, style="Card.TFrame", padding=8)
        s2.grid(row=0, column=1, padx=4, sticky="nsew")
        self.fa_dirs_lbl = ttk.Label(s2, text="Directories: 0", style="Card.TLabel")
        self.fa_dirs_lbl.pack()

        s3 = ttk.Frame(stats_frame, style="Card.TFrame", padding=8)
        s3.grid(row=0, column=2, padx=4, sticky="nsew")
        self.fa_hidden_lbl = ttk.Label(s3, text="Hidden: 0", style="Card.TLabel")
        self.fa_hidden_lbl.pack()

        s4 = ttk.Frame(stats_frame, style="Card.TFrame", padding=8)
        s4.grid(row=0, column=3, padx=(4, 0), sticky="nsew")
        self.fa_other_lbl = ttk.Label(s4, text="Other: 0", style="Card.TLabel")
        self.fa_other_lbl.pack()

        tree_frame = ttk.Frame(page, style="Card.TFrame", padding=2)
        tree_frame.pack(fill="both", expand=True)

        cols = ("name", "type", "size", "perms")
        self.fa_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")
        self.fa_tree.heading("name", text="Name")
        self.fa_tree.heading("type", text="Type")
        self.fa_tree.heading("size", text="Size")
        self.fa_tree.heading("perms", text="Permissions")

        self.fa_tree.column("name", width=280, anchor="w")
        self.fa_tree.column("type", width=140, anchor="w")
        self.fa_tree.column("size", width=100, anchor="center")
        self.fa_tree.column("perms", width=160, anchor="center")

        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.fa_tree.yview)
        self.fa_tree.configure(yscrollcommand=v_scroll.set)
        self.fa_tree.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")

        return page

    def browse_analyzer_dir(self):
        d = filedialog.askdirectory(initialdir=self.analyzer_dir_var.get() or BASE_DIR)
        if d:
            self.analyzer_dir_var.set(d)

    def run_file_analyzer(self):
        target_dir = self.analyzer_dir_var.get().strip()
        if not target_dir:
            messagebox.showerror("Error", "Please select a directory to analyze.")
            return
        if not os.path.isdir(target_dir):
            messagebox.showerror("Error", f"Directory '{target_dir}' does not exist.")
            return

        self.set_status(f"Analyzing directory {target_dir}...")
        for row in self.fa_tree.get_children():
            self.fa_tree.delete(row)

        def worker():
            out = run_bash_cmd(f"2\n{target_dir}\n\n11\n")
            in_table = False
            items = []
            files_c = "0"
            dirs_c = "0"
            hidden_c = "0"
            other_c = "0"

            for line in out.splitlines():
                if "Name" in line and "Type" in line and "Size" in line:
                    in_table = True
                    continue
                if in_table:
                    if line.startswith("---") or line.startswith("Summary:"):
                        if line.startswith("Summary:"):
                            in_table = False
                        continue
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) == 4:
                        items.append(parts)
                if "Total Files:" in line:
                    files_c = line.split("Total Files:", 1)[1].strip()
                elif "Total Directories:" in line:
                    dirs_c = line.split("Total Directories:", 1)[1].strip()
                elif "Hidden Items:" in line:
                    hidden_c = line.split("Hidden Items:", 1)[1].strip()
                elif "Other Items:" in line:
                    other_c = line.split("Other Items:", 1)[1].strip()

            def update_ui():
                for it in items:
                    self.fa_tree.insert("", "end", values=it)
                self.fa_files_lbl.config(text=f"Total Files: {files_c}")
                self.fa_dirs_lbl.config(text=f"Total Directories: {dirs_c}")
                self.fa_hidden_lbl.config(text=f"Hidden Items: {hidden_c}")
                self.fa_other_lbl.config(text=f"Other Items: {other_c}")
                self.set_status("File analysis complete.")

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def refresh_analyzer(self):
        cfg = load_config()
        if not self.analyzer_dir_var.get() or self.analyzer_dir_var.get() == DEFAULT_PROTECTED_DIR:
            self.analyzer_dir_var.set(cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))

    def build_editor_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 12))
        ttk.Label(header_frame, text="Live File Editor", style="PageTitle.TLabel").pack(side="left")

        btn_bar = ttk.Frame(header_frame)
        btn_bar.pack(side="right")

        ttk.Button(btn_bar, text="📂 Open File", command=self.editor_open_file).pack(side="left", padx=(0, 6))
        ttk.Button(btn_bar, text="➕ New File", command=self.editor_new_file).pack(side="left", padx=(0, 6))
        ttk.Button(btn_bar, text="💾 Save Now", style="Primary.TButton", command=self.editor_save_now).pack(side="left", padx=(0, 6))
        ttk.Button(btn_bar, text="✕ Close File", command=self.editor_close_file).pack(side="left")

        info_card = ttk.Frame(page, style="Card.TFrame", padding=(12, 8))
        info_card.pack(fill="x", pady=(0, 10))

        self.editor_file_label = ttk.Label(info_card, text="Opened File: (No file opened)", style="CardTitle.TLabel")
        self.editor_file_label.pack(side="left")

        self.editor_file_meta_lbl = ttk.Label(info_card, text="", style="Card.TLabel", foreground=self.text_muted)
        self.editor_file_meta_lbl.pack(side="right")

        editor_card = ttk.Frame(page, style="Card.TFrame", padding=2)
        editor_card.pack(fill="both", expand=True, pady=(0, 10))

        text_frame = ttk.Frame(editor_card)
        text_frame.pack(fill="both", expand=True)

        self.editor_text = tk.Text(
            text_frame,
            wrap="none",
            undo=True,
            maxundo=-1,
            font=("Courier", 10),
            bg="#ffffff",
            fg=self.text_dark,
            insertbackground=self.color_primary,
            selectbackground=self.color_primary,
            selectforeground="#ffffff",
            relief="flat",
            padx=10,
            pady=10
        )

        v_scroll = ttk.Scrollbar(text_frame, orient="vertical", command=self.editor_text.yview)
        h_scroll = ttk.Scrollbar(text_frame, orient="horizontal", command=self.editor_text.xview)
        self.editor_text.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        self.editor_text.pack(side="left", fill="both", expand=True)

        self.editor_text.bind("<KeyRelease>", self.on_editor_key_release)
        self.editor_text.bind("<<Modified>>", self.on_editor_modified)
        self.editor_text.bind("<ButtonRelease-1>", self.update_editor_cursor_pos)

        footer_card = ttk.Frame(page, style="Card.TFrame", padding=(12, 8))
        footer_card.pack(fill="x")

        ttk.Label(footer_card, text="Auto-Save: ", style="CardTitle.TLabel").pack(side="left")
        self.editor_autosave_indicator = tk.Label(footer_card, text="ON", font=("Helvetica", 10, "bold"), fg="#16a34a", bg=self.bg_card)
        self.editor_autosave_indicator.pack(side="left", padx=(0, 24))

        self.editor_last_saved_lbl = ttk.Label(footer_card, text="Last Saved: --:--:--", style="Card.TLabel")
        self.editor_last_saved_lbl.pack(side="left", padx=(0, 24))

        ttk.Label(footer_card, text="Status: ", style="CardTitle.TLabel").pack(side="left")
        self.editor_status_lbl = tk.Label(footer_card, text="No file opened", font=("Helvetica", 10, "bold"), fg=self.text_muted, bg=self.bg_card)
        self.editor_status_lbl.pack(side="left")

        self.editor_pos_lbl = ttk.Label(footer_card, text="Ln 1, Col 1", style="Card.TLabel", foreground=self.text_muted)
        self.editor_pos_lbl.pack(side="right")

        return page

    def update_editor_cursor_pos(self, event=None):
        try:
            cursor_index = self.editor_text.index(tk.INSERT)
            line, col = cursor_index.split(".")
            col_num = int(col) + 1
            self.editor_pos_lbl.config(text=f"Ln {line}, Col {col_num}")
        except Exception:
            pass

    def on_editor_key_release(self, event):
        self.update_editor_cursor_pos()
        ignored_keys = {
            "Up", "Down", "Left", "Right", "Home", "End", "Prior", "Next",
            "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
            "Caps_Lock", "Escape", "Num_Lock", "Scroll_Lock", "Super_L", "Super_R"
        }
        if event and event.keysym in ignored_keys:
            return
        self.handle_editor_change()

    def on_editor_modified(self, event=None):
        if self.editor_is_loading:
            try:
                self.editor_text.edit_modified(False)
            except Exception:
                pass
            return

        try:
            if self.editor_text.edit_modified():
                self.editor_text.edit_modified(False)
                self.handle_editor_change()
        except Exception:
            pass

    def handle_editor_change(self):
        if self.editor_is_loading:
            return

        self.update_editor_cursor_pos()

        if not self.editor_file_path:
            self.editor_is_dirty = True
            self.editor_status_lbl.config(text="Unsaved Changes (No file opened)", fg="#d97706")
            return

        self.editor_is_dirty = True
        self.editor_status_lbl.config(text="Saving...", fg="#d97706")

        if self.editor_auto_save_timer is not None:
            try:
                self.root.after_cancel(self.editor_auto_save_timer)
            except Exception:
                pass
            self.editor_auto_save_timer = None

        self.editor_auto_save_timer = self.root.after(1000, self.perform_auto_save)

    def perform_auto_save(self):
        self.editor_auto_save_timer = None
        if not self.editor_file_path or not self.editor_is_dirty:
            return
        self.save_file_to_disk(is_auto=True)

    def editor_save_now(self):
        if not self.editor_file_path:
            content = self.editor_text.get("1.0", "end-1c").strip()
            if content:
                self.editor_new_file()
            else:
                messagebox.showinfo("Live File Editor", "No file is currently open. Click 'Open File' or 'New File' to begin.")
            return

        if self.editor_auto_save_timer is not None:
            try:
                self.root.after_cancel(self.editor_auto_save_timer)
            except Exception:
                pass
            self.editor_auto_save_timer = None

        self.save_file_to_disk(is_auto=False)

    def save_file_to_disk(self, is_auto=True):
        if not self.editor_file_path:
            return False

        try:
            content = self.editor_text.get("1.0", "end-1c")
            with open(self.editor_file_path, "w", encoding="utf-8") as f:
                f.write(content)

            self.editor_is_dirty = False
            save_time = time.strftime("%H:%M:%S")
            self.editor_last_saved = save_time
            self.editor_last_saved_lbl.config(text=f"Last Saved: {save_time}")
            self.editor_status_lbl.config(text="✓ Saved", fg="#16a34a")

            try:
                sz = os.path.getsize(self.editor_file_path)
                lines_count = int(self.editor_text.index("end-1c").split(".")[0])
                self.editor_file_meta_lbl.config(text=f"{sz} bytes | {lines_count} lines")
            except Exception:
                pass

            fname = os.path.basename(self.editor_file_path)
            if is_auto:
                self.set_status(f"Auto-saved '{fname}' at {save_time}")
                log_app_activity(f"File auto-saved: {fname}")
            else:
                self.set_status(f"Saved '{fname}' at {save_time}")
                log_app_activity(f"File saved: {fname}")
            return True
        except Exception as e:
            self.editor_status_lbl.config(text="✗ Save Failed", fg="#dc2626")
            self.set_status(f"Save failed: {e}")
            messagebox.showerror("Save Error", f"Failed to save file '{self.editor_file_path}':\n\n{e}")
            return False

    def editor_flush_unsaved(self):
        if self.editor_auto_save_timer is not None:
            try:
                self.root.after_cancel(self.editor_auto_save_timer)
            except Exception:
                pass
            self.editor_auto_save_timer = None

        if self.editor_file_path and self.editor_is_dirty:
            self.save_file_to_disk(is_auto=True)

    def editor_open_file(self):
        self.editor_flush_unsaved()

        file_types = [
            ("Text Files", "*.txt *.sh *.py *.conf *.log *.md *.csv *.json *.yaml *.yml *.cfg *.ini"),
            ("All Files", "*.*")
        ]
        initial_dir = BASE_DIR
        if self.editor_file_path and os.path.exists(os.path.dirname(self.editor_file_path)):
            initial_dir = os.path.dirname(self.editor_file_path)
        elif os.path.exists(DEFAULT_PROTECTED_DIR):
            initial_dir = DEFAULT_PROTECTED_DIR

        chosen_file = filedialog.askopenfilename(
            title="Open File - Live File Editor",
            initialdir=initial_dir,
            filetypes=file_types
        )
        if not chosen_file:
            return

        self.load_file_into_editor(chosen_file)

    def load_file_into_editor(self, file_path):
        if not os.path.isfile(file_path):
            messagebox.showerror("Error", f"File '{file_path}' does not exist or is not a regular file.")
            return False

        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        except Exception as e:
            messagebox.showerror("Error Opening File", f"Could not read file '{file_path}':\n\n{e}")
            return False

        self.editor_is_loading = True
        self.editor_file_path = file_path
        self.editor_text.delete("1.0", tk.END)
        self.editor_text.insert("1.0", content)
        try:
            self.editor_text.edit_modified(False)
        except Exception:
            pass
        self.editor_is_loading = False

        self.editor_is_dirty = False
        if self.editor_auto_save_timer is not None:
            try:
                self.root.after_cancel(self.editor_auto_save_timer)
            except Exception:
                pass
            self.editor_auto_save_timer = None

        now_time = time.strftime("%H:%M:%S")
        self.editor_last_saved = now_time
        self.editor_file_label.config(text=f"Opened File: {self.editor_file_path}")
        self.editor_last_saved_lbl.config(text=f"Last Saved: {now_time}")
        self.editor_status_lbl.config(text="✓ Saved", fg="#16a34a")

        try:
            sz = os.path.getsize(file_path)
            lines_count = int(self.editor_text.index("end-1c").split(".")[0])
            self.editor_file_meta_lbl.config(text=f"{sz} bytes | {lines_count} lines")
        except Exception:
            pass

        self.set_status(f"Opened file: {self.editor_file_path}")
        self.update_editor_cursor_pos()
        return True

    def editor_new_file(self):
        self.editor_flush_unsaved()

        file_types = [
            ("Text File", "*.txt"),
            ("Shell Script", "*.sh"),
            ("Python File", "*.py"),
            ("Configuration", "*.conf"),
            ("Markdown File", "*.md"),
            ("All Files", "*.*")
        ]
        initial_dir = DEFAULT_PROTECTED_DIR if os.path.exists(DEFAULT_PROTECTED_DIR) else BASE_DIR

        chosen_file = filedialog.asksaveasfilename(
            title="Create New File - Live File Editor",
            initialdir=initial_dir,
            filetypes=file_types,
            defaultextension=".txt"
        )
        if not chosen_file:
            return

        try:
            content = self.editor_text.get("1.0", "end-1c") if not self.editor_file_path else ""
            with open(chosen_file, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception as e:
            messagebox.showerror("Error Creating File", f"Could not create file '{chosen_file}':\n\n{e}")
            return

        self.editor_is_loading = True
        self.editor_file_path = chosen_file
        if not content:
            self.editor_text.delete("1.0", tk.END)
        try:
            self.editor_text.edit_modified(False)
        except Exception:
            pass
        self.editor_is_loading = False

        self.editor_is_dirty = False
        if self.editor_auto_save_timer is not None:
            try:
                self.root.after_cancel(self.editor_auto_save_timer)
            except Exception:
                pass
            self.editor_auto_save_timer = None

        now_time = time.strftime("%H:%M:%S")
        self.editor_last_saved = now_time
        self.editor_file_label.config(text=f"Opened File: {self.editor_file_path}")
        self.editor_last_saved_lbl.config(text=f"Last Saved: {now_time}")
        self.editor_status_lbl.config(text="✓ Saved", fg="#16a34a")

        try:
            sz = os.path.getsize(chosen_file)
            lines_count = int(self.editor_text.index("end-1c").split(".")[0])
            self.editor_file_meta_lbl.config(text=f"{sz} bytes | {lines_count} lines")
        except Exception:
            pass

        self.set_status(f"Created new file: {self.editor_file_path}")
        log_app_activity(f"Created file: {os.path.basename(self.editor_file_path)}")
        self.update_editor_cursor_pos()

    def editor_close_file(self):
        self.editor_flush_unsaved()

        self.editor_is_loading = True
        self.editor_text.delete("1.0", tk.END)
        try:
            self.editor_text.edit_modified(False)
        except Exception:
            pass
        self.editor_is_loading = False

        self.editor_file_path = None
        self.editor_is_dirty = False
        if self.editor_auto_save_timer is not None:
            try:
                self.root.after_cancel(self.editor_auto_save_timer)
            except Exception:
                pass
            self.editor_auto_save_timer = None

        self.editor_file_label.config(text="Opened File: (No file opened)")
        self.editor_file_meta_lbl.config(text="")
        self.editor_last_saved_lbl.config(text="Last Saved: --:--:--")
        self.editor_status_lbl.config(text="No file opened", fg=self.text_muted)
        self.editor_pos_lbl.config(text="Ln 1, Col 1")
        self.set_status("File closed.")

    def open_in_editor(self, file_path):
        if not file_path or not os.path.exists(file_path):
            return False
        self.show_page("editor")
        return self.load_file_into_editor(file_path)

    def refresh_editor(self):
        if self.editor_file_path:
            if not os.path.exists(self.editor_file_path):
                self.editor_status_lbl.config(text="File was deleted on disk", fg="#dc2626")
            else:
                try:
                    sz = os.path.getsize(self.editor_file_path)
                    lines_count = int(self.editor_text.index("end-1c").split(".")[0])
                    self.editor_file_meta_lbl.config(text=f"{sz} bytes | {lines_count} lines")
                except Exception:
                    pass

    def build_scanner_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 10))
        ttk.Label(header_frame, text="File Risk Scanner", style="PageTitle.TLabel").pack(side="left")

        notice_frame = ttk.Frame(page, style="Card.TFrame", padding=10)
        notice_frame.pack(fill="x", pady=(0, 10))
        ttk.Label(notice_frame, text="ℹ️ Educational Heuristic Scanner", style="CardTitle.TLabel").pack(anchor="w")
        notice_text = "Evaluates file security rules: 777 (High Risk), 666 / >10MB / Hidden script (Medium Risk), Standard (Low Risk)."
        ttk.Label(notice_frame, text=notice_text, style="Card.TLabel", foreground=self.text_muted).pack(anchor="w")

        ctrl_card = ttk.Frame(page, style="Card.TFrame", padding=12)
        ctrl_card.pack(fill="x", pady=(0, 10))

        ttk.Label(ctrl_card, text="Directory to Scan:", style="Card.TLabel").pack(side="left", padx=(0, 8))
        cfg = load_config()
        self.scanner_dir_var = tk.StringVar(value=cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))
        dir_entry = ttk.Entry(ctrl_card, textvariable=self.scanner_dir_var, width=45)
        dir_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ttk.Button(ctrl_card, text="📂 Browse...", command=self.browse_scanner_dir).pack(side="left", padx=(0, 8))
        ttk.Button(ctrl_card, text="🛡️ Scan Files", style="Primary.TButton", command=self.run_risk_scanner).pack(side="left")

        stats_frame = ttk.Frame(page)
        stats_frame.pack(fill="x", pady=(0, 10))
        stats_frame.columnconfigure((0, 1, 2), weight=1, uniform="rs_stats")

        s1 = ttk.Frame(stats_frame, style="Card.TFrame", padding=8)
        s1.grid(row=0, column=0, padx=(0, 4), sticky="nsew")
        self.rs_low_lbl = ttk.Label(s1, text="🟢 Low Risk: 0", font=("Helvetica", 10, "bold"), foreground="#16a34a", background=self.bg_card)
        self.rs_low_lbl.pack()

        s2 = ttk.Frame(stats_frame, style="Card.TFrame", padding=8)
        s2.grid(row=0, column=1, padx=4, sticky="nsew")
        self.rs_med_lbl = ttk.Label(s2, text="🟡 Medium Risk: 0", font=("Helvetica", 10, "bold"), foreground="#d97706", background=self.bg_card)
        self.rs_med_lbl.pack()

        s3 = ttk.Frame(stats_frame, style="Card.TFrame", padding=8)
        s3.grid(row=0, column=2, padx=(4, 0), sticky="nsew")
        self.rs_high_lbl = ttk.Label(s3, text="🔴 High Risk: 0", font=("Helvetica", 10, "bold"), foreground="#dc2626", background=self.bg_card)
        self.rs_high_lbl.pack()

        tree_frame = ttk.Frame(page, style="Card.TFrame", padding=2)
        tree_frame.pack(fill="both", expand=True)

        cols = ("file", "perms", "size", "risk", "reason")
        self.rs_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")
        self.rs_tree.heading("file", text="File Name")
        self.rs_tree.heading("perms", text="Perms")
        self.rs_tree.heading("size", text="Size")
        self.rs_tree.heading("risk", text="Risk Level")
        self.rs_tree.heading("reason", text="Reason")

        self.rs_tree.column("file", width=220, anchor="w")
        self.rs_tree.column("perms", width=80, anchor="center")
        self.rs_tree.column("size", width=90, anchor="center")
        self.rs_tree.column("risk", width=100, anchor="center")
        self.rs_tree.column("reason", width=260, anchor="w")

        self.rs_tree.tag_configure("HIGH", foreground="#dc2626")
        self.rs_tree.tag_configure("MEDIUM", foreground="#d97706")
        self.rs_tree.tag_configure("LOW", foreground="#16a34a")

        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.rs_tree.yview)
        self.rs_tree.configure(yscrollcommand=v_scroll.set)
        self.rs_tree.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")

        return page

    def browse_scanner_dir(self):
        d = filedialog.askdirectory(initialdir=self.scanner_dir_var.get() or BASE_DIR)
        if d:
            self.scanner_dir_var.set(d)

    def run_risk_scanner(self):
        target_dir = self.scanner_dir_var.get().strip()
        if not target_dir:
            messagebox.showerror("Error", "Please select a directory to scan.")
            return
        if not os.path.isdir(target_dir):
            messagebox.showerror("Error", f"Directory '{target_dir}' does not exist.")
            return

        self.set_status(f"Scanning directory {target_dir} for risks...")
        for row in self.rs_tree.get_children():
            self.rs_tree.delete(row)

        def worker():
            out = run_bash_cmd(f"3\n{target_dir}\n\n11\n")
            in_table = False
            items = []
            low_c = "0"
            med_c = "0"
            high_c = "0"

            for line in out.splitlines():
                if "File Name" in line and "Perms" in line and "Risk" in line:
                    in_table = True
                    continue
                if in_table:
                    if line.startswith("---") or line.startswith("Scan Summary:"):
                        if line.startswith("Scan Summary:"):
                            in_table = False
                        continue
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) == 5:
                        items.append(parts)
                if "Low Risk:" in line:
                    low_c = line.split("Low Risk:", 1)[1].strip()
                elif "Medium Risk:" in line:
                    med_c = line.split("Medium Risk:", 1)[1].strip()
                elif "High Risk:" in line:
                    high_c = line.split("High Risk:", 1)[1].strip()

            def update_ui():
                for it in items:
                    tag = it[3] if it[3] in ("HIGH", "MEDIUM", "LOW") else ""
                    self.rs_tree.insert("", "end", values=it, tags=(tag,))
                self.rs_low_lbl.config(text=f"🟢 Low Risk: {low_c}")
                self.rs_med_lbl.config(text=f"🟡 Medium Risk: {med_c}")
                self.rs_high_lbl.config(text=f"🔴 High Risk: {high_c}")
                self.set_status("Risk scan complete.")

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def refresh_scanner(self):
        cfg = load_config()
        if not self.scanner_dir_var.get() or self.scanner_dir_var.get() == DEFAULT_PROTECTED_DIR:
            self.scanner_dir_var.set(cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))

    def build_integrity_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="System Integrity Score", style="PageTitle.TLabel").pack(side="left")
        ttk.Button(header_frame, text="🔄 Recalculate Score", style="Primary.TButton", command=self.refresh_integrity).pack(side="right")

        hero_card = ttk.Frame(page, style="Card.TFrame", padding=20)
        hero_card.pack(fill="x", pady=(0, 15))

        top_score_frame = ttk.Frame(hero_card, style="Card.TFrame")
        top_score_frame.pack(fill="x", pady=(0, 10))

        self.score_num_lbl = tk.Label(top_score_frame, text="-- / 100", font=("Helvetica", 32, "bold"), fg=self.color_primary, bg=self.bg_card)
        self.score_num_lbl.pack(side="left")

        self.score_status_badge = tk.Label(top_score_frame, text="HEALTH: --", font=("Helvetica", 14, "bold"), fg="#ffffff", bg="#64748b", padx=12, pady=4)
        self.score_status_badge.pack(side="right")

        self.score_progress = ttk.Progressbar(hero_card, style="Blue.Horizontal.TProgressbar", mode="determinate", length=400)
        self.score_progress.pack(fill="x", pady=6)

        eval_card = ttk.Frame(page, style="Card.TFrame", padding=15)
        eval_card.pack(fill="x", pady=(0, 15))
        ttk.Label(eval_card, text="📊 Evaluated Metrics", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))

        self.eval_disk_lbl = ttk.Label(eval_card, text="Disk Usage (/): Loading...", style="Card.TLabel")
        self.eval_disk_lbl.pack(anchor="w", pady=3)
        self.eval_mem_lbl = ttk.Label(eval_card, text="Memory Usage: Loading...", style="Card.TLabel")
        self.eval_mem_lbl.pack(anchor="w", pady=3)
        self.eval_auto_lbl = ttk.Label(eval_card, text="Automatic Backup: Loading...", style="Card.TLabel")
        self.eval_auto_lbl.pack(anchor="w", pady=3)

        rules_card = ttk.Frame(page, style="Card.TFrame", padding=15)
        rules_card.pack(fill="both", expand=True)
        ttk.Label(rules_card, text="📋 Integrity Scoring Breakdown", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))

        rules = [
            "• Initial Base Score: 100 points",
            "• Disk Usage > 80%: -20 points (Disk > 60%: -10 points)",
            "• Memory Usage > 80%: -20 points (Mem > 60%: -10 points)",
            "• Automatic Backup Disabled: -5 points",
            "• Status Ratings: 80-100 (GOOD), 50-79 (WARNING), <50 (CRITICAL)"
        ]
        for r in rules:
            ttk.Label(rules_card, text=r, style="Card.TLabel", foreground=self.text_muted).pack(anchor="w", pady=2)

        return page

    def refresh_integrity(self):
        self.set_status("Evaluating integrity score...")
        def worker():
            out = run_bash_cmd("4\n\n11\n")
            score_val = 0
            status_val = "GOOD"
            disk_val = "--"
            mem_val = "--"
            auto_val = "--"

            for line in out.splitlines():
                if "Integrity Score:" in line:
                    m = re.search(r"(\d+)\s*/\s*100", line)
                    if m:
                        score_val = int(m.group(1))
                elif "Health Status:" in line:
                    status_val = line.split("Health Status:", 1)[1].strip()
                elif "Disk Usage (/):" in line:
                    disk_val = line.split("Disk Usage (/):", 1)[1].strip()
                elif "Memory Usage:" in line:
                    mem_val = line.split("Memory Usage:", 1)[1].strip()
                elif "Automatic Backup:" in line:
                    auto_val = line.split("Automatic Backup:", 1)[1].strip()

            def update_ui():
                self.score_num_lbl.config(text=f"{score_val} / 100")
                self.score_progress["value"] = score_val

                if score_val >= 80:
                    self.score_status_badge.config(text=f"HEALTH: {status_val}", bg="#16a34a")
                    self.score_progress.configure(style="Green.Horizontal.TProgressbar")
                elif score_val >= 50:
                    self.score_status_badge.config(text=f"HEALTH: {status_val}", bg="#d97706")
                    self.score_progress.configure(style="Yellow.Horizontal.TProgressbar")
                else:
                    self.score_status_badge.config(text=f"HEALTH: {status_val}", bg="#dc2626")
                    self.score_progress.configure(style="Red.Horizontal.TProgressbar")

                self.eval_disk_lbl.config(text=f"Disk Usage (/): {disk_val}")
                self.eval_mem_lbl.config(text=f"Memory Usage: {mem_val}")
                self.eval_auto_lbl.config(text=f"Automatic Backup: {auto_val}")
                self.set_status("Integrity score evaluated.")

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def build_backup_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="Backup Manager", style="PageTitle.TLabel").pack(side="left")

        create_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        create_card.pack(fill="x", pady=(0, 12))
        ttk.Label(create_card, text="💾 Create Manual Backup", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))

        src_row = ttk.Frame(create_card, style="Card.TFrame")
        src_row.pack(fill="x", pady=4)
        ttk.Label(src_row, text="Source Path:", style="Card.TLabel").pack(side="left", padx=(0, 8))
        cfg = load_config()
        self.bak_src_var = tk.StringVar(value=cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))
        ttk.Entry(src_row, textvariable=self.bak_src_var, width=45).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(src_row, text="📂 Browse Folder", command=self.browse_backup_folder).pack(side="left", padx=(0, 4))
        ttk.Button(src_row, text="📄 Browse File", command=self.browse_backup_file).pack(side="left", padx=(0, 8))
        ttk.Button(src_row, text="➕ Create Backup", style="Primary.TButton", command=self.run_create_backup).pack(side="left")

        list_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        list_card.pack(fill="both", expand=True)

        list_header = ttk.Frame(list_card, style="Card.TFrame")
        list_header.pack(fill="x", pady=(0, 8))
        ttk.Label(list_header, text="📦 Stored Backups", style="CardTitle.TLabel").pack(side="left")
        ttk.Button(list_header, text="🔄 Refresh", command=self.refresh_backup).pack(side="right", padx=(4, 0))
        ttk.Button(list_header, text="🗑️ Delete Selected", command=self.delete_selected_backup).pack(side="right")

        tree_frame = ttk.Frame(list_card)
        tree_frame.pack(fill="both", expand=True)

        cols = ("num", "name", "size", "items")
        self.bak_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")
        self.bak_tree.heading("num", text="#")
        self.bak_tree.heading("name", text="Backup Folder Name")
        self.bak_tree.heading("size", text="Size")
        self.bak_tree.heading("items", text="Items")

        self.bak_tree.column("num", width=40, anchor="center")
        self.bak_tree.column("name", width=340, anchor="w")
        self.bak_tree.column("size", width=100, anchor="center")
        self.bak_tree.column("items", width=120, anchor="center")

        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.bak_tree.yview)
        self.bak_tree.configure(yscrollcommand=v_scroll.set)
        self.bak_tree.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")

        return page

    def browse_backup_folder(self):
        d = filedialog.askdirectory(initialdir=self.bak_src_var.get() or BASE_DIR)
        if d:
            self.bak_src_var.set(d)

    def browse_backup_file(self):
        f = filedialog.askopenfilename(initialdir=self.bak_src_var.get() or BASE_DIR)
        if f:
            self.bak_src_var.set(f)

    def run_create_backup(self):
        src_path = self.bak_src_var.get().strip()
        if not src_path:
            messagebox.showerror("Error", "Please provide a valid source file or directory.")
            return
        if not os.path.exists(src_path):
            messagebox.showerror("Error", f"Source path '{src_path}' does not exist.")
            return

        self.set_status("Creating backup via Linux Guardian backend...")
        def worker():
            out = run_bash_cmd(f"5\n1\n{src_path}\n\n4\n11\n")
            success = "Success: Backup created successfully!" in out

            def update_ui():
                if success:
                    messagebox.showinfo("Backup Created", "Backup was created successfully!")
                else:
                    messagebox.showerror("Backup Failed", "Failed to create backup. Check destination permissions.")
                self.refresh_backup()

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def refresh_backup(self):
        self.set_status("Loading available backups...")
        for row in self.bak_tree.get_children():
            self.bak_tree.delete(row)

        def worker():
            out = run_bash_cmd("5\n2\n\n4\n11\n")
            in_table = False
            items = []

            for line in out.splitlines():
                if "#" in line and "Backup Name" in line and "Size" in line:
                    in_table = True
                    continue
                if in_table:
                    if line.startswith("---") or line.startswith("Total Backups:"):
                        if line.startswith("Total Backups:"):
                            in_table = False
                        continue
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) == 4:
                        items.append(parts)

            def update_ui():
                for it in items:
                    self.bak_tree.insert("", "end", values=it)
                self.set_status(f"Found {len(items)} backups.")

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def delete_selected_backup(self):
        sel = self.bak_tree.selection()
        if not sel:
            messagebox.showwarning("Select Backup", "Please select a backup from the list to delete.")
            return
        item_vals = self.bak_tree.item(sel[0], "values")
        b_idx = item_vals[0]
        b_name = item_vals[1]

        if not messagebox.askyesno("Confirm Deletion", f"Are you sure you want to permanently delete:\n\n{b_name}?"):
            return

        self.set_status(f"Deleting backup {b_name}...")
        def worker():
            run_bash_cmd(f"5\n3\n{b_idx}\ny\n\n4\n11\n")
            def on_done():
                messagebox.showinfo("Backup Deleted", f"Backup '{b_name}' has been deleted.")
                self.refresh_backup()
            self.dispatch(on_done)

        threading.Thread(target=worker, daemon=True).start()

    def build_auto_backup_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="Automatic Backup Configuration", style="PageTitle.TLabel").pack(side="left")

        status_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        status_card.pack(fill="x", pady=(0, 12))

        st_top = ttk.Frame(status_card, style="Card.TFrame")
        st_top.pack(fill="x", pady=(0, 6))
        ttk.Label(st_top, text="Automatic Backup Service", style="CardTitle.TLabel").pack(side="left")
        self.ab_status_badge = tk.Label(st_top, text="STATUS: --", font=("Helvetica", 11, "bold"), fg="#ffffff", bg="#64748b", padx=10, pady=3)
        self.ab_status_badge.pack(side="right")

        self.ab_last_lbl = ttk.Label(status_card, text="Last Backup: Never", style="Card.TLabel")
        self.ab_last_lbl.pack(anchor="w", pady=2)
        self.ab_cron_lbl = ttk.Label(status_card, text="Cron Schedule: Loading...", style="Card.TLabel", foreground=self.text_muted)
        self.ab_cron_lbl.pack(anchor="w", pady=2)

        cfg_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        cfg_card.pack(fill="x", pady=(0, 12))
        ttk.Label(cfg_card, text="⚙️ Schedule & Target Settings", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))

        p_row = ttk.Frame(cfg_card, style="Card.TFrame")
        p_row.pack(fill="x", pady=4)
        ttk.Label(p_row, text="Protected Directory:", width=18, style="Card.TLabel").pack(side="left")
        cfg = load_config()
        self.ab_pdir_var = tk.StringVar(value=cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))
        ttk.Entry(p_row, textvariable=self.ab_pdir_var, width=45).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(p_row, text="📂 Browse...", command=self.browse_auto_pdir).pack(side="left")

        i_row = ttk.Frame(cfg_card, style="Card.TFrame")
        i_row.pack(fill="x", pady=4)
        ttk.Label(i_row, text="Interval (minutes):", width=18, style="Card.TLabel").pack(side="left")
        self.ab_int_var = tk.StringVar(value=cfg.get("BACKUP_INTERVAL", "30"))
        ttk.Entry(i_row, textvariable=self.ab_int_var, width=12).pack(side="left", padx=(0, 8))
        ttk.Label(i_row, text="(e.g., 30 minutes, 60 minutes)", style="Card.TLabel", foreground=self.text_muted).pack(side="left")

        b_row = ttk.Frame(cfg_card, style="Card.TFrame")
        b_row.pack(fill="x", pady=4)
        ttk.Label(b_row, text="Backup Location:", width=18, style="Card.TLabel").pack(side="left")
        self.ab_bdir_var = tk.StringVar(value=cfg.get("BACKUP_DIR", DEFAULT_BACKUP_DIR))
        ttk.Entry(b_row, textvariable=self.ab_bdir_var, width=45).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(b_row, text="📂 Browse...", command=self.browse_auto_bdir).pack(side="left")

        btn_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        btn_card.pack(fill="x")
        ttk.Label(btn_card, text="🎮 Control Actions", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))

        btn_row = ttk.Frame(btn_card, style="Card.TFrame")
        btn_row.pack(fill="x")

        ttk.Button(btn_row, text="🟢 Enable Auto Backup", style="Primary.TButton", command=self.enable_auto_backup).pack(side="left", padx=(0, 8))
        ttk.Button(btn_row, text="🔴 Disable Auto Backup", command=self.disable_auto_backup).pack(side="left", padx=(0, 8))
        ttk.Button(btn_row, text="⚡ Run Auto Backup Now", command=self.run_auto_backup_now).pack(side="left", padx=(0, 8))
        ttk.Button(btn_row, text="💾 Save Settings", command=self.save_auto_backup_settings).pack(side="left")

        return page

    def browse_auto_pdir(self):
        d = filedialog.askdirectory(initialdir=self.ab_pdir_var.get() or BASE_DIR)
        if d:
            self.ab_pdir_var.set(d)

    def browse_auto_bdir(self):
        d = filedialog.askdirectory(initialdir=self.ab_bdir_var.get() or BASE_DIR)
        if d:
            self.ab_bdir_var.set(d)

    def refresh_auto_backup(self):
        self.set_status("Loading automatic backup settings...")
        cfg = load_config()
        self.ab_pdir_var.set(cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))
        self.ab_int_var.set(cfg.get("BACKUP_INTERVAL", "30"))
        self.ab_bdir_var.set(cfg.get("BACKUP_DIR", DEFAULT_BACKUP_DIR))
        self.ab_last_lbl.config(text=f"Last Auto Backup: {cfg.get('LAST_BACKUP', 'Never')}")

        is_enabled = cfg.get("AUTO_BACKUP_ENABLED") == "true"
        if is_enabled:
            self.ab_status_badge.config(text="ACTIVE (ON)", bg="#16a34a")
            interval = cfg.get("BACKUP_INTERVAL", "30")
            self.ab_cron_lbl.config(text=f"Scheduled every {interval} minute(s) via Crontab.")
        else:
            self.ab_status_badge.config(text="DISABLED (OFF)", bg="#dc2626")
            self.ab_cron_lbl.config(text="Service is inactive. Enable to schedule background crontab backups.")

        self.set_status("Automatic backup status loaded.")

    def enable_auto_backup(self):
        self.set_status("Enabling automatic backup via backend...")
        def worker():
            out = run_bash_cmd("6\n1\ny\n\n7\n11\n")
            def update_ui():
                if "Automatic backup successfully enabled!" in out or "already active" in out:
                    messagebox.showinfo("Auto Backup", "Automatic backup has been enabled and scheduled via crontab!")
                else:
                    messagebox.showinfo("Auto Backup", "Enabled automatic backup successfully.")
                self.refresh_auto_backup()

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def disable_auto_backup(self):
        self.set_status("Disabling automatic backup via backend...")
        def worker():
            run_bash_cmd("6\n2\n\n7\n11\n")
            def on_done():
                messagebox.showinfo("Auto Backup", "Automatic backup has been disabled.")
                self.refresh_auto_backup()
            self.dispatch(on_done)

        threading.Thread(target=worker, daemon=True).start()

    def run_auto_backup_now(self):
        self.set_status("Triggering immediate automatic backup...")
        def worker():
            run_bash_auto_backup()
            def on_done():
                messagebox.showinfo("Auto Backup", "Automatic backup executed successfully!")
                self.refresh_auto_backup()
            self.dispatch(on_done)

        threading.Thread(target=worker, daemon=True).start()

    def save_auto_backup_settings(self):
        pdir = self.ab_pdir_var.get().strip()
        bdir = self.ab_bdir_var.get().strip()
        int_val = self.ab_int_var.get().strip()

        if not pdir or not os.path.exists(pdir):
            messagebox.showerror("Error", f"Protected directory '{pdir}' does not exist.")
            return
        if not bdir:
            messagebox.showerror("Error", "Please provide a backup location.")
            return
        if not int_val.isdigit() or not (1 <= int(int_val) <= 1440):
            messagebox.showerror("Error", "Interval must be a valid number between 1 and 1440 minutes.")
            return

        self.set_status("Saving settings through Linux Guardian backend...")
        def worker():
            run_bash_cmd(f"6\n3\n{pdir}\n\n7\n11\n")
            run_bash_cmd(f"6\n4\n{int_val}\n\n7\n11\n")
            run_bash_cmd(f"10\n1\n{bdir}\n\n7\n11\n")

            def on_done():
                messagebox.showinfo("Settings Saved", "Automatic backup configuration saved successfully!")
                self.refresh_auto_backup()
            self.dispatch(on_done)

        threading.Thread(target=worker, daemon=True).start()

    def build_recovery_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="Recovery Center", style="PageTitle.TLabel").pack(side="left")

        sel_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        sel_card.pack(fill="x", pady=(0, 12))
        ttk.Label(sel_card, text="📦 Step 1: Select Backup to Restore", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))

        sel_row = ttk.Frame(sel_card, style="Card.TFrame")
        sel_row.pack(fill="x", pady=2)
        ttk.Label(sel_row, text="Available Backups:", style="Card.TLabel").pack(side="left", padx=(0, 8))
        self.rec_backup_combo = ttk.Combobox(sel_row, state="readonly", width=42)
        self.rec_backup_combo.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(sel_row, text="👁️ View Contents", command=self.view_recovery_contents).pack(side="left", padx=(0, 4))
        ttk.Button(sel_row, text="🔄 Refresh", command=self.refresh_recovery).pack(side="left")

        dest_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        dest_card.pack(fill="x", pady=(0, 12))
        ttk.Label(dest_card, text="🎯 Step 2: Destination Directory", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))

        dest_row = ttk.Frame(dest_card, style="Card.TFrame")
        dest_row.pack(fill="x", pady=2)
        ttk.Label(dest_row, text="Restore To:", style="Card.TLabel").pack(side="left", padx=(0, 8))
        cfg = load_config()
        self.rec_dest_var = tk.StringVar(value=cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))
        ttk.Entry(dest_row, textvariable=self.rec_dest_var, width=45).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(dest_row, text="📂 Browse...", command=self.browse_recovery_dest).pack(side="left", padx=(0, 8))
        ttk.Button(dest_row, text="🔄 Restore Backup", style="Primary.TButton", command=self.run_recovery).pack(side="left")

        prev_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        prev_card.pack(fill="both", expand=True)
        ttk.Label(prev_card, text="📋 Backup Contents Preview", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))

        self.rec_preview_text = scrolledtext.ScrolledText(prev_card, height=10, font=("Courier", 9), bg="#f1f5f9", fg=self.text_dark, relief="flat")
        self.rec_preview_text.pack(fill="both", expand=True)

        return page

    def browse_recovery_dest(self):
        d = filedialog.askdirectory(initialdir=self.rec_dest_var.get() or BASE_DIR)
        if d:
            self.rec_dest_var.set(d)

    def refresh_recovery(self):
        self.set_status("Loading backups for recovery...")
        cfg = load_config()
        if not self.rec_dest_var.get() or self.rec_dest_var.get() == DEFAULT_PROTECTED_DIR:
            self.rec_dest_var.set(cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))

        def worker():
            out = run_bash_cmd("7\n0\n\n11\n")
            backups = []
            for line in out.splitlines():
                m = re.search(r"^\s*(\d+)\)\s+(backup_\S+)", line)
                if m:
                    backups.append(m.group(2))

            def update_ui():
                self.recovery_backups_list = backups
                self.rec_backup_combo["values"] = backups
                if backups:
                    self.rec_backup_combo.current(0)
                    self.set_status(f"Found {len(backups)} backups for recovery.")
                else:
                    self.rec_backup_combo.set("")
                    self.set_status("No backups found.")

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def view_recovery_contents(self):
        sel = self.rec_backup_combo.get()
        if not sel:
            messagebox.showwarning("Select Backup", "Please select a backup to view contents.")
            return

        cfg = load_config()
        bpath = os.path.join(cfg.get("BACKUP_DIR", DEFAULT_BACKUP_DIR), sel)
        if not os.path.exists(bpath):
            messagebox.showerror("Error", f"Backup '{bpath}' not found.")
            return

        try:
            items = os.listdir(bpath)
            self.rec_preview_text.delete("1.0", tk.END)
            self.rec_preview_text.insert(tk.END, f"Contents of {sel} ({len(items)} items):\n")
            self.rec_preview_text.insert(tk.END, "-" * 60 + "\n")
            for it in sorted(items):
                full_it = os.path.join(bpath, it)
                t = "DIR " if os.path.isdir(full_it) else "FILE"
                sz = os.path.getsize(full_it) if os.path.isfile(full_it) else "-"
                self.rec_preview_text.insert(tk.END, f"[{t}] {it} ({sz} bytes)\n")
        except Exception as e:
            self.rec_preview_text.insert(tk.END, f"Error reading contents: {e}")

    def run_recovery(self):
        sel_idx = self.rec_backup_combo.current()
        sel_name = self.rec_backup_combo.get()
        dest_dir = self.rec_dest_var.get().strip()

        if sel_idx < 0 or not sel_name:
            messagebox.showerror("Error", "Please select a backup to restore.")
            return
        if not dest_dir:
            messagebox.showerror("Error", "Please provide a destination directory.")
            return
        if dest_dir == "/":
            messagebox.showerror("Error", "Cannot restore files directly to root filesystem (/).")
            return

        msg = f"WARNING: Existing files in '{dest_dir}' with identical names will be overwritten!\n\nAre you sure you want to proceed with recovery from '{sel_name}'?"
        if not messagebox.askyesno("Confirm Recovery", msg):
            return

        bash_choice = sel_idx + 1
        self.set_status(f"Restoring {sel_name} to {dest_dir}...")

        def worker():
            out = run_bash_cmd(f"7\n{bash_choice}\n{dest_dir}\ny\n\n11\n")
            success = "Success: Files restored successfully" in out

            def update_ui():
                if success:
                    messagebox.showinfo("Recovery Complete", f"Files restored successfully to '{dest_dir}'!")
                else:
                    messagebox.showerror("Recovery Failed", "Failed to restore backup files. Check permissions.")
                self.set_status("Recovery finished.")

            self.dispatch(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def build_logs_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="Activity Logs", style="PageTitle.TLabel").pack(side="left")

        ctrl_frame = ttk.Frame(page, style="Card.TFrame", padding=10)
        ctrl_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(ctrl_frame, text="🔍 Filter:", style="Card.TLabel").pack(side="left", padx=(0, 6))
        self.log_filter_var = tk.StringVar()
        self.log_filter_var.trace_add("write", lambda *args: self.filter_logs())
        ttk.Entry(ctrl_frame, textvariable=self.log_filter_var, width=25).pack(side="left", padx=(0, 12))

        ttk.Button(ctrl_frame, text="🔄 Refresh Logs", command=self.refresh_logs).pack(side="left", padx=(0, 6))
        ttk.Button(ctrl_frame, text="🗑️ Clear Activity Log", command=self.clear_logs).pack(side="left")

        viewer_card = ttk.Frame(page, style="Card.TFrame", padding=10)
        viewer_card.pack(fill="both", expand=True)

        self.logs_text = scrolledtext.ScrolledText(viewer_card, font=("Courier", 9), bg="#0f172a", fg="#38bdf8", insertbackground="#38bdf8", relief="flat")
        self.logs_text.pack(fill="both", expand=True)

        return page

    def refresh_logs(self):
        self.set_status("Loading activity logs...")
        self.all_log_lines = []
        if os.path.exists(LOG_FILE):
            try:
                with open(LOG_FILE, "r") as f:
                    self.all_log_lines = [l.strip() for l in f if l.strip()]
            except Exception:
                pass
        self.filter_logs()
        self.set_status(f"Loaded {len(self.all_log_lines)} log entries.")

    def filter_logs(self):
        term = self.log_filter_var.get().strip().lower()
        self.logs_text.delete("1.0", tk.END)
        lines_to_show = self.all_log_lines
        if term:
            lines_to_show = [l for l in self.all_log_lines if term in l.lower()]
        if lines_to_show:
            self.logs_text.insert(tk.END, "\n".join(lines_to_show))
            self.logs_text.see(tk.END)
        else:
            self.logs_text.insert(tk.END, "No matching activity log entries found.")

    def clear_logs(self):
        if messagebox.askyesno("Confirm Clear Logs", "Are you sure you want to clear the entire activity log?"):
            run_bash_cmd("8\n2\ny\n\n3\n11\n")
            messagebox.showinfo("Logs Cleared", "Activity log file has been cleared.")
            self.refresh_logs()

    def build_reports_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="Report Generator", style="PageTitle.TLabel").pack(side="left")
        ttk.Button(header_frame, text="📑 Generate New Report", style="Primary.TButton", command=self.run_generate_report).pack(side="right")

        main_pane = ttk.Frame(page)
        main_pane.pack(fill="both", expand=True)
        main_pane.columnconfigure(0, weight=1)
        main_pane.columnconfigure(1, weight=2)
        main_pane.rowconfigure(0, weight=1)

        left_card = ttk.Frame(main_pane, style="Card.TFrame", padding=10)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        ttk.Label(left_card, text="📁 Generated Reports", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))
        self.reports_listbox = tk.Listbox(left_card, font=("Helvetica", 10), bg="#f8fafc", fg=self.text_dark, selectmode="browse")
        self.reports_listbox.pack(fill="both", expand=True, pady=(0, 6))
        self.reports_listbox.bind("<<ListboxSelect>>", self.on_select_report)

        r_btn_row = ttk.Frame(left_card, style="Card.TFrame")
        r_btn_row.pack(fill="x")
        ttk.Button(r_btn_row, text="🔄 Refresh List", command=self.refresh_reports).pack(side="left", fill="x", expand=True)

        right_card = ttk.Frame(main_pane, style="Card.TFrame", padding=10)
        right_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        ttk.Label(right_card, text="📄 Report Content", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))
        self.report_view_text = scrolledtext.ScrolledText(right_card, font=("Courier", 9), bg="#f1f5f9", fg=self.text_dark, relief="flat")
        self.report_view_text.pack(fill="both", expand=True)

        return page

    def refresh_reports(self):
        self.set_status("Loading reports list...")
        self.reports_listbox.delete(0, tk.END)
        self.report_files = []
        if os.path.exists(REPORTS_DIR):
            files = [f for f in os.listdir(REPORTS_DIR) if f.startswith("report_") and f.endswith(".txt")]
            files.sort(reverse=True)
            self.report_files = files
            for f in files:
                self.reports_listbox.insert(tk.END, f)
        if self.report_files:
            self.reports_listbox.select_set(0)
            self.on_select_report(None)
            self.set_status(f"Found {len(self.report_files)} reports.")
        else:
            self.report_view_text.delete("1.0", tk.END)
            self.report_view_text.insert(tk.END, "No reports generated yet. Click 'Generate New Report' to create one.")
            self.set_status("No reports found.")

    def on_select_report(self, event):
        sel = self.reports_listbox.curselection()
        if not sel:
            return
        fname = self.report_files[sel[0]]
        fpath = os.path.join(REPORTS_DIR, fname)
        if os.path.exists(fpath):
            try:
                with open(fpath, "r") as f:
                    content = f.read()
                self.report_view_text.delete("1.0", tk.END)
                self.report_view_text.insert(tk.END, content)
                self.set_status(f"Viewing {fname}")
            except Exception as e:
                self.report_view_text.insert(tk.END, f"Error reading report: {e}")

    def run_generate_report(self):
        self.set_status("Generating system report via backend...")
        def worker():
            out = run_bash_cmd("9\n\n11\n")
            def on_done():
                messagebox.showinfo("Report Generated", "System report generated successfully!")
                self.refresh_reports()
            self.dispatch(on_done)

        threading.Thread(target=worker, daemon=True).start()

    def build_settings_page(self):
        page = ttk.Frame(self.content_area)

        header_frame = ttk.Frame(page)
        header_frame.pack(fill="x", pady=(0, 15))
        ttk.Label(header_frame, text="Guardian Settings", style="PageTitle.TLabel").pack(side="left")

        cfg_card = ttk.Frame(page, style="Card.TFrame", padding=16)
        cfg_card.pack(fill="x", pady=(0, 15))
        ttk.Label(cfg_card, text="⚙️ Configuration Parameters", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 12))

        b_row = ttk.Frame(cfg_card, style="Card.TFrame")
        b_row.pack(fill="x", pady=6)
        ttk.Label(b_row, text="Backup Location:", width=20, style="Card.TLabel").pack(side="left")
        cfg = load_config()
        self.set_bdir_var = tk.StringVar(value=cfg.get("BACKUP_DIR", DEFAULT_BACKUP_DIR))
        ttk.Entry(b_row, textvariable=self.set_bdir_var, width=45).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(b_row, text="📂 Browse...", command=self.browse_settings_bdir).pack(side="left")

        p_row = ttk.Frame(cfg_card, style="Card.TFrame")
        p_row.pack(fill="x", pady=6)
        ttk.Label(p_row, text="Protected Directory:", width=20, style="Card.TLabel").pack(side="left")
        self.set_pdir_var = tk.StringVar(value=cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))
        ttk.Entry(p_row, textvariable=self.set_pdir_var, width=45).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(p_row, text="📂 Browse...", command=self.browse_settings_pdir).pack(side="left")

        i_row = ttk.Frame(cfg_card, style="Card.TFrame")
        i_row.pack(fill="x", pady=6)
        ttk.Label(i_row, text="Backup Interval (min):", width=20, style="Card.TLabel").pack(side="left")
        self.set_int_var = tk.StringVar(value=cfg.get("BACKUP_INTERVAL", "30"))
        ttk.Entry(i_row, textvariable=self.set_int_var, width=12).pack(side="left")

        a_row = ttk.Frame(cfg_card, style="Card.TFrame")
        a_row.pack(fill="x", pady=6)
        ttk.Label(a_row, text="Automatic Backup:", width=20, style="Card.TLabel").pack(side="left")
        self.set_auto_var = tk.BooleanVar(value=cfg.get("AUTO_BACKUP_ENABLED") == "true")
        ttk.Checkbutton(a_row, text="Enable scheduled automatic backup", variable=self.set_auto_var).pack(side="left")

        btn_card = ttk.Frame(page, style="Card.TFrame", padding=16)
        btn_card.pack(fill="x")

        ttk.Button(btn_card, text="💾 Save Settings", style="Primary.TButton", command=self.save_guardian_settings).pack(side="left", padx=(0, 10))
        ttk.Button(btn_card, text="🔄 Reset Settings to Default", command=self.reset_settings).pack(side="left")

        return page

    def browse_settings_bdir(self):
        d = filedialog.askdirectory(initialdir=self.set_bdir_var.get() or BASE_DIR)
        if d:
            self.set_bdir_var.set(d)

    def browse_settings_pdir(self):
        d = filedialog.askdirectory(initialdir=self.set_pdir_var.get() or BASE_DIR)
        if d:
            self.set_pdir_var.set(d)

    def refresh_settings(self):
        self.set_status("Loading configuration...")
        cfg = load_config()
        self.set_bdir_var.set(cfg.get("BACKUP_DIR", DEFAULT_BACKUP_DIR))
        self.set_pdir_var.set(cfg.get("PROTECTED_DIR", DEFAULT_PROTECTED_DIR))
        self.set_int_var.set(cfg.get("BACKUP_INTERVAL", "30"))
        self.set_auto_var.set(cfg.get("AUTO_BACKUP_ENABLED") == "true")
        self.set_status("Configuration loaded.")

    def save_guardian_settings(self):
        bdir = self.set_bdir_var.get().strip()
        pdir = self.set_pdir_var.get().strip()
        int_val = self.set_int_var.get().strip()
        auto_enabled = self.set_auto_var.get()

        if not bdir:
            messagebox.showerror("Error", "Backup location cannot be empty.")
            return
        if not pdir or not os.path.exists(pdir):
            messagebox.showerror("Error", f"Protected directory '{pdir}' does not exist.")
            return
        if not int_val.isdigit() or not (1 <= int(int_val) <= 1440):
            messagebox.showerror("Error", "Interval must be between 1 and 1440 minutes.")
            return

        self.set_status("Saving configuration via Linux Guardian backend...")
        def worker():
            run_bash_cmd(f"10\n1\n{bdir}\n\n7\n11\n")
            run_bash_cmd(f"10\n2\n{pdir}\n\n7\n11\n")
            run_bash_cmd(f"10\n5\n{int_val}\n\n7\n11\n")

            if auto_enabled:
                run_bash_cmd("10\n3\ny\n\n7\n11\n")
            else:
                run_bash_cmd("10\n4\n\n7\n11\n")

            def on_done():
                messagebox.showinfo("Settings Saved", "Guardian configuration saved successfully!")
                self.refresh_settings()
            self.dispatch(on_done)

        threading.Thread(target=worker, daemon=True).start()

    def reset_settings(self):
        if not messagebox.askyesno("Confirm Reset", "Are you sure you want to reset all settings to defaults?"):
            return

        self.set_status("Resetting settings via backend...")
        def worker():
            run_bash_cmd("10\n6\ny\n\n7\n11\n")
            def on_done():
                messagebox.showinfo("Reset Complete", "All settings have been reset to defaults.")
                self.refresh_settings()
            self.dispatch(on_done)

        threading.Thread(target=worker, daemon=True).start()

def main():
    root = tk.Tk()
    app = LinuxGuardianApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
