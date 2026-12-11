import tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime
import csv

from db_manager import create_database, get_connection, verify_password

create_database()

# ─────────────────────────── THEME ───────────────────────────
C = {
    "bg":           "#F0F4FF",
    "card":         "#FFFFFF",
    "primary":      "#2563EB",
    "primary_dark": "#1D4ED8",
    "primary_light":"#EFF6FF",
    "secondary":    "#F8FAFC",
    "text":         "#1E293B",
    "text_muted":   "#64748B",
    "success":      "#10B981",
    "success_bg":   "#ECFDF5",
    "danger":       "#EF4444",
    "danger_bg":    "#FEF2F2",
    "warning":      "#F59E0B",
    "warning_bg":   "#FFFBEB",
    "border":       "#E2E8F0",
    "sidebar":      "#1E3A8A",
    "sidebar_text": "#BFDBFE",
    "sidebar_active":"#2563EB",
    "hover":        "#DBEAFE",
}

FONT_H1    = ("Helvetica", 20, "bold")
FONT_H2    = ("Helvetica", 15, "bold")
FONT_H3    = ("Helvetica", 12, "bold")
FONT_BODY  = ("Helvetica", 11)
FONT_SMALL = ("Helvetica", 10)
FONT_MONO  = ("Courier", 11)

# ─────────────────────────── HELPERS ───────────────────────────

def load_credentials():
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("SELECT username, password FROM credentials LIMIT 1")
    row = cur.fetchone()
    conn.close()
    return row if row else (None, None)


def rounded_rect(canvas, x1, y1, x2, y2, r=10, **kwargs):
    """Draw a rounded rectangle on a canvas."""
    canvas.create_arc(x1, y1, x1+2*r, y1+2*r, start=90,  extent=90,  style="pieslice", **kwargs)
    canvas.create_arc(x2-2*r, y1, x2, y1+2*r, start=0,   extent=90,  style="pieslice", **kwargs)
    canvas.create_arc(x1, y2-2*r, x1+2*r, y2, start=180, extent=90,  style="pieslice", **kwargs)
    canvas.create_arc(x2-2*r, y2-2*r, x2, y2, start=270, extent=90,  style="pieslice", **kwargs)
    canvas.create_rectangle(x1+r, y1, x2-r, y2, **kwargs)
    canvas.create_rectangle(x1, y1+r, x2, y2-r, **kwargs)


# ─────────────────────────── CUSTOM WIDGETS ───────────────────────────

class ModernEntry(tk.Frame):
    def __init__(self, parent, placeholder="", show="", **kwargs):
        super().__init__(parent, bg=C["card"], bd=0)
        self.placeholder = placeholder
        self.show_char   = show
        self.focused     = False

        self.canvas = tk.Canvas(self, height=48, bg=C["card"], bd=0, highlightthickness=0)
        self.canvas.pack(fill="x")

        self.entry = tk.Entry(
            self.canvas,
            font=FONT_BODY,
            fg=C["text_muted"],
            bg=C["secondary"],
            bd=0,
            highlightthickness=0,
            insertbackground=C["primary"],
        )
        self.canvas.create_window(0, 0, anchor="nw", window=self.entry, width=340, height=44)
        self.entry.config(show="" if not show else "")

        self.entry.insert(0, placeholder)
        self.entry.bind("<FocusIn>",  self._on_focus)
        self.entry.bind("<FocusOut>", self._on_blur)

        self._draw_border(C["border"])
        self.entry.place(x=16, y=12, width=308, height=24)

        self._is_placeholder = True

    def _draw_border(self, color):
        self.canvas.delete("border")
        w, h = 340, 48
        r = 8
        self.canvas.create_rectangle(0, 0, w, h, fill=C["secondary"], outline="", tags="border")
        self.canvas.create_rectangle(0, h-2, w, h, fill=color, outline="", tags="border")

    def _on_focus(self, e):
        if self._is_placeholder:
            self.entry.delete(0, tk.END)
            self.entry.config(fg=C["text"], show=self.show_char)
            self._is_placeholder = False
        self._draw_border(C["primary"])

    def _on_blur(self, e):
        if not self.entry.get():
            self.entry.config(fg=C["text_muted"], show="")
            self.entry.insert(0, self.placeholder)
            self._is_placeholder = True
        self._draw_border(C["border"])

    def get(self):
        if self._is_placeholder:
            return ""
        return self.entry.get()

    def insert(self, idx, val):
        if self._is_placeholder:
            self.entry.delete(0, tk.END)
            self.entry.config(fg=C["text"], show=self.show_char)
            self._is_placeholder = False
        self.entry.insert(idx, val)


class ModernButton(tk.Canvas):
    def __init__(self, parent, text="", command=None, style="primary",
                 width=200, height=44, **kwargs):
        super().__init__(parent, width=width, height=height,
                         bd=0, highlightthickness=0, bg=parent["bg"] if hasattr(parent,"__getitem__") else C["bg"])
        self.text    = text
        self.command = command
        self.style   = style
        self.w       = width
        self.h       = height

        self._colors = {
            "primary":  (C["primary"],      "white",      C["primary_dark"]),
            "secondary":(C["secondary"],    C["primary"], C["hover"]),
            "danger":   (C["danger"],       "white",      "#DC2626"),
            "success":  (C["success"],      "white",      "#059669"),
            "ghost":    (C["bg"],           C["text_muted"], C["border"]),
        }

        self._draw(hover=False)
        self.bind("<Enter>",    lambda e: self._draw(hover=True))
        self.bind("<Leave>",    lambda e: self._draw(hover=False))
        self.bind("<Button-1>", lambda e: self._click())

    def _draw(self, hover=False):
        self.delete("all")
        bg, fg, hover_bg = self._colors.get(self.style, self._colors["primary"])
        fill = hover_bg if hover else bg
        r = 8
        w, h = self.w, self.h
        # rounded rect
        for x1, y1, x2, y2, s, ex in [
            (0,0,2*r,2*r,90,90),(w-2*r,0,w,2*r,0,90),
            (0,h-2*r,2*r,h,180,90),(w-2*r,h-2*r,w,h,270,90)
        ]:
            self.create_arc(x1,y1,x2,y2,start=s,extent=ex,style="pieslice",fill=fill,outline="")
        self.create_rectangle(r,0,w-r,h,fill=fill,outline="")
        self.create_rectangle(0,r,w,h-r,fill=fill,outline="")
        if self.style == "secondary":
            self.create_rectangle(0,0,w,h, outline=C["border"], fill="", width=1)
        self.create_text(w//2, h//2, text=self.text, font=FONT_H3,
                         fill=fg, anchor="center")

    def _click(self):
        if self.command:
            self.command()


class StatCard(tk.Frame):
    def __init__(self, parent, label, value, color=None, icon="▪", **kwargs):
        super().__init__(parent, bg=C["card"], bd=0,
                         highlightbackground=C["border"], highlightthickness=1)
        self.config(padx=20, pady=16)

        clr = color or C["primary"]

        # icon circle
        icon_f = tk.Frame(self, bg=clr, width=38, height=38)
        icon_f.pack_propagate(False)
        icon_f.pack(anchor="w")
        tk.Label(icon_f, text=icon, bg=clr, fg="white",
                 font=("Helvetica", 16)).place(relx=.5, rely=.5, anchor="center")

        tk.Label(self, text=value, font=FONT_H1, bg=C["card"],
                 fg=clr).pack(anchor="w", pady=(8, 0))
        tk.Label(self, text=label, font=FONT_SMALL, bg=C["card"],
                 fg=C["text_muted"]).pack(anchor="w")


class AttendanceRow(tk.Frame):
    def __init__(self, parent, enroll, name, percent, status, even=True, **kwargs):
        bg = C["card"] if even else C["secondary"]
        super().__init__(parent, bg=bg, bd=0)
        self.config(pady=10, padx=16)

        status_color = C["success"] if status == "Eligible" else C["danger"]
        status_bg    = C["success_bg"] if status == "Eligible" else C["danger_bg"]

        # enrollment
        tk.Label(self, text=enroll, font=FONT_SMALL, bg=bg,
                 fg=C["text_muted"], width=14, anchor="w").pack(side="left")

        # name
        tk.Label(self, text=name, font=FONT_BODY, bg=bg,
                 fg=C["text"], width=22, anchor="w").pack(side="left")

        # progress bar
        bar_frame = tk.Frame(self, bg=C["border"], width=120, height=8)
        bar_frame.pack(side="left", padx=(0, 12))
        bar_frame.pack_propagate(False)
        fill_w = max(4, int(120 * percent / 100))
        fill_c = C["success"] if percent >= 75 else C["danger"]
        tk.Frame(bar_frame, bg=fill_c, width=fill_w, height=8).place(x=0, y=0)

        # percentage
        tk.Label(self, text=f"{percent:.1f}%", font=FONT_BODY, bg=bg,
                 fg=C["text"], width=8, anchor="w").pack(side="left")

        # badge
        badge = tk.Label(self, text=status, font=FONT_SMALL,
                         bg=status_bg, fg=status_color, padx=10, pady=3)
        badge.pack(side="left")


# ─────────────────────────── LOGIN SCREEN ───────────────────────────

class LoginScreen(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FaceAttend")
        self.geometry("480x600")
        self.configure(bg=C["bg"])
        self.resizable(False, False)
        self._build()

    def _build(self):
        # Top accent bar
        tk.Frame(self, bg=C["primary"], height=5).pack(fill="x")

        # Logo area
        logo_frame = tk.Frame(self, bg=C["bg"])
        logo_frame.pack(pady=(50, 0))

        circle = tk.Canvas(logo_frame, width=70, height=70, bg=C["bg"],
                           bd=0, highlightthickness=0)
        circle.pack()
        circle.create_oval(5, 5, 65, 65, fill=C["primary"], outline="")
        circle.create_text(35, 35, text="FA", font=("Helvetica", 22, "bold"),
                           fill="white")

        tk.Label(self, text="FaceAttend", font=FONT_H1, bg=C["bg"],
                 fg=C["text"]).pack(pady=(12, 4))
        tk.Label(self, text="Attendance Management System", font=FONT_SMALL,
                 bg=C["bg"], fg=C["text_muted"]).pack()

        # Card
        card = tk.Frame(self, bg=C["card"], bd=0,
                        highlightbackground=C["border"], highlightthickness=1)
        card.pack(pady=30, padx=50, fill="x")

        inner = tk.Frame(card, bg=C["card"], padx=30, pady=30)
        inner.pack(fill="x")

        tk.Label(inner, text="Sign In", font=FONT_H2, bg=C["card"],
                 fg=C["text"]).pack(anchor="w", pady=(0, 20))

        # Username
        tk.Label(inner, text="Username", font=FONT_SMALL, bg=C["card"],
                 fg=C["text_muted"]).pack(anchor="w")
        self.user_entry = ModernEntry(inner, placeholder="Enter username")
        self.user_entry.insert(0, "admin")
        self.user_entry.pack(fill="x", pady=(4, 14))

        # Password
        tk.Label(inner, text="Password", font=FONT_SMALL, bg=C["card"],
                 fg=C["text_muted"]).pack(anchor="w")
        self.pass_entry = ModernEntry(inner, placeholder="Enter password", show="*")
        self.pass_entry.pack(fill="x", pady=(4, 20))

        # Login button
        login_btn = ModernButton(inner, text="LOGIN", command=self._login,
                                 width=340, height=44)
        login_btn.pack()

        self.bind("<Return>", lambda e: self._login())

        # Footer
        tk.Label(self, text="FaceAttend v2.0  •  Powered by AI",
                 font=("Helvetica", 9), bg=C["bg"],
                 fg=C["text_muted"]).pack(side="bottom", pady=15)

    def _login(self):
        user, pwd = load_credentials()
        if (user and self.user_entry.get() == user and
                verify_password(self.pass_entry.get(), pwd)):
            self.destroy()
            TeacherPanel(user).mainloop()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password")


# ─────────────────────────── TEACHER PANEL ───────────────────────────

class TeacherPanel(tk.Tk):
    def __init__(self, username):
        super().__init__()
        self.title("FaceAttend — Teacher Dashboard")
        self.geometry("1100x700")
        self.configure(bg=C["bg"])
        self.username = username
        self.minsize(900, 600)

        self._build()
        self._load_data()

    def _build(self):
        # ── Sidebar ──
        sidebar = tk.Frame(self, bg=C["sidebar"], width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Logo in sidebar
        logo_f = tk.Frame(sidebar, bg=C["sidebar"], pady=28)
        logo_f.pack(fill="x")
        tk.Label(logo_f, text="FA", font=("Helvetica", 20, "bold"),
                 bg=C["primary"], fg="white", width=3, padx=4, pady=4).pack()
        tk.Label(logo_f, text="FaceAttend", font=("Helvetica", 13, "bold"),
                 bg=C["sidebar"], fg="white").pack(pady=(8, 0))

        # Separator
        tk.Frame(sidebar, bg="#2D4A8A", height=1).pack(fill="x", padx=20)

        # Nav items
        nav_items = [
            ("📊", "Dashboard", self._load_data),
            ("📤", "Export CSV", self._export_csv),
        ]
        for icon, label, cmd in nav_items:
            f = tk.Frame(sidebar, bg=C["sidebar"], cursor="hand2")
            f.pack(fill="x", padx=12, pady=3, ipady=10)
            tk.Label(f, text=f"  {icon}  {label}", font=FONT_BODY,
                     bg=C["sidebar"], fg=C["sidebar_text"]).pack(anchor="w", padx=8)
            f.bind("<Button-1>", lambda e, c=cmd: c())
            for child in f.winfo_children():
                child.bind("<Button-1>", lambda e, c=cmd: c())
            f.bind("<Enter>", lambda e, w=f: w.config(bg=C["sidebar_active"]))
            f.bind("<Leave>", lambda e, w=f: w.config(bg=C["sidebar"]))

        # User info at bottom of sidebar
        tk.Frame(sidebar, bg="#2D4A8A", height=1).pack(fill="x", padx=20, side="bottom", pady=1)
        user_f = tk.Frame(sidebar, bg=C["sidebar"], pady=16)
        user_f.pack(side="bottom", fill="x")
        tk.Label(user_f, text="👤", font=("Helvetica", 20), bg=C["sidebar"]).pack()
        tk.Label(user_f, text=self.username, font=FONT_BODY, bg=C["sidebar"],
                 fg="white").pack()
        tk.Label(user_f, text="Teacher", font=FONT_SMALL, bg=C["sidebar"],
                 fg=C["sidebar_text"]).pack()

        # ── Main area ──
        self.main = tk.Frame(self, bg=C["bg"])
        self.main.pack(side="left", fill="both", expand=True)

        # Header bar
        header = tk.Frame(self.main, bg=C["card"], height=65,
                          highlightbackground=C["border"], highlightthickness=1)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="Student Attendance Overview", font=FONT_H2,
                 bg=C["card"], fg=C["text"]).pack(side="left", padx=24, pady=18)

        self.date_label = tk.Label(header, font=FONT_SMALL,
                                   bg=C["card"], fg=C["text_muted"])
        self.date_label.pack(side="right", padx=24)
        self.date_label.config(text=datetime.now().strftime("%A, %d %B %Y"))

        # Action buttons in header
        btn_frame = tk.Frame(header, bg=C["card"])
        btn_frame.pack(side="right", padx=12)

        refresh_btn = ModernButton(btn_frame, text="⟳  Refresh",
                                   command=self._load_data,
                                   style="secondary", width=110, height=36)
        refresh_btn.config(bg=C["card"])
        refresh_btn.pack(side="left", padx=4)

        export_btn = ModernButton(btn_frame, text="↓  Export",
                                  command=self._export_csv,
                                  style="primary", width=110, height=36)
        export_btn.config(bg=C["card"])
        export_btn.pack(side="left", padx=4)

        # ── Stats row ──
        self.stats_frame = tk.Frame(self.main, bg=C["bg"])
        self.stats_frame.pack(fill="x", padx=24, pady=20)

        # ── Table area ──
        table_frame = tk.Frame(self.main, bg=C["bg"])
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        # Table header
        thead = tk.Frame(table_frame, bg=C["primary_light"],
                         highlightbackground=C["border"], highlightthickness=1)
        thead.pack(fill="x")

        for col, w in [("Enrollment ID", 14), ("Student Name", 22),
                       ("Attendance Bar", 18), ("Percentage", 8), ("Status", 10)]:
            tk.Label(thead, text=col, font=FONT_SMALL, bg=C["primary_light"],
                     fg=C["primary"], width=w, anchor="w",
                     pady=10, padx=8).pack(side="left")

        # Scrollable rows
        scroll_wrap = tk.Frame(table_frame, bg=C["card"],
                               highlightbackground=C["border"], highlightthickness=1)
        scroll_wrap.pack(fill="both", expand=True)

        self.canvas_scroll = tk.Canvas(scroll_wrap, bg=C["card"],
                                       bd=0, highlightthickness=0)
        scrollbar = tk.Scrollbar(scroll_wrap, orient="vertical",
                                 command=self.canvas_scroll.yview)
        self.canvas_scroll.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.canvas_scroll.pack(side="left", fill="both", expand=True)

        self.rows_frame = tk.Frame(self.canvas_scroll, bg=C["card"])
        self.canvas_window = self.canvas_scroll.create_window(
            (0, 0), window=self.rows_frame, anchor="nw"
        )

        self.rows_frame.bind("<Configure>", self._on_frame_configure)
        self.canvas_scroll.bind("<Configure>", self._on_canvas_configure)
        self.canvas_scroll.bind("<MouseWheel>", self._on_mousewheel)

        # Status bar
        self.statusbar = tk.Label(self.main, text="Ready", font=FONT_SMALL,
                                  bg=C["border"], fg=C["text_muted"],
                                  anchor="w", padx=16, pady=5)
        self.statusbar.pack(fill="x", side="bottom")

    def _on_frame_configure(self, e):
        self.canvas_scroll.configure(
            scrollregion=self.canvas_scroll.bbox("all"))

    def _on_canvas_configure(self, e):
        self.canvas_scroll.itemconfig(self.canvas_window, width=e.width)

    def _on_mousewheel(self, e):
        self.canvas_scroll.yview_scroll(int(-1*(e.delta/120)), "units")

    # ── Load Data ──
    def _load_data(self):
        conn = get_connection()
        cur  = conn.cursor()

        cur.execute("SELECT enrollment, name FROM students")
        students = cur.fetchall()

        cur.execute("SELECT COUNT(DISTINCT date) FROM attendance")
        total_lectures = cur.fetchone()[0] or 1

        cur.execute("SELECT enrollment, COUNT(*) FROM attendance GROUP BY enrollment")
        attendance = dict(cur.fetchall())
        conn.close()

        # Clear stats
        for w in self.stats_frame.winfo_children():
            w.destroy()

        eligible   = sum(1 for e, _ in students
                         if round((attendance.get(e, 0)/total_lectures)*100, 2) >= 75)
        short      = len(students) - eligible

        stats = [
            ("Total Students", str(len(students)), C["primary"], "👥"),
            ("Eligible",       str(eligible),       C["success"], "✅"),
            ("Short",          str(short),           C["danger"],  "⚠"),
            ("Lectures",       str(total_lectures),  C["warning"], "📅"),
        ]

        for label, val, clr, icon in stats:
            card = StatCard(self.stats_frame, label=label, value=val,
                            color=clr, icon=icon)
            card.pack(side="left", padx=(0, 14), fill="y")

        # Clear rows
        for w in self.rows_frame.winfo_children():
            w.destroy()

        for i, (enroll, name) in enumerate(students):
            att     = attendance.get(enroll, 0)
            percent = round((att / total_lectures) * 100, 2)
            status  = "Eligible" if percent >= 75 else "Short"

            row = AttendanceRow(self.rows_frame, enroll, name,
                                percent, status, even=(i % 2 == 0))
            row.pack(fill="x")

            # Hover effect
            row.bind("<Enter>", lambda e, w=row: w.config(bg=C["hover"]))
            row.bind("<Leave>",
                     lambda e, w=row, ev=(i%2==0): w.config(
                         bg=C["card"] if ev else C["secondary"]))

        self.statusbar.config(
            text=f"  Last refreshed: {datetime.now().strftime('%H:%M:%S')}   |   "
                 f"{len(students)} students loaded"
        )

    # ── Export ──
    def _export_csv(self):
        file = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Save Attendance Report"
        )
        if not file:
            return

        conn = get_connection()
        cur  = conn.cursor()
        cur.execute("SELECT enrollment, name FROM students")
        students = cur.fetchall()
        cur.execute("SELECT COUNT(DISTINCT date) FROM attendance")
        total = cur.fetchone()[0] or 1
        cur.execute("SELECT enrollment, COUNT(*) FROM attendance GROUP BY enrollment")
        att = dict(cur.fetchall())
        conn.close()

        with open(file, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Enrollment ID", "Name", "Attendance %", "Status",
                              "Exported At"])
            for enroll, name in students:
                p      = round((att.get(enroll, 0) / total) * 100, 2)
                status = "Eligible" if p >= 75 else "Short"
                writer.writerow([enroll, name, p, status,
                                 datetime.now().strftime("%Y-%m-%d %H:%M")])

        messagebox.showinfo("Export Successful",
                            f"Attendance report saved to:\n{file}")


# ─────────────────────────── RUN ───────────────────────────

if __name__ == "__main__":
    app = LoginScreen()
    app.mainloop()