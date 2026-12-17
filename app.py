"""Hospital Management System. Run:  python app.py"""
import csv, json, os, shutil, time, tkinter as tk
from datetime import date, datetime
from tkinter import ttk, messagebox, filedialog, simpledialog
from database import Database, hash_pw, check_pw

INK, MUTED, BG, WHITE = "#10231F", "#5B756F", "#F2F7F5", "#FFFFFF"
ACCENT, ACCENT_DARK, PALE_TEAL = "#0C8C77", "#08695A", "#DFF5EF"
SIDE, SIDE_HOVER, SIDE_ACTIVE, SIDE_TEXT = "#06302B", "#0C443C", "#12594E", "#C4E4DC"
AQUA, BORDER, STRIPE, DANGER = "#5EEAD4", "#D9E8E3", "#F6FBF9", "#C7364F"
HERE = os.path.dirname(os.path.abspath(__file__))


MODULES = {
 "Patients": "name age# phone reason status=Outpatient,Admitted,Discharged doctor>Doctor nurse>Nurse history",
 "Appointments": "patient_id>Patients name age# phone reason date@ time~ doctor>Doctor status=Booked,Waiting,Completed,Cancelled",
 "Admissions": "patient_id>Patients room_id>Rooms admit_date@ discharge_date! status=Admitted,Discharged summary",
 "Rooms": "room bed type=General,Private,ICU rate# status=Available,Occupied,Maintenance",
 "Billing": "patient_id>Patients items total! paid! balance! mode=Cash,Card,UPI,Insurance status!",
 "Medical Records": "patient_id>Patients date@ diagnosis notes",
 "Prescriptions": "patient_id>Patients medicine_id>Medicines quantity# instructions status=Pending,Dispensed",
 "Lab Tests": "patient_id>Patients date@ test status=Requested,Completed result",
 "Nursing": "patient_id>Patients date@ type=Vitals,Note,Medication,Observation,Discharge_checklist temperature pulse bp details",
 "Medicines": "name purchase_price# price# stock# expiry@",
 "Suppliers": "name phone address",
 "Purchases": "supplier_id>Suppliers medicine_id>Medicines quantity# unit_price# amount! date@",
 "Pharmacy Sales": "buyer medicine_id>Medicines quantity# unit_price! mode=Cash,Card,UPI total! date!",
 "Staff": "name role=Doctor,Nurse,Receptionist,Pharmacist department phone status=Active,Inactive",
 "Schedules": "staff>Staff date@ start~ end~ status=On_duty,Off",
 "Users": "username password role=Admin,Doctor,Nurse,Receptionist,Pharmacist staff>Staff status=Active,Inactive",
}
OPTIONAL = set("patient_id nurse history discharge_date summary notes result temperature pulse bp address purchase_price".split())
FINAL = {"Purchases", "Pharmacy Sales"}          


DEFAULT_ACCESS = {
 "Doctor": {"Patients": "V", "Appointments": "V", "Admissions": "VE", "Medical Records": "VAE", "Prescriptions": "VAE",
            "Lab Tests": "VAE", "Nursing": "V", "Medicines": "V", "Schedules": "V"},
 "Nurse": {"Patients": "V", "Admissions": "V", "Rooms": "V", "Medical Records": "V", "Prescriptions": "V",
           "Lab Tests": "VE", "Nursing": "VAE", "Schedules": "V"},
 "Receptionist": {"Patients": "VAE", "Appointments": "VAED", "Admissions": "VAE", "Rooms": "V", "Billing": "VAE",
                  "Staff": "V", "Schedules": "V"},
 "Pharmacist": {"Medicines": "VAE", "Suppliers": "VAED", "Purchases": "VA", "Prescriptions": "V", "Pharmacy Sales": "VA"},
}
ONLY_FIELDS = {("Doctor", "Admissions"): ["summary"], ("Nurse", "Lab Tests"): ["status", "result"]}

def fields(module):
    out = []
    for spec in MODULES[module].split():
        for mark in "=>#@~!":
            if mark in spec:
                name, extra = spec.split(mark, 1)
                out.append((name, mark, extra))
                break
        else:
            out.append((spec, "", ""))
    return out

def title(s): return s.replace("_id", "").replace("_", " ").capitalize()
def num(s): return float(s or 0)

LABELS = {("Medicines", "price"): "Selling price", ("Purchases", "unit_price"): "Purchase price",
          ("Purchases", "amount"): "Purchase total", ("Pharmacy Sales", "unit_price"): "Selling price",
          ("Pharmacy Sales", "total"): "Sales total"}
def field_label(module, name): return LABELS.get((module, name), title(name))

def bill_lines(items):
    """Turn 'name:qty:price; ...' into (name, qty, price) tuples."""
    error = "Write items as name:qty:price; name:qty:price"
    lines = []
    for item in items.split(";"):
        if not item.strip(): continue
        try:
            name, qty, price = item.split(":")
            qty, price = float(qty), float(price)
        except ValueError:
            raise ValueError(error)
        if not (0 < qty < 1e9 and 0 <= price < 1e9):
            raise ValueError("Item quantity must be above 0 and price cannot be negative.")
        lines.append((name.strip(), qty, price))
    return lines

# ---------------- drawing and animation helpers ----------------
def mix(a, b, t):
    """Colour between hex colours a and b (t from 0 to 1)."""
    return "#" + "".join(f"{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02x}" for i in (1, 3, 5))

def animate(widget, ms, step, done=None, key="anim"):
    """Call step(0..1) with ease-out timing. A new animation with the same key replaces the old one.
    It stops quietly if the widget is destroyed."""
    root, start, attr = widget._root(), time.perf_counter(), "_run_" + key
    token = object()
    setattr(widget, attr, token)
    def tick():
        try:
            if not widget.winfo_exists() or getattr(widget, attr) is not token: return
            t = min(1.0, (time.perf_counter() - start) * 1000 / ms)
            step(1 - (1 - t) ** 3)
            if t < 1: root.after(15, tick)
            elif done: done()
        except tk.TclError:
            pass
    tick()

def rounded(canvas, x1, y1, x2, y2, r, **kw):
    pts = (x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2, x2-r, y2,
           x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1)
    return canvas.create_polygon(pts, smooth=True, **kw)

class GlowButton(tk.Canvas):
    """Rounded button with a smooth hover colour change. Works with mouse, Enter and Space."""
    def __init__(self, parent, text, command, width=300, height=46):
        super().__init__(parent, width=width, height=height, bg=parent["bg"], highlightthickness=0,
                         cursor="hand2", takefocus=1)
        self.ring = rounded(self, 1, 1, width-1, height-1, 16, fill=parent["bg"], outline="")
        self.shape = rounded(self, 3, 3, width-3, height-3, 14, fill=ACCENT, outline="")
        self.label = self.create_text(width/2, height/2, text=text, fill=WHITE, font=("Segoe UI", 11, "bold"))
        self.level = 0.0
        self.bind("<Enter>", lambda _: self.glow(1))
        self.bind("<Leave>", lambda _: self.glow(0))
        self.bind("<FocusIn>", lambda _: self.itemconfigure(self.ring, fill=AQUA))
        self.bind("<FocusOut>", lambda _: self.itemconfigure(self.ring, fill=self["bg"]))
        self.bind("<Configure>", self.stretch)
        for event in ("<Button-1>", "<Return>", "<space>"):
            self.bind(event, lambda _: command())

    def stretch(self, event):
        """Redraw to fill the width given by the layout."""
        w, h = event.width, event.height
        for item, edge, r in ((self.ring, 1, 16), (self.shape, 3, 14)):
            x1, y1, x2, y2 = edge, edge, w - edge, h - edge
            self.coords(item, x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2, x2-r, y2,
                        x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1)
        self.coords(self.label, w / 2, h / 2)

    def glow(self, target):
        first = self.level
        def step(t):
            self.level = first + (target - first) * t
            self.itemconfigure(self.shape, fill=mix(ACCENT, ACCENT_DARK, self.level))
        animate(self, 180, step)

    def text(self, value):
        self.itemconfigure(self.label, text=value)

class App(tk.Tk):
    def __init__(self, db=None):
        super().__init__()
        self.db, self.user = db or Database(), None
        self.title("CarePoint | Hospital Management")
        self.geometry("1440x860")
        self.minsize(1120, 700)
        self.configure(bg=BG)
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=INK, font=("Segoe UI", 10))
        s.configure("TFrame", background=BG)
        s.configure("TLabel", background=BG, foreground=INK)
        s.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=INK,
                    rowheight=34, borderwidth=0, font=("Segoe UI", 9))
        s.configure("Treeview.Heading", background="#E4F1ED", foreground=INK,
                    relief="flat", font=("Segoe UI", 9, "bold"), padding=(9, 9))
        s.map("Treeview", background=[("selected", PALE_TEAL)], foreground=[("selected", INK)])
        s.configure("TButton", padding=(12, 7), background=WHITE, foreground=INK,
                    bordercolor=BORDER, font=("Segoe UI", 9, "bold"))
        s.map("TButton", background=[("active", "#EBF6F3")])
        s.configure("Go.TButton", background=ACCENT, foreground=WHITE,
                    bordercolor=ACCENT, padding=(13, 8))
        s.map("Go.TButton", background=[("active", ACCENT_DARK)], foreground=[("active", WHITE)])
        s.configure("TEntry", padding=7, fieldbackground=WHITE, bordercolor=BORDER)
        s.configure("TCombobox", padding=7, fieldbackground=WHITE, bordercolor=BORDER)
        s.configure("TEntry", insertcolor=INK)
        s.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
        s.map("TCombobox", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
        s.map("TCombobox", fieldbackground=[("readonly", WHITE)], foreground=[("readonly", INK)],
              selectbackground=[("readonly", WHITE)], selectforeground=[("readonly", INK)])
        for bar in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
            s.configure(bar, background="#BFD8D1", troughcolor=BG, bordercolor=BG, arrowcolor=SIDE,
                        lightcolor="#BFD8D1", darkcolor="#BFD8D1")
        self.login_screen()
        self.fade_in()

    def fade_in(self):
        try:
            self.attributes("-alpha", 0.0)
            animate(self, 350, lambda t: self.attributes("-alpha", t), key="fade")
        except tk.TclError:
            pass

    def toast(self, message):
        """Small notice that slides up from the bottom-right corner and leaves by itself."""
        old = getattr(self, "_toast", None)
        if old is not None and old.winfo_exists(): old.destroy()
        box = self._toast = tk.Frame(self, bg=SIDE)
        tk.Frame(box, bg=AQUA, width=5).pack(side="left", fill="y")
        tk.Label(box, text="✓  " + message, bg=SIDE, fg=WHITE, padx=18, pady=13,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        def move(y): box.place(relx=1.0, rely=1.0, x=-24, y=y, anchor="se")
        move(70)
        box.lift()
        animate(box, 280, lambda t: move(70 - 94 * t))
        def leave():
            if box.winfo_exists():
                animate(box, 280, lambda t: move(-24 + 94 * t), done=box.destroy)
        self.after(2400, leave)

    def clear_window(self):
        for w in self.winfo_children():
            w.destroy()

    def login_screen(self):
        """Animated sign-in screen.

        If assets/login_bg.jpg exists and Pillow is installed, the photo is shown behind a blue tint.
        Otherwise a drawn gradient is used.
        """
        self.clear_window()
        self.user = None
        hospital = self.db.settings()["hospital"]
        self.title(hospital)
        self.configure(bg=SIDE)

        cv = tk.Canvas(self, bg=SIDE, highlightthickness=0)
        cv.pack(fill="both", expand=True)

        photo = None
        try:
            from PIL import Image, ImageTk, ImageOps
            photo = Image.open(os.path.join(HERE, "assets", "login_bg.jpg")).convert("RGB")
        except (ImportError, OSError):
            pass

        
        card = tk.Frame(cv, bg=WHITE)
        tk.Label(card, text="Welcome back", bg=WHITE, fg=INK,
                 font=("Segoe UI", 22, "bold")).pack(anchor="w")
        tk.Label(card, text="Sign in to continue", bg=WHITE, fg=MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 20))

        entries = []
        for label, show in (("Username", ""), ("Password", "•")):
            tk.Label(card, text=label, bg=WHITE, fg=INK,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
            field = tk.Frame(card, bg=STRIPE, highlightthickness=2,
                             highlightbackground=BORDER, highlightcolor=BORDER)
            field.pack(fill="x", pady=(0, 14))
            entry = tk.Entry(field, show=show, relief="flat", bd=0, highlightthickness=0, bg=STRIPE, fg=INK,
                             insertbackground=INK, font=("Segoe UI", 12), width=24)
            entry.pack(side="left", fill="x", expand=True, padx=12, pady=10)

            def focus(on, field=field):
                first = field["highlightcolor"]
                goal = ACCENT if on else BORDER
                def step(t):
                    color = mix(str(first), goal, t)
                    field.configure(highlightcolor=color, highlightbackground=color)
                animate(field, 200, step)
            entry.bind("<FocusIn>", lambda _, f=focus: f(True))
            entry.bind("<FocusOut>", lambda _, f=focus: f(False))
            entries.append(entry)
        password_box = entries[1]

        eye = tk.Label(password_box.master, text="Show", bg=STRIPE, fg=ACCENT, cursor="hand2",
                       font=("Segoe UI", 9, "bold"))
        eye.pack(side="right", padx=(0, 10))
        def toggle(_):
            hidden = password_box["show"] == "•"
            password_box.configure(show="" if hidden else "•")
            eye.configure(text="Hide" if hidden else "Show")
        eye.bind("<Button-1>", toggle)

        error = tk.Label(card, text="", bg=WHITE, fg=DANGER, font=("Segoe UI", 9),
                         wraplength=300, justify="left", height=2, anchor="w")
        error.pack(fill="x")

        state = {"x": 0.0, "y": 0.0, "slide": 60.0, "shake": 0.0, "busy": False}

        def place_card():
            x, y = state["x"] + state["shake"], state["y"] + state["slide"]
            cv.coords(window, x, y)
            cv.delete("card")
            half_w, half_h = card.winfo_reqwidth() / 2 + 38, card.winfo_reqheight() / 2 + 34
            rounded(cv, x-half_w+6, y-half_h+10, x+half_w+6, y+half_h+10, 30,
                    fill="#031B18", outline="", tags="card")
            rounded(cv, x-half_w, y-half_h, x+half_w, y+half_h, 30, fill=WHITE, outline="", tags="card")

        def fail():
            state["busy"] = False
            button.text("Sign in")
            error.configure(text="Check the username and password, or ask the admin if the account is active.")
            password_box.delete(0, "end")
            password_box.focus()
            def shake(t):
                wave = (0, 1, 0, -1)[int(t * 16) % 4]
                state["shake"] = 12 * wave * (1 - t)
                place_card()
            animate(cv, 420, shake, key="shake")

        def check(name, password):
            for user in self.db.all("Users"):
                if (
                    user["username"] == name
                    and user["status"] == "Active"
                    and check_pw(password, user["password"])
                ):
                    self.user = user
                    self.db.log(name, "Logged in")
                    return self.main_screen()
            fail()

        def login(*_):
            if state["busy"]: return
            state["busy"] = True
            error.configure(text="")
            button.text("Signing in…")
            name, password = entries[0].get().strip(), password_box.get()
            def run():
                if cv.winfo_exists(): check(name, password)
            self.after(120, run)

        button = GlowButton(card, "Sign in", login)
        button.pack(fill="x", pady=(4, 0))
        for entry in entries:
            entry.bind("<Return>", login)
        window = cv.create_window(0, 0, window=card)

        
        beat = []  

        def paint(_event=None):
            w, h = cv.winfo_width(), cv.winfo_height()
            if w < 2 or h < 2: return
            cv.delete("bg")
            if photo is not None:
                fitted = ImageOps.fit(photo, (w, h), method=Image.Resampling.LANCZOS)
                tint = Image.new("RGB", (w, h), SIDE)
                self.login_bg_photo = ImageTk.PhotoImage(Image.blend(fitted, tint, 0.72))
                cv.create_image(0, 0, image=self.login_bg_photo, anchor="nw", tags="bg")
            else:
                for y in range(0, h, 3):
                    cv.create_rectangle(0, y, w, y + 3, width=0, tags="bg",
                                        fill=mix(SIDE, "#0E7A65", y / h))
                for cx, cy, r, shade in ((w*0.06, h*0.02, 230, "#0C463D"), (w*0.52, h*1.04, 280, "#11806B")):
                    cv.create_oval(cx-r, cy-r, cx+r, cy+r, outline=shade, width=36, tags="bg")

            left = max(48, w * 0.07)
            room = max(320, w * 0.50 - left)
            rounded(cv, left, h*0.17, left+60, h*0.17+60, 18, fill=AQUA, outline="", tags="bg")
            cv.create_text(left+30, h*0.17+29, text="✚", fill=SIDE, font=("Segoe UI Symbol", 24, "bold"), tags="bg")
            title_id = cv.create_text(left, h*0.17+90, text=hospital, anchor="nw", width=room, fill=WHITE,
                                      font=("Segoe UI", 34, "bold"), tags="bg")
            cv.create_text(left, cv.bbox(title_id)[3] + 10, text="Hospital Management System", anchor="nw",
                           fill="#B8F2E4", font=("Segoe UI", 14), tags="bg")

            base, span = h * 0.74, w * 0.50 - left
            shape = ((0, 0), (.16, 0), (.20, -12), (.24, 0), (.32, 0), (.35, 14), (.39, -76), (.43, 36),
                     (.47, 0), (.58, 0), (.64, -22), (.70, 0), (1, 0))
            beat.clear()
            for (ax, ay), (bx, by) in zip(shape, shape[1:]):
                steps = max(2, int((bx - ax) * span / 5))
                beat.extend((left + span * (ax + (bx - ax) * i / steps), base + ay + (by - ay) * i / steps)
                            for i in range(steps))
            cv.create_line(*[c for p in beat for c in p], fill="#1C6B5C", width=2, tags="bg")
            cv.tag_lower("bg")
            state["x"], state["y"] = w * 0.74, h * 0.50
            place_card()

        glow = cv.create_line(0, 0, 0, 0, fill=AQUA, width=4, capstyle="round", joinstyle="round")
        dot = cv.create_oval(0, 0, 0, 0, fill=WHITE, outline=AQUA, width=2)
        started = time.perf_counter()

        def pulse():
            if not cv.winfo_exists(): return
            if len(beat) > 2:
                head = int((time.perf_counter() - started) * len(beat) / 2.8) % len(beat)
                part = beat[max(0, head - 34):head + 1]
                if len(part) > 1:
                    cv.coords(glow, *[c for p in part for c in p])
                    cv.itemconfigure(glow, state="normal")
                else:
                    cv.itemconfigure(glow, state="hidden")
                x, y = beat[head]
                cv.coords(dot, x-5, y-5, x+5, y+5)
                cv.tag_raise(glow); cv.tag_raise(dot)
            self.after(30, pulse)

        def slide(t):
            state["slide"] = 60 * (1 - t)
            place_card()

        cv.bind("<Configure>", paint)
        card.update_idletasks()
        pulse()
        animate(cv, 650, slide, key="slide")
        entries[0].focus()

    def can(self, module, action):
        role = self.user["role"]
        if role == "Admin":
            return not (module in FINAL and action in "ED")
        saved = self.db.data.get("Access", {}).get(role, DEFAULT_ACCESS[role])
        ok = action in saved.get(module, "")
        return ok and not (module in FINAL and action in "ED")

    def main_screen(self):
        self.clear_window()
        side = tk.Frame(self, bg=SIDE, width=238)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self.configure(bg=BG)
        self.nav = {}

        tk.Label(side, text="✚  CAREPOINT", bg=SIDE, fg=WHITE,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=20, pady=(22, 3))
        tk.Label(side, text="HOSPITAL MANAGEMENT", bg=SIDE, fg=AQUA,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 16))
        tk.Label(side, text=f"{self.user['staff']}\n{self.user['role']}", bg=SIDE_HOVER, anchor="w",
                 fg=WHITE, justify="left", font=("Segoe UI", 10, "bold"),
                 padx=14, pady=11).pack(fill="x", padx=12, pady=(0, 10))

        footer = tk.Frame(side, bg=SIDE)
        footer.pack(side="bottom", fill="x", padx=7, pady=(4, 10))

        nav_area = tk.Frame(side, bg=SIDE)
        nav_area.pack(fill="both", expand=True, padx=(7, 3), pady=(0, 6))

        nav_canvas = tk.Canvas(nav_area, bg=SIDE, highlightthickness=0, bd=0)
        nav_scroll = ttk.Scrollbar(nav_area, orient="vertical", command=nav_canvas.yview)
        nav_canvas.configure(yscrollcommand=nav_scroll.set)
        nav_scroll.pack(side="right", fill="y")
        nav_canvas.pack(side="left", fill="both", expand=True)

        nav_frame = tk.Frame(nav_canvas, bg=SIDE)
        nav_window = nav_canvas.create_window((0, 0), window=nav_frame, anchor="nw")

        def update_scroll_region(_event=None):
            nav_canvas.configure(scrollregion=nav_canvas.bbox("all"))

        def resize_nav_frame(event):
            nav_canvas.itemconfigure(nav_window, width=event.width)

        nav_frame.bind("<Configure>", update_scroll_region)
        nav_canvas.bind("<Configure>", resize_nav_frame)

        def wheel_scroll(event):
            if getattr(event, "delta", 0):
                nav_canvas.yview_scroll(int(-event.delta / 120), "units")
            elif getattr(event, "num", None) == 4:
                nav_canvas.yview_scroll(-1, "units")
            elif getattr(event, "num", None) == 5:
                nav_canvas.yview_scroll(1, "units")

        def bind_wheel(_event=None):
            nav_canvas.bind_all("<MouseWheel>", wheel_scroll)
            nav_canvas.bind_all("<Button-4>", wheel_scroll)
            nav_canvas.bind_all("<Button-5>", wheel_scroll)

        def unbind_wheel(_event=None):
            nav_canvas.unbind_all("<MouseWheel>")
            nav_canvas.unbind_all("<Button-4>")
            nav_canvas.unbind_all("<Button-5>")

        nav_canvas.bind("<Enter>", bind_wheel)
        nav_canvas.bind("<Leave>", unbind_wheel)

        pages = ["Dashboard"] + [m for m in MODULES if self.can(m, "V")]
        if self.user["role"] == "Admin":
            pages += ["Access Control", "Settings", "Activity Logs", "Backup"]

        nav_icons = {"Dashboard": "▦", "Patients": "♙", "Appointments": "◷",
                     "Admissions": "⇥", "Rooms": "▤", "Billing": "₹",
                     "Medical Records": "▧", "Prescriptions": "✚", "Lab Tests": "⌕",
                     "Nursing": "♡", "Medicines": "✚", "Suppliers": "▣",
                     "Purchases": "↧", "Pharmacy Sales": "▤", "Staff": "♧",
                     "Schedules": "◷", "Users": "♙", "Access Control": "⚙",
                     "Settings": "⚙", "Activity Logs": "≡", "Backup": "↥",
                     "My Profile": "○", "Sign out": "⇥"}

        for page in pages:
            self.nav_button(nav_frame, page, nav_icons.get(page, "•"), SIDE_TEXT)

        
        tk.Frame(footer, bg=SIDE_ACTIVE, height=1).pack(fill="x", padx=7, pady=(0, 7))
        for page in ["My Profile", "Sign out"]:
            self.nav_button(footer, page, nav_icons[page], "#FFB4C0" if page == "Sign out" else SIDE_TEXT)

        self.body = tk.Frame(self, bg=BG, padx=24, pady=20)
        self.body.pack(side="left", fill="both", expand=True)
        self.show("Dashboard")

    def nav_button(self, parent, page, icon, color):
        row = tk.Frame(parent, bg=SIDE)
        row.pack(fill="x", pady=1)
        mark = tk.Frame(row, bg=SIDE, width=4)
        mark.pack(side="left", fill="y")
        button = tk.Button(row, text=f"  {icon}   {page}", anchor="w", bg=SIDE, fg=color,
                           activebackground=SIDE_ACTIVE, activeforeground=WHITE, relief="flat", bd=0,
                           highlightthickness=0, padx=10, pady=9, cursor="hand2", font=("Segoe UI", 10),
                           command=lambda: self.show(page))
        button.pack(side="left", fill="x", expand=True)
        self.nav[page] = (button, mark, color)

        def hover(target):
            if page == getattr(self, "current_page", None): return
            first = str(button["bg"])
            animate(button, 160, lambda t: button.configure(bg=mix(first, target, t)))
        button.bind("<Enter>", lambda _: hover(SIDE_HOVER))
        button.bind("<Leave>", lambda _: hover(SIDE))

    def highlight(self, page):
        self.current_page = page
        for name, (button, mark, color) in self.nav.items():
            active = name == page
            button._run_anim = None  
            button.configure(bg=SIDE_ACTIVE if active else SIDE, fg=WHITE if active else color,
                             font=("Segoe UI", 10, "bold" if active else "normal"))
            mark.configure(bg=AQUA if active else SIDE)

    def show(self, page, preset=None):
        if page == "Sign out": return self.login_screen()
        for w in self.body.winfo_children(): w.destroy()
        self.highlight(page)
        spacer = tk.Frame(self.body, bg=BG, height=22)
        spacer.pack(fill="x")
        ttk.Label(self.body, text=page, font=("Segoe UI", 21, "bold"), foreground=INK).pack(anchor="w")
        line = tk.Frame(self.body, bg=ACCENT, height=4, width=1)
        line.pack(anchor="w", pady=(4, 14))
        animate(spacer, 260, lambda t: spacer.configure(height=max(1, int(22 * (1 - t)))))
        animate(line, 420, lambda t: line.configure(width=max(1, int(64 * t))))
        special = {"Dashboard": self.dashboard, "Access Control": self.access_page, "Settings": self.settings_page,
                   "Activity Logs": self.logs_page, "Backup": self.backup_page, "My Profile": self.profile_page}
        if page in special: special[page]()
        else: self.module_page(page, preset)

    def rows(self, m):
        role, me, data = self.user["role"], self.user["staff"], self.db.all(m)
        if role in ("Doctor", "Nurse"):
            key = role.lower()
            mine = {p["id"] for p in self.db.all("Patients") if p.get(key) == me}
            if m == "Patients": return [r for r in data if r["id"] in mine]
            if m == "Appointments": return [r for r in data if r.get("doctor") == me]
            if m == "Schedules": return [r for r in data if r["staff"] == me]
            if m == "Rooms": 
                used = {a["room_id"] for a in self.db.all("Admissions") if a["patient_id"] in mine and a["status"] == "Admitted"}
                return [r for r in data if r["id"] in used]
            if "patient_id>" in MODULES[m]: return [r for r in data if r.get("patient_id") in mine]
        if m == "Staff" and role == "Receptionist": return [r for r in data if r["role"] == "Doctor"]
        return data

    def label(self, table, rid):
        r = self.db.get(table, rid)
        if not r: return rid
        return f"{rid} - " + (r.get("name") or f"Room {r.get('room')} bed {r.get('bed')}")

    def choices(self, ref):
        if ref in ("Doctor", "Nurse"):
            return [s["name"] for s in self.db.all("Staff") if s["role"] == ref and s["status"] == "Active"]
        if ref == "Staff": return [s["name"] for s in self.db.all("Staff")]
        return [self.label(ref, r["id"]) for r in self.rows(ref)]

    def table(self, parent, cols, rows, module=""):
        frame = ttk.Frame(parent); frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(frame, columns=cols, show="headings")
        bar = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview); tree.configure(xscrollcommand=bar.set)
        for c in cols:
            tree.heading(c, text=field_label(module, c)); tree.column(c, width=105, stretch=True)
        bar.pack(side="bottom", fill="x"); tree.pack(fill="both", expand=True)
        tree.tag_configure("alt", background=STRIPE)
        for i, r in enumerate(rows): tree.insert("", "end", values=r, tags=("alt",) if i % 2 else ())
        return tree

    def module_page(self, m, preset=None):
        specs = fields(m)
        cols = ["id"] + [f[0] for f in specs if f[0] != "password"]
        links = {n: e for n, k, e in specs if k == ">" and e not in ("Doctor", "Nurse", "Staff")}
        current, widgets, texts = {"id": None}, {}, {}
        tools = ttk.Frame(self.body); tools.pack(fill="x", pady=(0, 8))
        ttk.Label(tools, text="Search").pack(side="left")
        query = tk.StringVar(); ttk.Entry(tools, textvariable=query, width=30).pack(side="left", padx=8)
        form = tk.Frame(self.body, bg=WHITE, padx=14, pady=10); form.pack(side="right", fill="y", padx=(12, 0))
        tree = self.table(self.body, cols, [], m)
        tree.tag_configure("warn", background="#fbefd5"); tree.tag_configure("bad", background="#f9e0de")

        def fill_table(*_):
            tree.delete(*tree.get_children())
            for r in self.rows(m):
                vals = [self.label(links[c], r.get(c, "")) if c in links and r.get(c) else r.get(c, "") for c in cols]
                if query.get().lower() not in " ".join(map(str, vals)).lower(): continue
                tag = ""
                if m == "Medicines":
                    if num(r["stock"]) <= num(self.db.settings()["low_stock"]): tag = "warn"
                    if r["expiry"] < str(date.today()): tag = "bad"
                if not tag and len(tree.get_children()) % 2: tag = "alt"
                tree.insert("", "end", iid=r["id"], values=vals, tags=(tag,))

        def put(name, value):
            w = widgets[name]; state = str(w.cget("state"))
            w.configure(state="normal"); w.delete(0, "end"); w.insert(0, value); w.configure(state=state)

        def clear():
            current["id"] = None; tree.selection_set(())
            for name, kind, extra in specs:
                put(name, str(date.today()) if kind == "@" and name != "expiry" else extra.split(",")[0] if kind == "=" else "")

        def select(_):
            if not tree.selection(): return
            current["id"] = tree.selection()[0]
            r = self.db.get(m, current["id"])
            for name, kind, _e in specs:
                v = r.get(name, "")
                put(name, "" if name == "password" else self.label(links[name], v) if name in links and v else v)

        def save():
            action = "E" if current["id"] else "A"
            if not self.can(m, action): return messagebox.showwarning("No access", "Your role cannot do this.")
            old = dict(self.db.get(m, current["id"]) or {})
            row = dict(old)
            allowed = ONLY_FIELDS.get((self.user["role"], m))
            for name, kind, _e in specs:
                if kind == "!" or (allowed and name not in allowed): continue
                v = widgets[name].get().strip()
                if name in links: v = v.split(" - ")[0]
                if name != "password": row[name] = v
                elif v: row[name] = hash_pw(v)
            try:
                self.validate(m, row, old)
            except ValueError as err:
                return messagebox.showerror("Cannot save", str(err))
            if current["id"]:
                stored = self.db.get(m, current["id"]); stored.update(row); row = stored; self.db.save()
            else: row = self.db.insert(m, row)
            self.after_save(m, row, old, preset)
            self.db.log(self.user["username"], f"{'Edited' if action == 'E' else 'Added'} {m} {row['id']}")
            fill_table(); clear()
            self.toast(f"{row['id']} saved")

        def delete():
            rid = current["id"]
            if not rid: return messagebox.showinfo("Delete", "Select a record first.")
            r = self.db.get(m, rid)
            key = r["name"] if m == "Staff" else rid
            refs = [n for other in MODULES for n, k, e in fields(other) if k == ">"
                    and (e == m or (m == "Staff" and e in ("Doctor", "Nurse")))
                    and any(x.get(n) == key for x in self.db.all(other))]
            if refs: return messagebox.showerror("Cannot delete", "Other records use this one. Mark it inactive instead.")
            if m == "Users" and r["username"] == self.user["username"]:
                return messagebox.showerror("Cannot delete", "You are signed in with this account.")
            if m == "Admissions" and r["status"] == "Admitted":
                return messagebox.showerror("Cannot delete", "Discharge the patient first.")
            if messagebox.askyesno("Delete", f"Delete {rid}?"):
                self.db.delete(m, rid); self.db.log(self.user["username"], f"Deleted {m} {rid}")
                fill_table(); clear()

        def selected():
            r = self.db.get(m, current["id"]) if current["id"] else None
            if not r: messagebox.showinfo("Select", "Select a record first.")
            return r

        def pay():
            r = selected()
            if not r: return
            if widgets["items"].get().strip() != r["items"]:
                return messagebox.showinfo("Payment", "You changed the items. Click Save first, then record the payment.")
            amt = simpledialog.askfloat("Payment", f"Balance {r['balance']}. Amount received:", minvalue=0.01)
            if not amt: return
            if amt > num(r["balance"]): return messagebox.showerror("Payment", "Amount is more than the balance.")
            r.setdefault("payments", []).append([str(date.today()), amt, widgets["mode"].get()])
            r["mode"] = widgets["mode"].get()
            self.totals(r); self.db.save(); self.db.log(self.user["username"], f"Payment {amt} on {r['id']}")
            self.receipt(m, r); fill_table(); clear()

        def export():
            path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=f"{m}.csv")
            if not path: return
            with open(path, "w", newline="", encoding="utf-8") as f:
                out = csv.writer(f); out.writerow([field_label(m, c) for c in cols])
                out.writerows([tree.item(i, "values") for i in tree.get_children()])

        for i, (name, kind, extra) in enumerate(specs):
            tk.Label(form, text=field_label(m, name), bg=WHITE, fg=MUTED).grid(row=i, column=0, sticky="w", padx=(0, 8), pady=2)
            if kind in "=>" and kind:
                w = ttk.Combobox(form, width=23, state="readonly",
                                 values=extra.split(",") if kind == "=" else self.choices(extra))
            else:
                w = ttk.Entry(form, width=26, state="readonly" if kind == "!" else "normal",
                              show="•" if name == "password" else "")
            w.grid(row=i, column=1, pady=2); widgets[name] = w
            texts[name] = w.var = tk.StringVar(); w.configure(textvariable=w.var)
        hint = {"Billing": "Items: name:qty:price; name:qty:price", "Users": "Leave password blank to keep it"}.get(m, "")
        tk.Label(form, text=hint + "\nDates YYYY-MM-DD, time HH:MM", bg=WHITE, fg=MUTED).grid(row=20, columnspan=2)
        buttons = [("Save", save, "Go.TButton")] if self.can(m, "A") or self.can(m, "E") else []
        buttons += [("Clear", clear, "TButton")]
        if self.can(m, "D"): buttons.append(("Delete", delete, "TButton"))
        if m == "Billing" and self.can(m, "E"): buttons.append(("Record payment", pay, "TButton"))
        if m in ("Billing", "Pharmacy Sales"):
            buttons.append(("Save receipt", lambda: selected() and self.receipt(m, selected()), "TButton"))
        if m == "Prescriptions" and self.can("Pharmacy Sales", "A"):
            def dispense():
                r = selected()
                if r and r["status"] == "Pending": self.show("Pharmacy Sales", preset=r)
            buttons.append(("Dispense", dispense, "TButton"))
        if m == "Billing" and (self.can(m, "A") or self.can(m, "E")):
            buttons.append(("Add item", lambda: self.item_dialog(add_item), "TButton"))
            buttons.append(("Add room charges", lambda: room_charges(), "TButton"))
        for i, (text, cmd, style) in enumerate(buttons):
            wide = i == len(buttons) - 1 and i % 2 == 0
            ttk.Button(form, text=text, command=cmd, style=style).grid(
                row=21 + i // 2, column=i % 2, columnspan=2 if wide else 1, sticky="ew", padx=2, pady=2)

        
        cur = self.db.settings()["currency"]
        info = tk.Label(form, text="", bg=PALE_TEAL, fg=ACCENT_DARK, font=("Segoe UI", 10, "bold"),
                        wraplength=270, justify="left", padx=10, pady=6)
        info.grid(row=19, columnspan=2, sticky="ew", pady=(6, 2))
        info.grid_remove()

        def value(name): return widgets[name].get().strip()
        def linked(table, name): return self.db.get(table, value(name).split(" - ")[0])
        def amount(text):
            try: n = float(text)
            except ValueError: return None
            return n if 0 <= n < 1e9 else None

        def recalc(*_):
            text = ""
            
            if not (current["id"] and m in FINAL):
                if m == "Billing":
                    try:
                        bill = {"items": value("items"),
                                "payments": (self.db.get(m, current["id"]) or {}).get("payments", [])}
                        self.totals(bill)
                        for name in ("total", "paid", "balance", "status"):
                            put(name, bill[name] if value("items") else "")
                        if value("items"):
                            text = f"Total {cur} {bill['total']}\nBalance {cur} {bill['balance']}"
                    except ValueError as err:
                        for name in ("total", "balance"): put(name, "")
                        text = str(err)
                elif m in ("Purchases", "Pharmacy Sales"):
                    out = "amount" if m == "Purchases" else "total"
                    if m == "Pharmacy Sales":
                        med = linked("Medicines", "medicine_id")
                        put("unit_price", f"{num(med['price']):.2f}" if med else "")
                    qty, price = amount(value("quantity")), amount(value("unit_price"))
                    ready = qty is not None and price is not None
                    put(out, f"{qty * price:.2f}" if ready else "")
                    if ready: text = f"{qty:g} × {cur} {price:.2f} = {cur} {qty * price:,.2f}"
            if m == "Medicines":
                buy, sell = amount(value("purchase_price")), amount(value("price"))
                if buy is not None and sell is not None:
                    text = f"Profit per unit: {cur} {sell - buy:,.2f}"
                    if sell < buy: text += "\nSelling price is below purchase price"
            if m == "Admissions":
                stay = self.room_stay(linked("Rooms", "room_id"), value("admit_date"), value("discharge_date"))
                if stay: text = f"Room charges: {stay[0]} day(s) × {cur} {stay[1]:.2f} = {cur} {stay[0] * stay[1]:,.2f}"
            info.configure(text=text)
            if text: info.grid()
            else: info.grid_remove()

        def fill_price(_=None):
            med = linked("Medicines", "medicine_id")
            if med: put("unit_price", med.get("purchase_price", ""))

        def add_item(line):
            old = value("items").rstrip("; ")
            put("items", f"{old}; {line}" if old else line)

        def room_charges():
            patient = value("patient_id").split(" - ")[0]
            if not patient: return messagebox.showinfo("Room charges", "Choose a patient first.")
            billed = value("items") + " ".join(b["items"] for b in self.db.all("Billing") if b["id"] != current["id"])
            added = 0
            for a in self.db.all("Admissions"):
                if a["patient_id"] != patient or f"({a['id']})" in billed: continue
                room = self.db.get("Rooms", a["room_id"])
                stay = self.room_stay(room, a["admit_date"], a.get("discharge_date", ""))
                if not stay: continue
                add_item(f"Room {room['room']}-{room['bed']} ({a['id']}):{stay[0]}:{stay[1]:.2f}")
                added += 1
            if not added: messagebox.showinfo("Room charges", "No unbilled room stay for this patient.")

        for name, kind, _e in specs:
            if kind != "!": texts[name].trace_add("write", recalc)
        if m == "Purchases": widgets["medicine_id"].bind("<<ComboboxSelected>>", fill_price)
        ttk.Button(tools, text="Export CSV", command=export).pack(side="right")
        query.trace_add("write", fill_table); tree.bind("<<TreeviewSelect>>", select)
        widgets.get("patient_id") and m == "Appointments" and widgets["patient_id"].bind("<<ComboboxSelected>>", lambda _:
            [put(k, self.db.get("Patients", widgets["patient_id"].get().split(" - ")[0]).get(k, "")) for k in ("name", "age", "phone", "reason")])
        fill_table(); clear(); recalc()
        if preset:
            put("buyer", self.label("Patients", preset["patient_id"]))
            put("medicine_id", self.label("Medicines", preset["medicine_id"])); put("quantity", preset["quantity"])

    def validate(self, m, row, old):
        for name, kind, _e in fields(m):
            v = str(row.get(name, ""))
            if not v:
                if kind != "!" and name not in OPTIONAL and not (m == "Users" and name == "staff"):
                    raise ValueError(f"{title(name)} is required.")
                continue
            try:
                if kind == "#" and not 0 <= float(v) < 1e9: raise ValueError
                if kind == "@": datetime.strptime(v, "%Y-%m-%d")
                if kind == "~": row[name] = f"{datetime.strptime(v, '%H:%M'):%H:%M}"
            except ValueError:
                raise ValueError(f"{title(name)} is not valid.")
            if name in ("quantity", "stock", "age") and not v.isdigit(): raise ValueError(f"{title(name)} must be a whole number.")
            if name == "phone" and not (v.isdigit() and 7 <= len(v) <= 15): raise ValueError("Phone must be 7 to 15 digits.")
        others = [r for r in self.db.all(m) if r["id"] != old.get("id")]
        if m == "Staff":
            if old and row["name"] != old["name"]: raise ValueError("Staff names cannot be changed; records link to them.")
            if any(r["name"] == row["name"] for r in others): raise ValueError("That staff name already exists.")
        if m == "Users":
            if any(r["username"] == row["username"] for r in others): raise ValueError("Username already exists.")
            if not row.get("password"): raise ValueError("Password is required.")
            if old.get("username") == self.user["username"] and (row["role"], row["status"]) != (old["role"], "Active"):
                raise ValueError("You cannot demote or deactivate your own account.")
        if m == "Appointments" and row["status"] in ("Booked", "Waiting"):
            if any((r["doctor"], r["date"], r["time"]) == (row["doctor"], row["date"], row["time"])
                   and r["status"] in ("Booked", "Waiting") for r in others):
                raise ValueError("The doctor already has an appointment at that time.")
            day = [s for s in self.db.all("Schedules") if s["staff"] == row["doctor"] and s["date"] == row["date"]]
            if day and not any(s["status"] != "Off" and s["start"] <= row["time"] < s["end"] for s in day):
                raise ValueError("The doctor is not available at that time. Check Schedules.")
        if m == "Admissions":
            if old.get("status") == "Discharged" and row["status"] == "Admitted":
                raise ValueError("Create a new admission instead.")
            if row["status"] == "Admitted":
                if any(r["patient_id"] == row["patient_id"] and r["status"] == "Admitted" for r in others):
                    raise ValueError("This patient is already admitted.")
                if row["room_id"] != old.get("room_id") and self.db.get("Rooms", row["room_id"])["status"] != "Available":
                    raise ValueError("That bed is not available.")
            elif not row.get("summary"): raise ValueError("Add a discharge summary.")
            if old and row["patient_id"] != old["patient_id"]: raise ValueError("The patient cannot be changed.")
        if m == "Rooms":
            busy = any(a.get("room_id") == old.get("id") and a["status"] == "Admitted" for a in self.db.all("Admissions"))
            if busy != (row["status"] == "Occupied"): raise ValueError("Occupied is set by admissions and discharges.")
        if m == "Billing":
            self.totals(row)
            if num(row["balance"]) < 0: raise ValueError("Total cannot be less than the amount already paid.")
        if m == "Purchases":
            if int(row["quantity"]) <= 0: raise ValueError("Quantity must be above 0.")
            row["amount"] = f"{int(row['quantity']) * num(row['unit_price']):.2f}"
        if m == "Pharmacy Sales":
            med = self.db.get("Medicines", row["medicine_id"])
            if med["expiry"] < str(date.today()): raise ValueError("This medicine has expired.")
            if not 0 < int(row["quantity"]) <= int(med["stock"]): raise ValueError(f"Stock available: {med['stock']}.")
            row["unit_price"] = f"{num(med['price']):.2f}"
            row["total"], row["date"] = f"{num(med['price']) * int(row['quantity']):.2f}", str(date.today())
            if med.get("purchase_price"):   
                row["cost"] = f"{num(med['purchase_price']) * int(row['quantity']):.2f}"

    def room_stay(self, room, start, end):
        """(days, daily rate) for a stay. The same day counts as one day."""
        if not room: return None
        try:
            first = datetime.strptime(start, "%Y-%m-%d").date()
            last = datetime.strptime(end, "%Y-%m-%d").date() if end else date.today()
            return max(1, (last - first).days), float(room["rate"])
        except ValueError:
            return None

    def item_dialog(self, add):
        """Small window to add a bill line without typing the name:qty:price format."""
        win = tk.Toplevel(self, bg=WHITE, padx=22, pady=18)
        win.title("Add bill item"); win.resizable(False, False); win.transient(self)
        entries = []
        for i, text in enumerate(("Item", "Quantity", "Price each")):
            tk.Label(win, text=text, bg=WHITE, fg=MUTED).grid(row=i, column=0, sticky="w", padx=(0, 10), pady=3)
            entry = ttk.Entry(win, width=26); entry.grid(row=i, column=1, pady=3); entries.append(entry)
        entries[1].insert(0, "1")
        preview = tk.Label(win, text="", bg=WHITE, fg=ACCENT_DARK, font=("Segoe UI", 11, "bold"))
        preview.grid(row=3, columnspan=2, pady=6)

        def line():
            name, qty, price = (e.get().strip() for e in entries)
            if not name or ":" in name or ";" in name: raise ValueError("Enter an item name without : or ;")
            text = f"{name}:{qty}:{price}"
            bill_lines(text)
            return text

        def update(*_):
            try: preview.configure(text=f"Amount: {float(entries[1].get()) * float(entries[2].get()):,.2f}")
            except ValueError: preview.configure(text="")

        def done(*_):
            try: text = line()
            except ValueError as err: return messagebox.showerror("Add item", str(err), parent=win)
            add(text); win.destroy()

        for entry in entries:
            entry.bind("<KeyRelease>", update); entry.bind("<Return>", done)
        ttk.Button(win, text="Add to bill", style="Go.TButton", command=done).grid(row=4, columnspan=2, sticky="ew")
        entries[0].focus()
        try: win.grab_set()
        except tk.TclError: pass

    def totals(self, bill):
        total = round(sum(q * p for _n, q, p in bill_lines(bill["items"])), 2)
        paid = sum(p[1] for p in bill.get("payments", []))
        bill.update(total=f"{total:.2f}", paid=f"{paid:.2f}", balance=f"{total - paid:.2f}",
                    status="Paid" if total - paid < .005 else "Partial" if paid else "Pending")

    def after_save(self, m, row, old, preset):
        if m == "Admissions":
            if old.get("status") == "Discharged": return
            if old.get("room_id") and old["room_id"] != row["room_id"]:
                self.db.get("Rooms", old["room_id"])["status"] = "Available"
            admitted = row["status"] == "Admitted"
            self.db.get("Rooms", row["room_id"])["status"] = "Occupied" if admitted else "Available"
            self.db.get("Patients", row["patient_id"])["status"] = row["status"]
            row["discharge_date"] = "" if admitted else str(date.today())
        if m in ("Purchases", "Pharmacy Sales"):
            med = self.db.get("Medicines", row["medicine_id"])
            med["stock"] = str(int(med["stock"]) + int(row["quantity"]) * (1 if m == "Purchases" else -1))
        if m == "Purchases": med["purchase_price"] = row["unit_price"]
        if m == "Pharmacy Sales":
            if preset and preset["medicine_id"] == row["medicine_id"]: preset["status"] = "Dispensed"
            self.receipt(m, row)
        self.db.save()

    def receipt(self, m, r):
        folder = os.path.join(HERE, "receipts"); os.makedirs(folder, exist_ok=True)
        cur = self.db.settings()["currency"]
        if m == "Billing":
            buyer, items = self.label("Patients", r["patient_id"]), r["items"].replace(";", "\n ")
            extra = f"Paid: {cur} {r['paid']}\nBalance: {cur} {r['balance']}\n"
        else:
            buyer, items, extra = r["buyer"], f"{self.label('Medicines', r['medicine_id'])} x {r['quantity']}", ""
            if r.get("unit_price"): items += f" @ {cur} {r['unit_price']}"
        path = os.path.join(folder, r["id"] + ".txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"{self.db.settings()['hospital']}\nBill ID: {r['id']}\nBuyer: {buyer}\nDate: {date.today()}\n"
                    f"Items:\n {items}\nTotal: {cur} {r['total']}\n{extra}Mode: {r['mode']}\n")
        messagebox.showinfo("Receipt", f"Saved to {path}")

    def count_up(self, label, value):
        text = str(value)
        digits = text.split()[-1].replace(",", "")
        if not digits.isdigit(): return
        prefix = text[:-len(text.split()[-1])]
        def step(t):
            label.configure(text=value if t >= 1 else f"{prefix}{int(int(digits) * t):,}")
        animate(label, 800, step)

    def hover_card(self, card):
        def change(event, target):
            first = str(card["highlightbackground"])
            animate(card, 180, lambda t: card.configure(highlightbackground=mix(first, target, t)))
        card.bind("<Enter>", lambda e: change(e, ACCENT))
        card.bind("<Leave>", lambda e: change(e, BORDER))

    def dashboard(self):
        role, cur, today = self.user["role"], self.db.settings()["currency"], str(date.today())
        all_ = self.db.all
        low = sum(num(x["stock"]) <= num(self.db.settings()["low_stock"]) for x in all_("Medicines"))
        expired = sum(x["expiry"] < today for x in all_("Medicines"))
        payments = [p for b in all_("Billing") for p in b.get("payments", [])]
        payments += [[s["date"], num(s["total"]), s["mode"]] for s in all_("Pharmacy Sales")]
        appts = sum(a["date"] == today for a in self.rows("Appointments"))
        free = sum(r["status"] == "Available" for r in all_("Rooms"))
        if role == "Admin":
            cards = {"Patients": len(all_("Patients")), "Staff": len(all_("Staff")),
                     "Doctors on duty": len({s["staff"] for s in all_("Schedules") if s["date"] == today
                        and s["status"] != "Off" and s["staff"] in self.choices("Doctor")}),
                     "Revenue received": f"{cur} {sum(p[1] for p in payments):,.0f}",
                     "Pending": f"{cur} {sum(num(b['balance']) for b in all_('Billing')):,.0f}",
                     "Pharmacy sales": f"{cur} {sum(num(s['total']) for s in all_('Pharmacy Sales')):,.0f}",
                     "Free beds": free, "Low stock": low,
                     "Purchase total": f"{cur} {sum(num(p['amount']) for p in all_('Purchases')):,.0f}",
                     "Pharmacy profit": f"{cur} {sum(num(x['total']) - num(x['cost']) for x in all_('Pharmacy Sales') if 'cost' in x):,.0f}"}
        elif role == "Pharmacist":
            cards = {"Low stock": low, "Expired": expired, "Pending prescriptions":
                     sum(p["status"] == "Pending" for p in all_("Prescriptions")),
                     "Sales total": f"{cur} {sum(num(x['total']) for x in all_('Pharmacy Sales')):,.0f}",
                     "Purchase total": f"{cur} {sum(num(x['amount']) for x in all_('Purchases')):,.0f}"}
        elif role == "Receptionist":
            cards = {"Appointments today": appts, "Patients": len(all_("Patients")), "Free beds": free}
        else:
            cards = {"My patients": len(self.rows("Patients"))}
            if role == "Doctor": cards["Appointments today"] = appts
            else: cards["Admitted"] = sum(a["status"] == "Admitted" for a in self.rows("Admissions"))
        icon_map = {"Patients": "♙", "Staff": "♧", "Doctors on duty": "✚", "Revenue received": "₹",
                    "Pending": "◷", "Pharmacy sales": "▤", "Free beds": "▦", "Low stock": "!",
                    "Expired": "⌛", "Pending prescriptions": "▧", "Appointments today": "◷",
                    "My patients": "♡", "Admitted": "⇥",
                    "Purchase total": "↧", "Pharmacy profit": "↗", "Sales total": "▤"}
        per_row = 5 if len(cards) > 8 else 4
        grid = tk.Frame(self.body, bg=BG)
        grid.pack(fill="x", pady=(0, 16))
        for i, (name, value) in enumerate(cards.items()):
            grid.columnconfigure(i % per_row, weight=1, uniform="card")
            card = tk.Frame(grid, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
            card.grid(row=i // per_row, column=i % per_row, sticky="nsew", padx=5, pady=5)
            stripe = tk.Frame(card, bg=(ACCENT, "#E0915A", "#4A7FD4", "#8B6CCB")[i % 4], height=4)
            stripe.pack(fill="x")
            inner = tk.Frame(card, bg=WHITE, padx=17, pady=11)
            inner.pack(fill="both", expand=True)
            tk.Label(inner, text=icon_map.get(name, "•"), bg=PALE_TEAL, fg=ACCENT_DARK,
                     font=("Segoe UI Symbol", 15, "bold"), width=3, pady=4).pack(anchor="w")
            number = tk.Label(inner, text=value, bg=WHITE, fg=INK, font=("Segoe UI", 20, "bold"))
            number.pack(anchor="w", pady=(8, 0))
            tk.Label(inner, text=name, bg=WHITE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
            self.count_up(number, value)
            self.hover_card(card)
        if role != "Admin": return
        billed, months, status = {}, {}, {}
        for b in all_("Billing"):
            n = self.db.get("Patients", b["patient_id"])["name"]; billed[n] = billed.get(n, 0) + num(b["total"])
        for d, amt, _m in payments: months[d[:7]] = months.get(d[:7], 0) + amt
        for p in all_("Patients"): status[p["status"]] = status.get(p["status"], 0) + 1
        section = tk.Frame(self.body, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
        section.pack(fill="both", expand=True, pady=(0, 8))
        tk.Label(section, text="Performance overview", bg=WHITE, fg=INK,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=18, pady=(14, 0))
        charts = tk.Canvas(section, bg=WHITE, highlightthickness=0, height=390)
        charts.pack(fill="both", expand=True, padx=8, pady=8)
        grow = {"t": 0.0}
        def draw(_event=None):
            charts.delete("all")
            width, h, t = charts.winfo_width(), charts.winfo_height(), grow["t"]
            third = width / 3
            if width < 300 or h < 180: return
            for i, (head, data) in enumerate((("Top patients by billed amount", sorted(billed.items(), key=lambda x: -x[1])[:5]),
                                              ("Revenue by month", sorted(months.items())[-6:]))):
                x0 = i * third + 20
                charts.create_text(x0, 22, text=head, anchor="w", fill=INK,
                                   font=("Segoe UI", 10, "bold"))
                if not data: charts.create_text(x0, h / 2, text="No bills or sales yet", anchor="w", fill=MUTED)
                top = max([v for _k, v in data] + [1]); step = (third - 40) / max(len(data), 1)
                for j, (k, v) in enumerate(data):
                    x = x0 + j * step; y = h - 40 - (h - 110) * v / top * t
                    charts.create_rectangle(x + 6, y, x + step - 6, h - 40,
                                             fill=ACCENT if i == 0 else "#E0915A", width=0)
                    charts.create_text(x + step / 2, y - 10, text=f"{v:,.0f}", fill=INK)
                    charts.create_text(x + step / 2, h - 24, text=k[:9], fill=MUTED)
            x0, start, size = 2 * third + 20, 90.0, max(40, min(third - 60, h - 140))
            charts.create_text(x0, 22, text="Patients by status", anchor="w", fill=INK)
            for j, (k, v) in enumerate(status.items()):
                color = (ACCENT, "#5EEAD4", "#4A7FD4", "#E0915A")[j % 4]
                ext = min(359.9, 360 * v / max(sum(status.values()), 1)) * t
                charts.create_arc(x0, 45, x0 + size, 45 + size, start=start, extent=ext, fill=color, outline=WHITE)
                charts.create_rectangle(x0, h - 70 + j * 20, x0 + 12, h - 58 + j * 20, fill=color, width=0)
                charts.create_text(x0 + 20, h - 64 + j * 20, text=f"{k}: {v}", anchor="w", fill=INK)
                start += ext
        charts.bind("<Configure>", draw)
        def step(t):
            grow["t"] = t
            draw()
        animate(charts, 900, step)

    def access_page(self):
        role = tk.StringVar(value="Doctor")
        pick = ttk.Combobox(self.body, textvariable=role, values=list(DEFAULT_ACCESS), state="readonly"); pick.pack(anchor="w")
        grid = ttk.Frame(self.body); grid.pack(anchor="w", pady=8); boxes = {}
        def load(*_):
            for w in grid.winfo_children(): w.destroy()
            saved = self.db.data.get("Access", {}).get(role.get(), DEFAULT_ACCESS[role.get()])
            for i, m in enumerate(m for m in MODULES if m != "Users"):
                ttk.Label(grid, text=m).grid(row=i, column=0, sticky="w", padx=(0, 20))
                for j, (a, text) in enumerate(zip("VAED", ("View", "Add", "Edit", "Delete"))):
                    boxes[m, a] = tk.BooleanVar(value=a in saved.get(m, ""))
                    ttk.Checkbutton(grid, text=text, variable=boxes[m, a]).grid(row=i, column=j + 1, padx=8)
        def save():
            new = {m: "".join(a for a in "VAED" if boxes[m, a].get()) for m in MODULES if m != "Users"}
            new = {m: ("V" + v.replace("V", "")) if v else "" for m, v in new.items()}
            self.db.data.setdefault("Access", {})[role.get()] = new
            self.db.log(self.user["username"], f"Changed access for {role.get()}")
            self.toast("Access updated. It applies at next sign in.")
        pick.bind("<<ComboboxSelected>>", load); load()
        ttk.Button(self.body, text="Save access", style="Go.TButton", command=save).pack(anchor="w")

    def settings_page(self):
        entries = {}
        for k, v in self.db.settings().items():
            ttk.Label(self.body, text=title(k)).pack(anchor="w")
            entries[k] = ttk.Entry(self.body, width=36); entries[k].insert(0, v); entries[k].pack(anchor="w", pady=(2, 10))
        def save():
            if not entries["low_stock"].get().isdigit(): return messagebox.showerror("Settings", "Low stock must be a number.")
            self.db.settings().update({k: e.get() for k, e in entries.items()})
            self.db.log(self.user["username"], "Changed settings"); self.toast("Settings saved")
        ttk.Button(self.body, text="Save settings", style="Go.TButton", command=save).pack(anchor="w")

    def logs_page(self):
        self.table(self.body, ["time", "user", "action"],
                   [(x["time"], x["user"], x["action"]) for x in reversed(self.db.all("Logs"))])

    def backup_page(self):
        def backup():
            path = filedialog.asksaveasfilename(defaultextension=".json", initialfile=f"backup-{date.today()}.json")
            if path: self.db.save(); shutil.copy(self.db.path, path)
        def restore():
            path = filedialog.askopenfilename(filetypes=[("Backup", "*.json")])
            if not path or not messagebox.askyesno("Restore", "Replace all current data with this backup?"): return
            try:
                with open(path, encoding="utf-8") as f: data = json.load(f)
                assert data["Users"]
            except Exception:
                return messagebox.showerror("Restore", "That is not a valid backup file.")
            self.db.data = data; self.db.save(); self.login_screen()
        ttk.Button(self.body, text="Back up data", command=backup).pack(anchor="w", pady=4)
        ttk.Button(self.body, text="Restore backup", command=restore).pack(anchor="w")

    def profile_page(self):
        u = self.user
        ttk.Label(self.body, text=f"Username: {u['username']}\nName: {u['staff']}\nRole: {u['role']}").pack(anchor="w")
        def change():
            pw = simpledialog.askstring("Password", "New password (6+ characters):", show="•")
            if pw is None: return
            if len(pw) < 6: return messagebox.showerror("Password", "Use at least 6 characters.")
            u["password"] = hash_pw(pw); self.db.log(u["username"], "Changed password")
            self.toast("Password changed")
        ttk.Button(self.body, text="Change password", command=change).pack(anchor="w", pady=10)

if __name__ == "__main__":
    App().mainloop()
