import tkinter as tk
from tkinter import ttk
from datetime import datetime

from create_db import create_database
from db_manager import db_connection, get_connection
# ── COLOURS (dark theme) ──────────────────────────────────────────────────────
BG           = "#0F0F0F"
SURFACE      = "#1A1A1A"
SURF2        = "#111111"
BORDER       = "#2A2A2A"
PRIMARY      = "#1e3a5f"
PRIMARY_MID  = "#2a4f82"
PRIMARY_LT   = "#1a2a3a"
ACCENT       = "#38BDF8"
ACCENT_HOV   = "#0ea5e9"
TEXT         = "#F1F5F9"
MUTED        = "#94A3B8"
SUBTLE       = "#64748B"
SUCCESS      = "#22C55E"
SUCCESS_BG   = "#052e16"
SUCCESS_BD   = "#166534"
WARNING      = "#F59E0B"
WARNING_BG   = "#1c1208"
DANGER       = "#EF4444"
DANGER_BG    = "#1f0707"
DANGER_BD    = "#7f1d1d"


def pct_color(pct):
    if pct >= 75: return SUCCESS
    if pct >= 50: return WARNING
    return DANGER

def pct_bg(pct):
    if pct >= 75: return SUCCESS_BG
    if pct >= 50: return WARNING_BG
    return DANGER_BG

def pct_bd(pct):
    if pct >= 75: return SUCCESS_BD
    if pct >= 50: return "#92400e"
    return DANGER_BD


def draw_arc(canvas, pct, w=100, h=100):
    canvas.delete("all")
    pad = 10
    canvas.create_oval(pad, pad, w-pad, h-pad,
                       outline="#2A2A2A", width=8)
    color = pct_color(pct)
    extent = -360 * (pct / 100)
    canvas.create_arc(pad, pad, w-pad, h-pad,
                      start=90, extent=extent,
                      outline=color, width=8, style="arc")
    canvas.create_text(w//2, h//2 - 7,
                       text=f"{pct:.1f}%",
                       font=("Segoe UI", 13, "bold"),
                       fill=color)
    canvas.create_text(w//2, h//2 + 10,
                       text="attendance",
                       font=("Segoe UI", 7),
                       fill=SUBTLE)


# ── MAIN CLASS ────────────────────────────────────────────────────────────────
class StudentAttendanceViewer(tk.Toplevel):

    def __init__(self, master=None):
        super().__init__(master)
        create_database()
        self.title("Student Attendance Portal — FaceAttend")
        self.resizable(False, False)
        self.configure(bg=BG)
        self._build_login()

    def _center(self, w, h):
        self.update_idletasks()
        x = (self.winfo_screenwidth()  - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _clear(self):
        for w in self.winfo_children():
            w.destroy()

    # ── LOGIN SCREEN ──────────────────────────────────────────────────────────
    def _build_login(self):
        self._clear()
        self._center(440, 480)

        # top navy bar
        topbar = tk.Frame(self, bg=PRIMARY, height=56)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)
        tb_inner = tk.Frame(topbar, bg=PRIMARY)
        tb_inner.pack(fill="both", expand=True, padx=20)

        brand = tk.Frame(tb_inner, bg=PRIMARY)
        brand.pack(side="left", fill="y")
        tk.Label(brand, text="📷", bg=PRIMARY,
                 font=("Segoe UI", 14)).pack(side="left", pady=14)
        tk.Label(brand, text="  FaceAttend", bg=PRIMARY, fg="white",
                 font=("Segoe UI", 12, "bold")).pack(side="left")

        # accent line
        tk.Frame(self, bg=ACCENT, height=3).pack(fill="x")

        # grid bg pattern
        grid_canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        grid_canvas.place(x=0, y=59, relwidth=1, relheight=1)
        self.after(10, lambda: self._draw_grid(grid_canvas))

        # content
        content = tk.Frame(self, bg=BG)
        content.pack(fill="both", expand=True)

        tk.Frame(content, bg=BG, height=30).pack()

        # icon mark
        ic = tk.Canvas(content, width=60, height=60,
                        bg=BG, highlightthickness=0)
        ic.pack()
        ic.create_rectangle(0, 0, 60, 60, fill=PRIMARY, outline="")
        ic.create_text(30, 30, text="🎓", font=("Segoe UI", 22))

        tk.Label(content, text="Student Attendance Portal",
                 bg=BG, fg=TEXT,
                 font=("Segoe UI", 15, "bold")).pack(pady=(10, 2))
        tk.Label(content, text="Enter your Enrollment ID to check your attendance",
                 bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack()

        tk.Frame(content, bg=BG, height=22).pack()

        # card
        card = tk.Frame(content, bg=SURFACE,
                        highlightbackground=BORDER,
                        highlightthickness=1)
        card.pack(padx=44, fill="x")

        inner = tk.Frame(card, bg=SURFACE, padx=32, pady=28)
        inner.pack(fill="x")

        tk.Label(inner, text="ENROLLMENT ID",
                 bg=SURFACE, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 6))

        # input wrap
        self._entry_wrap = tk.Frame(inner, bg=SURF2,
                                     highlightbackground=BORDER,
                                     highlightthickness=2)
        self._entry_wrap.pack(fill="x")

        ico_lbl = tk.Label(self._entry_wrap, text="🔍",
                            bg=PRIMARY_LT, fg=ACCENT,
                            font=("Segoe UI", 10),
                            padx=10, pady=8)
        ico_lbl.pack(side="left")

        self.id_entry = tk.Entry(self._entry_wrap,
                                  bg=SURF2, fg=TEXT,
                                  insertbackground=ACCENT,
                                  font=("Segoe UI", 11),
                                  bd=0)
        self.id_entry.pack(side="left", fill="x", expand=True,
                            ipady=8, padx=(6, 10))
        self.id_entry.focus()
        self.id_entry.bind("<Return>",   lambda e: self._lookup())
        self.id_entry.bind("<FocusIn>",  lambda e: self._entry_wrap.config(highlightbackground=ACCENT))
        self.id_entry.bind("<FocusOut>", lambda e: self._entry_wrap.config(highlightbackground=BORDER))

        self.error_lbl = tk.Label(inner, text="",
                                   bg=SURFACE, fg=DANGER,
                                   font=("Segoe UI", 8))
        self.error_lbl.pack(anchor="w", pady=(6, 0))

        tk.Frame(inner, bg=SURFACE, height=6).pack()

        # button
        btn = tk.Button(inner,
                         text="Check Attendance  →",
                         command=self._lookup,
                         bg=PRIMARY, fg="white",
                         font=("Segoe UI", 10, "bold"),
                         bd=0, cursor="hand2",
                         pady=11,
                         activebackground=ACCENT_HOV,
                         activeforeground="white",
                         relief="flat")
        btn.pack(fill="x")
        btn.bind("<Enter>", lambda e: btn.config(bg=ACCENT_HOV))
        btn.bind("<Leave>", lambda e: btn.config(bg=PRIMARY))

        tk.Frame(content, bg=BG, height=18).pack()

        # shield badge
        badge = tk.Frame(content, bg=PRIMARY_LT, padx=12, pady=5)
        badge.pack()
        tk.Label(badge, text="🛡  GCU Faisalabad — Department of Information Technology",
                 bg=PRIMARY_LT, fg=ACCENT,
                 font=("Segoe UI", 8, "bold")).pack()

    def _draw_grid(self, canvas):
        canvas.update_idletasks()
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        step = 32
        color = "#1a1a1a"
        for x in range(0, w, step):
            canvas.create_line(x, 0, x, h, fill=color)
        for y in range(0, h, step):
            canvas.create_line(0, y, w, y, fill=color)
        canvas.lower("all")

    # ── LOOKUP ────────────────────────────────────────────────────────────────
    def _lookup(self):
        enroll = self.id_entry.get().strip()
        if not enroll:
            self.error_lbl.config(text="⚠  Please enter your Enrollment ID")
            return

        conn = get_connection()
        cur  = conn.cursor()
        cur.execute("SELECT name FROM students WHERE enrollment=?", (enroll,))
        row = cur.fetchone()

        if not row:
            conn.close()
            self.error_lbl.config(text="❌  Enrollment ID not found. Try again.")
            self.id_entry.delete(0, "end")
            return

        name = row[0]
        cur.execute("SELECT COUNT(DISTINCT date) FROM attendance")
        total = cur.fetchone()[0] or 0
        cur.execute("SELECT COUNT(*) FROM attendance WHERE enrollment=?", (enroll,))
        attended = cur.fetchone()[0]
        cur.execute("""SELECT date, time FROM attendance
                       WHERE enrollment=?
                       ORDER BY date DESC, time DESC""", (enroll,))
        records = cur.fetchall()

        cur.execute("SELECT COUNT(*) FROM leaves WHERE enrollment=? AND approved=1", (enroll,))
        approved_leaves = cur.fetchone()[0]
        cur.execute("""SELECT leave_date, reason, approved FROM leaves
                       WHERE enrollment=? ORDER BY leave_date DESC""", (enroll,))
        leave_records = cur.fetchall()
        conn.close()

        effective_total = max(total - approved_leaves, 0)
        pct    = round((attended / effective_total) * 100, 1) if effective_total else 0
        absent = max(effective_total - attended, 0)
        self._build_result(enroll, name, total, attended, absent, pct,
                           records, approved_leaves, leave_records)

    # ── RESULT SCREEN ─────────────────────────────────────────────────────────
    def _build_result(self, enroll, name, total, attended, absent, pct,
                      records, approved_leaves=0, leave_records=None):
        self._clear()
        self._center(500, 640)

        color    = pct_color(pct)
        color_bg = pct_bg(pct)
        color_bd = pct_bd(pct)

        # topbar
        topbar = tk.Frame(self, bg=PRIMARY, height=56)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)
        tb = tk.Frame(topbar, bg=PRIMARY)
        tb.pack(fill="both", expand=True, padx=20)

        tk.Label(tb, text="📷  FaceAttend", bg=PRIMARY, fg="white",
                 font=("Segoe UI", 12, "bold")).pack(side="left", pady=14)

        # FIX: Replaced #ffffff1a and #ffffff33 with valid Tkinter colors
        back_btn = tk.Label(tb, text="← Back",
                             bg=PRIMARY_MID, fg="white",
                             font=("Segoe UI", 8, "bold"),
                             padx=12, pady=5, cursor="hand2")
        back_btn.pack(side="right", pady=12)
        back_btn.bind("<Button-1>", lambda e: self._build_login())
        back_btn.bind("<Enter>",    lambda e: back_btn.config(bg=ACCENT_HOV, fg="white"))
        back_btn.bind("<Leave>",    lambda e: back_btn.config(bg=PRIMARY_MID, fg="white"))

        # accent line
        tk.Frame(self, bg=color, height=3).pack(fill="x")

        # profile card
        prof = tk.Frame(self, bg=SURFACE,
                         highlightbackground=BORDER,
                         highlightthickness=1)
        prof.pack(fill="x", padx=20, pady=(18, 0))

        prof_inner = tk.Frame(prof, bg=SURFACE, padx=20, pady=18)
        prof_inner.pack(fill="x")

        gauge = tk.Canvas(prof_inner, width=100, height=100,
                           bg=SURFACE, highlightthickness=0)
        gauge.pack(side="left", padx=(0, 18))
        draw_arc(gauge, pct)

        info = tk.Frame(prof_inner, bg=SURFACE)
        info.pack(side="left", fill="x", expand=True)

        tk.Label(info, text=name,
                 bg=SURFACE, fg=TEXT,
                 font=("Segoe UI", 16, "bold"),
                 anchor="w").pack(fill="x")
        tk.Label(info, text=f"Enrollment ID:  {enroll}",
                 bg=SURFACE, fg=MUTED,
                 font=("Segoe UI", 9),
                 anchor="w").pack(fill="x", pady=(2, 10))

        status_txt = "✓  Eligible for Exam" if pct >= 75 else "⚠  Attendance Shortage"
        pill = tk.Frame(info, bg=color_bg,
                         highlightbackground=color_bd,
                         highlightthickness=1,
                         padx=10, pady=5)
        pill.pack(anchor="w")
        tk.Label(pill, text=status_txt,
                 bg=color_bg, fg=color,
                 font=("Segoe UI", 9, "bold")).pack()

        # stat chips
        chips_wrap = tk.Frame(self, bg=BG)
        chips_wrap.pack(fill="x", padx=20, pady=(12, 0))

        for val, lbl, fg, bg2, bd2 in [
            (str(total),           "Total Classes",    ACCENT,   PRIMARY_LT,  BORDER),
            (str(attended),        "Classes Attended", SUCCESS,  SUCCESS_BG,  SUCCESS_BD),
            (str(absent),          "Classes Absent",   DANGER,   DANGER_BG,   DANGER_BD),
            (str(approved_leaves), "Approved Leaves",  WARNING,  WARNING_BG,  "#92400e"),
        ]:
            chip = tk.Frame(chips_wrap, bg=bg2,
                             highlightbackground=bd2,
                             highlightthickness=1,
                             padx=10, pady=10)
            chip.pack(side="left", expand=True, fill="x", padx=(0, 10))
            tk.Label(chip, text=val,
                     bg=bg2, fg=fg,
                     font=("Segoe UI", 18, "bold")).pack()
            tk.Label(chip, text=lbl,
                     bg=bg2, fg=MUTED,
                     font=("Segoe UI", 8)).pack()

        # shortage warning
        if pct < 75:
            effective_total = max(total - approved_leaves, 0)
            needed = max(0, int((0.75 * effective_total - attended) / 0.25) + 1) if effective_total > 0 else 0
            warn = tk.Frame(self, bg=DANGER_BG,
                             highlightbackground=DANGER_BD,
                             highlightthickness=1)
            warn.pack(fill="x", padx=20, pady=(10, 0))
            tk.Label(warn,
                     text=f"  ⚠  You need to attend {needed} more consecutive class(es) to become eligible.",
                     bg=DANGER_BG, fg=DANGER,
                     font=("Segoe UI", 8, "bold"),
                     pady=9).pack(anchor="w")

        # table section
        table_card = tk.Frame(self, bg=SURFACE,
                               highlightbackground=BORDER,
                               highlightthickness=1)
        table_card.pack(fill="both", expand=True, padx=20, pady=(12, 16))

        th = tk.Frame(table_card, bg=SURF2,
                       highlightbackground=BORDER,
                       highlightthickness=1)
        th.pack(fill="x")
        th_inner = tk.Frame(th, bg=SURF2, padx=16, pady=10)
        th_inner.pack(fill="x")
        tk.Label(th_inner, text="Attendance History",
                 bg=SURF2, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Label(th_inner, text=f"{len(records)} record(s)",
                 bg=SURF2, fg=SUBTLE,
                 font=("Segoe UI", 8)).pack(side="right")

        # treeview dark style
        style = ttk.Style()
        style.theme_use("default")
        style.configure("D.Treeview",
                        background=SURFACE,
                        foreground=TEXT,
                        fieldbackground=SURFACE,
                        rowheight=32,
                        font=("Segoe UI", 9),
                        borderwidth=0)
        style.configure("D.Treeview.Heading",
                        background=SURF2,
                        foreground=ACCENT,
                        font=("Segoe UI", 8, "bold"),
                        relief="flat")
        style.map("D.Treeview",
                  background=[("selected", PRIMARY_LT)],
                  foreground=[("selected", ACCENT)])

        wrap = tk.Frame(table_card, bg=SURFACE)
        wrap.pack(fill="both", expand=True)

        vsb = ttk.Scrollbar(wrap, orient="vertical")
        tree = ttk.Treeview(wrap,
                             columns=("#", "Date", "Day", "Time"),
                             show="headings",
                             style="D.Treeview",
                             yscrollcommand=vsb.set,
                             height=7)
        vsb.config(command=tree.yview)
        vsb.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)

        tree.heading("#",    text="#")
        tree.heading("Date", text="Date")
        tree.heading("Day",  text="Day")
        tree.heading("Time", text="Time Marked")
        tree.column("#",    width=35,  anchor="center")
        tree.column("Date", width=120, anchor="center")
        tree.column("Day",  width=110, anchor="center")
        tree.column("Time", width=110, anchor="center")

        if records:
            for i, (date, time_) in enumerate(records, 1):
                try:
                    day = datetime.strptime(date, "%Y-%m-%d").strftime("%A")
                except Exception:
                    day = ""
                tag = "even" if i % 2 == 0 else "odd"
                tree.insert("", "end",
                             values=(i, date, day, time_), tags=(tag,))
            tree.tag_configure("odd",  background=SURFACE)
            tree.tag_configure("even", background=SURF2)
        else:
            tree.insert("", "end",
                         values=("—", "No records found", "", "—"))

        # ── LEAVES TABLE ──────────────────────────────────────────────────────
        leave_records = leave_records or []
        leave_card = tk.Frame(self, bg=SURFACE,
                              highlightbackground=BORDER,
                              highlightthickness=1)
        leave_card.pack(fill="x", padx=20, pady=(0, 16))

        lh = tk.Frame(leave_card, bg=SURF2,
                      highlightbackground=BORDER,
                      highlightthickness=1)
        lh.pack(fill="x")
        lh_inner = tk.Frame(lh, bg=SURF2, padx=16, pady=10)
        lh_inner.pack(fill="x")
        tk.Label(lh_inner, text="📅  Leave Records",
                 bg=SURF2, fg=WARNING,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Label(lh_inner, text=f"{len(leave_records)} leave(s)",
                 bg=SURF2, fg=SUBTLE,
                 font=("Segoe UI", 8)).pack(side="right")

        style2 = ttk.Style()
        style2.configure("L.Treeview",
                         background=SURFACE, foreground=TEXT,
                         fieldbackground=SURFACE, rowheight=30,
                         font=("Segoe UI", 9), borderwidth=0)
        style2.configure("L.Treeview.Heading",
                         background=SURF2, foreground=WARNING,
                         font=("Segoe UI", 8, "bold"), relief="flat")
        style2.map("L.Treeview",
                   background=[("selected", PRIMARY_LT)],
                   foreground=[("selected", WARNING)])

        lwrap = tk.Frame(leave_card, bg=SURFACE)
        lwrap.pack(fill="x")

        lvsb = ttk.Scrollbar(lwrap, orient="vertical")
        ltree = ttk.Treeview(lwrap,
                              columns=("#", "Date", "Reason", "Status"),
                              show="headings",
                              style="L.Treeview",
                              yscrollcommand=lvsb.set,
                              height=min(len(leave_records), 4) if leave_records else 2)
        lvsb.config(command=ltree.yview)
        lvsb.pack(side="right", fill="y")
        ltree.pack(side="left", fill="x", expand=True)

        ltree.heading("#",      text="#")
        ltree.heading("Date",   text="Leave Date")
        ltree.heading("Reason", text="Reason")
        ltree.heading("Status", text="Status")
        ltree.column("#",      width=35,  anchor="center")
        ltree.column("Date",   width=110, anchor="center")
        ltree.column("Reason", width=180, anchor="w")
        ltree.column("Status", width=110, anchor="center")

        if leave_records:
            for i, (ldate, reason, approved) in enumerate(leave_records, 1):
                status = "✓ Approved" if approved else "✗ Not Approved"
                tag = "lapp" if approved else "lrej"
                ltree.insert("", "end",
                              values=(i, ldate, reason or "—", status),
                              tags=(tag,))
            ltree.tag_configure("lapp", foreground=SUCCESS)
            ltree.tag_configure("lrej", foreground=DANGER)
        else:
            ltree.insert("", "end", values=("—", "No leave records", "", "—"))


# ── ENTRY POINTS ─────────────────────────────────────────────────────────────
def show_profiles():
    win = StudentAttendanceViewer()
    win.mainloop()

def show_attendance_percentage():
    show_profiles()

if __name__ == "__main__":
    show_profiles()