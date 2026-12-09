"""Live animated diagram of the Flood Looper system for the tkinter GUI.

Shows rain, the storage tank (level + water quality), soil and sprinklers, the
RO filter and brine tank, and the tide gate to the canal. Updates the moment an
input changes, and animates water flow for the chosen ACTION.
Pure tkinter Canvas: no extra packages, runs on a Raspberry Pi."""
import math
import random
import tkinter as tk

W, H = 520, 470
SKY, GROUND = "#0b2a40", "#3b2f22"
WATER = {"clear": "#3fa9f5", "cloudy": "#8aa6b8", "muddy": "#8b6a3e"}
SOIL = {"dry": "#c9a46a", "damp": "#7a5a35", "saturated": "#3e2c1a"}
TIDE_Y = {"low": 350, "normal": 320, "high": 285, "king tide": 250}
RAIN_DROPS = {"none": 0, "light": 12, "heavy": 35, "extreme": 70}
RO_COLOR = {"none": "#4a5560", "ready": "#48bb78", "clogged": "#ed8936", "brine_full": "#fc8181"}
ACTION_COLOR = {"STORE": "#4fd1c5", "REUSE": "#48bb78", "PRE-DRAIN": "#ed8936",
                "RELEASE": "#ecc94b", "ESCALATE": "#fc8181", "FILTER": "#90cdf4"}

# Tank geometry
TX0, TY0, TX1, TY1 = 190, 165, 300, 330
# Gate position
GX = 395


class SystemView:
    def __init__(self, parent, bg="#062033"):
        self.c = tk.Canvas(parent, width=W, height=H, bg=SKY, highlightthickness=1,
                           highlightbackground="#1d4a66")
        self.state = {"rain": "none", "soil": "dry", "tank": 50.0, "tide": "normal",
                      "gate": "open", "water": "clear", "salty": False, "ro": "none"}
        self.action = None
        self.tick = 0
        self.drops = [(random.uniform(0, W), random.uniform(0, 110)) for _ in range(70)]
        self._loop()

    def grid(self, **kw):
        self.c.grid(**kw)

    def set_state(self, **kw):
        """Update inputs. Any change clears the old ACTION until Run is pressed."""
        changed = False
        for k, v in kw.items():
            if k == "tank":
                try:
                    v = max(0.0, min(100.0, float(v)))
                except (TypeError, ValueError):
                    continue
            if self.state.get(k) != v:
                self.state[k] = v
                changed = True
        if changed:
            self.action = None

    def set_action(self, action):
        self.action = action

    # ---------------- drawing ----------------
    def _loop(self):
        try:
            self._draw()
        except tk.TclError:
            return  # window closed
        self.tick += 1
        self.c.after(90, self._loop)

    def _draw(self):
        c, s, a = self.c, self.state, self.action
        c.delete("all")
        ground_y = 360

        # Sky, clouds, rain
        n = RAIN_DROPS.get(s["rain"], 0)
        if n:
            for cx in (90, 230, 380):
                for dx, dy, r in ((0, 0, 22), (22, -8, 26), (46, 0, 22)):
                    c.create_oval(cx + dx - r, 75 + dy - r, cx + dx + r, 75 + dy + r,
                                  fill="#5b6b78" if s["rain"] in ("heavy", "extreme") else "#8796a3",
                                  outline="")
            speed = 6 + 4 * ["light", "heavy", "extreme"].index(s["rain"])
            for i in range(n):
                x, y = self.drops[i]
                y = 95 + (y + self.tick * speed) % (ground_y - 95)
                c.create_line(x, y, x - 2, y + 8, fill="#9fd3ff")
        else:
            c.create_oval(440, 50, 490, 100, fill="#f6d365", outline="")
        c.create_text(10, 44, anchor="nw", fill="#cfe8f7", font=("Segoe UI", 9),
                      text=f"Rain: {s['rain']}")

        # Ground and soil
        c.create_rectangle(0, ground_y, W, H, fill=GROUND, outline="")
        c.create_rectangle(0, ground_y, 170, ground_y + 25, fill=SOIL[s["soil"]], outline="")
        if s["soil"] == "saturated":
            for px in (25, 80, 135):
                c.create_oval(px - 18, ground_y - 3, px + 18, ground_y + 5, fill="#3fa9f5", outline="")
        for px in (30, 75, 120, 155):  # plants
            c.create_line(px, ground_y, px, ground_y - 22, fill="#48bb78", width=3)
            c.create_oval(px - 7, ground_y - 30, px + 7, ground_y - 16, fill="#48bb78", outline="")
        c.create_text(85, ground_y + 40, fill="#cfe8f7", font=("Segoe UI", 9),
                      text=f"Soil: {s['soil']}")

        # Canal + tide (right of the gate)
        ty = TIDE_Y.get(s["tide"], 320)
        c.create_rectangle(GX + 15, ty, W, ground_y + 25, fill="#1f6fa8", outline="")
        for i in range(4):  # waves
            x = GX + 25 + i * 30 + (self.tick * 2) % 30
            c.create_arc(x, ty - 6, x + 20, ty + 6, start=0, extent=180, style="arc", outline="#9fd3ff")
        c.create_text((GX + W) / 2 + 5, ground_y + 40, fill="#cfe8f7", font=("Segoe UI", 9),
                      text=f"Canal / tide: {s['tide']}")

        # Tank
        lvl = s["tank"] / 100
        wy = TY1 - (TY1 - TY0) * lvl
        c.create_rectangle(TX0, TY0, TX1, TY1, outline="#cfe8f7", width=3)
        c.create_rectangle(TX0 + 2, wy, TX1 - 2, TY1 - 2, fill=WATER[s["water"]], outline="")
        if s["water"] != "clear":
            for i in range(10):
                x = TX0 + 8 + (i * 37 + self.tick) % (TX1 - TX0 - 16)
                y = wy + 6 + (i * 53) % max(8, int(TY1 - wy - 10))
                c.create_oval(x, y, x + 4, y + 4, fill="#5a4630" if s["water"] == "muddy" else "#c9d6df",
                              outline="")
        if s["salty"]:
            for i in range(8):
                x = TX0 + 10 + (i * 29) % (TX1 - TX0 - 20)
                y = wy + 10 + (i * 41) % max(10, int(TY1 - wy - 14))
                c.create_text(x, y, text="+", fill="white", font=("Segoe UI", 8, "bold"))
        y80 = TY1 - (TY1 - TY0) * 0.8
        c.create_line(TX0 - 6, y80, TX1 + 6, y80, fill="#fc8181", dash=(4, 3))
        c.create_text(TX1 + 10, y80, anchor="w", fill="#fc8181", font=("Segoe UI", 8), text="80%")
        c.create_text(TX1 + 10, TY0 + 8, anchor="w", fill="#eaf6ff", font=("Segoe UI", 11, "bold"),
                      text=f"Tank {s['tank']:.0f}%")
        c.create_text((TX0 + TX1) / 2, TY1 + 12, fill="#cfe8f7", font=("Segoe UI", 8),
                      text=s["water"] + (" + salty" if s["salty"] else ""))

        # Pipes
        pipe = "#7d8b96"
        c.create_line(TX1, TY1 - 15, GX, TY1 - 15, fill=pipe, width=6)          # to gate
        c.create_line(TX0, TY1 - 15, 150, TY1 - 15, 150, ground_y - 35, fill=pipe, width=6)  # to sprinklers
        c.create_line(TX0 + 20, TY0 - 30, TX0 + 20, TY0, fill=pipe, width=6)     # rain inflow

        # RO filter + brine tank (under the tank pipe)
        ro = s["ro"]
        rx0, ry0 = 205, 395
        c.create_line((TX0 + TX1) / 2, TY1, (TX0 + TX1) / 2, ry0, fill=pipe, width=4)
        c.create_rectangle(rx0, ry0, rx0 + 80, ry0 + 32, fill=RO_COLOR[ro], outline="#cfe8f7",
                           dash=(3, 2) if ro == "none" else None)
        c.create_text(rx0 + 40, ry0 + 16, fill="#062033", font=("Segoe UI", 9, "bold"),
                      text="RO filter" if ro != "none" else "no RO")
        bx0 = rx0 + 105
        c.create_rectangle(bx0, ry0 - 5, bx0 + 40, ry0 + 37, outline="#cfe8f7")
        bfill = 1.0 if ro == "brine_full" else (0.35 if ro != "none" else 0)
        if bfill:
            c.create_rectangle(bx0 + 1, ry0 + 37 - 42 * bfill, bx0 + 39, ry0 + 36, fill="#d9c27a", outline="")
        c.create_text(bx0 + 20, ry0 + 50, fill="#cfe8f7", font=("Segoe UI", 8), text="brine")
        c.create_line(rx0 + 80, ry0 + 16, bx0, ry0 + 16, fill=pipe, width=3)
        c.create_text(rx0 + 40, ry0 + 46, fill="#cfe8f7", font=("Segoe UI", 8),
                      text={"none": "not installed", "ready": "ready", "clogged": "CLOGGED",
                            "brine_full": "BRINE FULL"}[ro])

        # Gate
        gate_open = s["gate"] == "open"
        gy = TY1 - 15
        c.create_rectangle(GX - 4, gy - 60, GX + 14, gy + 30, outline="#cfe8f7")
        if gate_open:
            c.create_rectangle(GX - 2, gy - 58, GX + 12, gy - 22, fill="#48bb78", outline="")
        else:
            c.create_rectangle(GX - 2, gy - 25, GX + 12, gy + 28, fill="#fc8181", outline="")
        c.create_text(GX + 5, gy - 72, fill="#48bb78" if gate_open else "#fc8181",
                      font=("Segoe UI", 9, "bold"), text="GATE OPEN" if gate_open else "GATE CLOSED")
        if not gate_open and s["tide"] in ("high", "king tide"):
            c.create_text(GX + 5, gy - 86, fill="#fc8181", font=("Segoe UI", 8),
                          text="tide blocks release")

        # Animated flows
        def flow(points, color):
            c.create_line(*points, fill=color, width=3, dash=(6, 6), dashoffset=-(self.tick * 3) % 12)

        if s["rain"] != "none":
            flow((TX0 + 20, TY0 - 30, TX0 + 20, max(TY0, wy)), "#9fd3ff")
        if a in ("REUSE", "PRE-DRAIN"):
            flow((TX0, TY1 - 15, 150, TY1 - 15, 150, ground_y - 35), "#48bb78")
            self._spray(150, ground_y - 35)
        elif a == "RELEASE" and gate_open:
            flow((TX1, TY1 - 15, GX + 40, TY1 - 15), "#ecc94b")
        elif a == "FILTER":
            mid = (TX0 + TX1) / 2
            flow((mid, TY1, mid, ry0), "#90cdf4")
            flow((rx0 + 80, ry0 + 16, bx0, ry0 + 16), "#d9c27a")
            flow((rx0, ry0 + 16, 150, ry0 + 16, 150, ground_y - 35), "#48bb78")
            self._spray(150, ground_y - 35)

        # Action banner
        if a:
            col = ACTION_COLOR.get(a, "#eaf6ff")
            blink = a == "ESCALATE" and (self.tick // 5) % 2
            c.create_rectangle(2, 2, W - 2, 34, fill="#062033",
                               outline=col if not blink else "#062033", width=3)
            c.create_text(W / 2, 18, fill=col, font=("Segoe UI", 13, "bold"),
                          text=f"ACTION: {a}" + ("   ⚠ HUMAN OPERATOR NEEDED" if a == "ESCALATE" else ""))
        else:
            c.create_rectangle(2, 2, W - 2, 34, fill="#062033", outline="#1d4a66")
            c.create_text(W / 2, 18, fill="#8fb8cc", font=("Segoe UI", 10),
                          text="Press RUN DECISION to see the action")

    def _spray(self, x, y):
        for i in range(6):
            ang = -60 - i * 12
            r = 14 + (self.tick * 3 + i * 5) % 18
            dx, dy = r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))
            self.c.create_oval(x + dx - 2, y + dy - 2, x + dx + 2, y + dy + 2, fill="#9fd3ff", outline="")
