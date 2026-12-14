"""Live animated cut-away of a Flood Looper site, for the tkinter GUI.

Side view, left to right, the way the parts are laid out in real life:
  house roof + downspout -> street -> curb cut -> swale with first-flush
  diverter -> sealed storage tank buried under a park (level + salt sensors,
  soil sensor, sprinklers) -> control cabinet (Raspberry Pi, pump, RO filter)
  + brine tank -> seawall with one-way tide gate -> canal.

Redraws the moment an input changes, and animates the water path for the
chosen ACTION. Pure tkinter Canvas: no extra packages, runs on a Raspberry Pi."""
import math
import random
import tkinter as tk

W, H = 720, 480
G = 290                     # ground surface y
SKY = "#0b2a40"
WATER = {"clear": "#3fa9f5", "cloudy": "#8aa6b8", "muddy": "#8b6a3e"}
SOIL = {"dry": "#8a6a45", "damp": "#5e4429", "saturated": "#3a2a19"}
GRASS = {"dry": "#a8b860", "damp": "#58a45c", "saturated": "#3f8a52"}
TIDE_Y = {"low": G + 95, "normal": G + 62, "high": G + 22, "king tide": G - 4}
RAIN_DROPS = {"none": 0, "light": 14, "heavy": 40, "extreme": 80}
RO_COLOR = {"none": "#4a5560", "ready": "#48bb78", "clogged": "#ed8936", "brine_full": "#fc8181"}
ACTION_COLOR = {"STORE": "#4fd1c5", "REUSE": "#48bb78", "PRE-DRAIN": "#ed8936",
                "RELEASE": "#ecc94b", "ESCALATE": "#fc8181", "FILTER": "#90cdf4"}
PIPE = "#7d8b96"
LABEL = "#cfe8f7"

# Part positions
TX0, TY0, TX1, TY1 = 320, G + 28, 480, G + 152      # storage tank under the park
CAB0, CAB1 = 495, 572                               # control cabinet x-range
WALL0, WALL1 = 610, 620                             # seawall
OUT_Y = G + 132                                     # outfall pipe height
SPRINKLERS = (345, 390, 435)
RO_CARTS = ((CAB0 + 40, "S"), (CAB0 + 53, "C"), (CAB0 + 66, "M"))   # x, label


def _f(size, bold=False):
    return ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)


class SystemView:
    def __init__(self, parent, bg="#062033"):
        self.c = tk.Canvas(parent, width=W, height=H, bg=SKY, highlightthickness=1,
                           highlightbackground="#1d4a66")
        self.state = {"rain": "none", "soil": "dry", "tank": 50.0, "tide": "normal",
                      "gate": "open", "water": "clear", "salty": False, "ro": "none"}
        self.action = None
        self.tick = 0
        self.drops = [(random.uniform(0, W), random.uniform(0, 200)) for _ in range(80)]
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

    def _loop(self):
        try:
            self._draw()
        except tk.TclError:
            return  # window closed
        self.tick += 1
        self.c.after(90, self._loop)

    # ---------------- helpers ----------------
    def _flow(self, pts, color, width=3):
        self.c.create_line(*pts, fill=color, width=width, dash=(6, 6),
                           dashoffset=-(self.tick * 3) % 12)

    def _pipe(self, pts, width=5):
        self.c.create_line(*pts, fill=PIPE, width=width, joinstyle="round", capstyle="round")

    def _spray(self, x, y):
        for i in range(7):
            ang = math.radians(-35 - i * 18)
            r = 6 + (self.tick * 3 + i * 5) % 16
            dx, dy = r * math.cos(ang), r * math.sin(ang)
            self.c.create_oval(x + dx - 2, y + dy - 2, x + dx + 2, y + dy + 2,
                               fill="#9fd3ff", outline="")

    def _label(self, x, y, text, color=LABEL, size=7, anchor="center", bold=False):
        self.c.create_text(x, y, text=text, fill=color, font=_f(size, bold), anchor=anchor)

    # ---------------- scene ----------------
    def _draw(self):
        c, s, a = self.c, self.state, self.action
        c.delete("all")
        raining = s["rain"] != "none"
        gate_open = s["gate"] == "open"
        # Only REUSE and PRE-DRAIN disperse water. FILTER treats it, ESCALATE/STORE hold it.
        irrigate = a in ("REUSE", "PRE-DRAIN")

        # --- sky + rain ---
        n = RAIN_DROPS.get(s["rain"], 0)
        if n:
            dark = s["rain"] in ("heavy", "extreme")
            for cx in (70, 250, 430, 620):
                for dx, dy, r in ((0, 0, 20), (20, -8, 25), (42, 0, 20)):
                    c.create_oval(cx + dx - r, 70 + dy - r, cx + dx + r, 70 + dy + r,
                                  fill="#5b6b78" if dark else "#8796a3", outline="")
            speed = 6 + 4 * ["light", "heavy", "extreme"].index(s["rain"])
            for i in range(n):
                x, y = self.drops[i]
                y = 92 + (y + self.tick * speed) % (G - 92)
                c.create_line(x, y, x - 2, y + 8, fill="#9fd3ff")
        else:
            c.create_oval(640, 48, 685, 93, fill="#f6d365", outline="")
        self._label(8, 42, f"Rain: {s['rain']}", size=9, anchor="nw")

        # --- underground fill ---
        c.create_rectangle(0, G, WALL0, H, fill=SOIL[s["soil"]], outline="")

        # --- house + downspout ---
        c.create_rectangle(10, G - 70, 78, G, fill="#c8b89a", outline="#6b5a40")
        c.create_polygon(4, G - 70, 44, G - 102, 84, G - 70, fill="#7a3b2e", outline="")
        c.create_rectangle(36, G - 28, 52, G, fill="#5a4630", outline="")
        c.create_rectangle(18, G - 55, 32, G - 40, fill="#9fd3ff", outline="")
        self._pipe((84, G - 70, 86, G - 70, 86, G + 10, 232, G + 10), 4)   # gutter + downspout
        self._label(44, G - 110, "roof")

        # --- street + curb cut ---
        c.create_rectangle(92, G, 222, G + 10, fill="#3c3f44", outline="")
        for x in range(100, 215, 28):
            c.create_line(x, G + 5, x + 12, G + 5, fill="#e2c044", width=2)
        c.create_rectangle(222, G - 8, 228, G + 10, fill="#9aa0a6", outline="")
        c.create_rectangle(222, G - 3, 228, G + 2, fill=SKY, outline="")      # the cut
        self._label(157, G + 22, "street")
        self._label(225, G - 16, "curb cut")
        # street flooding (what Flood Looper tries to prevent)
        depth = 0
        if s["rain"] in ("heavy", "extreme") and (s["tank"] >= 80 or s["soil"] == "saturated"):
            depth = 6
        if a == "ESCALATE" or (s["rain"] == "extreme" and s["tank"] >= 90):
            depth = 11
        if depth:
            c.create_rectangle(92, G - depth, 222, G, fill="#3fa9f5", outline="", stipple="gray50")
            self._label(150, G - depth - 8, "street flooding", color="#fc8181", bold=True)

        # --- swale + first-flush diverter ---
        c.create_polygon(228, G, 246, G + 24, 290, G + 24, 308, G, fill=SOIL["saturated"], outline="")
        for px in (250, 268, 286):
            c.create_line(px, G + 22, px, G + 8, fill="#48bb78", width=2)
            c.create_oval(px - 4, G + 4, px + 4, G + 12, fill="#48bb78", outline="")
        c.create_rectangle(240, G + 36, 272, G + 56, fill="#5a4630", outline="#9aa0a6")
        self._label(256, G + 46, "1st", size=6)
        self._pipe((256, G + 24, 256, G + 36), 3)                                # dirty first flush
        self._pipe((290, G + 24, 290, G + 52, TX0, G + 52), 5)                   # clean water to tank
        self._label(268, G + 66, "swale +\nfirst-flush")

        # --- park surface, trees, sprinklers, soil sensor ---
        c.create_rectangle(308, G - 4, CAB0 - 4, G, fill=GRASS[s["soil"]], outline="")
        for tx in (322, 470):
            c.create_rectangle(tx - 3, G - 34, tx + 3, G - 4, fill="#6b4a2b", outline="")
            c.create_oval(tx - 16, G - 62, tx + 16, G - 30, fill="#2f855a", outline="")
        if s["soil"] == "saturated":
            for px in (360, 412):
                c.create_oval(px - 14, G - 5, px + 14, G + 1, fill="#3fa9f5", outline="")
        self._pipe((CAB0 + 10, G - 12, CAB0 + 10, G + 16, SPRINKLERS[0], G + 16), 4)
        for sx in SPRINKLERS:
            self._pipe((sx, G + 16, sx, G - 6), 3)
            c.create_oval(sx - 3, G - 9, sx + 3, G - 3, fill="#9aa0a6", outline="")
        c.create_line(412, G - 14, 412, G + 12, fill="#f6d365", width=2)         # soil sensor stake
        c.create_rectangle(408, G - 20, 416, G - 13, fill="#f6d365", outline="")
        self._label(412, G - 36, "soil sensor", color="#f6d365", size=6)
        self._label(395, G - 84, "park", size=8)

        # --- storage tank (sealed, buried) ---
        lvl = s["tank"] / 100
        wy = TY1 - (TY1 - TY0) * lvl
        tank_outline = ACTION_COLOR["STORE"] if a == "STORE" else "#cfe8f7"
        c.create_rectangle(TX0, TY0, TX1, TY1, fill="#1a2c38", outline=tank_outline, width=3)
        c.create_rectangle(TX0 + 2, wy, TX1 - 2, TY1 - 2, fill=WATER[s["water"]], outline="")
        if s["water"] != "clear":
            for i in range(12):
                x = TX0 + 8 + (i * 37 + self.tick) % (TX1 - TX0 - 16)
                y = wy + 6 + (i * 53) % max(8, int(TY1 - wy - 10))
                c.create_oval(x, y, x + 4, y + 4,
                              fill="#5a4630" if s["water"] == "muddy" else "#c9d6df", outline="")
        if s["salty"]:
            for i in range(10):
                x = TX0 + 10 + (i * 29) % (TX1 - TX0 - 20)
                y = wy + 10 + (i * 41) % max(10, int(TY1 - wy - 14))
                c.create_text(x, y, text="+", fill="white", font=_f(8, True))
        y80 = TY1 - (TY1 - TY0) * 0.8
        c.create_line(TX0, y80, TX1, y80, fill="#fc8181", dash=(4, 3))
        self._label(TX1 - 6, y80 - 7, "80%", color="#fc8181", anchor="e")
        # level sensor (ultrasonic, top) + salt sensor (conductivity probe)
        c.create_rectangle(360, TY0 - 7, 376, TY0, fill="#f6d365", outline="")
        c.create_line(438, TY0, 438, TY1 - 20, fill="#f6d365", width=2)
        self._label((TX0 + TX1) / 2, TY1 + 12,
                    f"STORAGE TANK  {s['tank']:.0f}%  ({s['water']}{', salty' if s['salty'] else ''})",
                    color="#eaf6ff", size=8, bold=True)
        self._label(368, TY0 + 10, "level sensor", color="#f6d365", size=6)
        self._label(434, TY1 - 12, "salt sensor", color="#f6d365", size=6, anchor="e")

        # --- control cabinet (Pi, pump, RO) + brine tank ---
        ro = s["ro"]
        self._pipe((TX1 - 12, TY0, TX1 - 12, G + 6, CAB0 + 22, G + 6, CAB0 + 22, G - 14), 5)  # tank riser
        c.create_rectangle(CAB0, G - 115, CAB1, G, fill="#4a5560", outline="#9aa0a6", width=2)
        c.create_line(CAB1 - 10, G - 115, CAB1 - 10, G - 140, fill="#9aa0a6", width=2)  # antenna
        c.create_oval(CAB1 - 14, G - 144, CAB1 - 6, G - 136, fill="#9aa0a6", outline="")
        c.create_rectangle(CAB0 + 6, G - 111, CAB0 + 36, G - 97, fill="#2f855a", outline="")
        self._label(CAB0 + 21, G - 104, "Pi", color="white", size=7, bold=True)
        led = "#fc8181" if a == "ESCALATE" and (self.tick // 4) % 2 else (
            "#48bb78" if a else "#ecc94b")
        c.create_oval(CAB0 + 50, G - 110, CAB0 + 59, G - 101, fill=led, outline="")
        c.create_oval(CAB0 + 10, G - 30, CAB0 + 34, G - 6, fill="#2d3748", outline="#9aa0a6")
        self._label(CAB0 + 22, G - 18, "pump", size=6)
        # RO treatment train: sediment prefilter -> carbon prefilter -> RO membrane
        for rx, tag in RO_CARTS:
            c.create_rectangle(rx, G - 84, rx + 9, G - 36, fill=RO_COLOR[ro], outline="#cfe8f7",
                               dash=(2, 2) if ro == "none" else None)
            self._label(rx + 4.5, G - 90, tag, size=6, bold=True,
                        color="#eaf6ff" if ro != "none" else "#8fb8cc")
        c.create_rectangle(RO_CARTS[2][0] - 1, G - 85, RO_CARTS[2][0] + 10, G - 35,
                           outline="#f6d365", width=1)                         # highlight the membrane
        self._label(CAB0 + 58, G - 9, "RO unit" if ro != "none" else "no RO", size=6)
        self._label(CAB0 - 8, G - 104, "S = sediment  C = carbon  M = RO membrane",
                    size=6, anchor="e", color="#f6d365" if ro != "none" else "#8fb8cc")
        self._label((CAB0 + CAB1) / 2, G - 150, "CONTROL\nCABINET", size=7, bold=True)
        # brine tank
        bx0, bx1 = CAB1 + 6, WALL0 - 6
        c.create_rectangle(bx0, G - 50, bx1, G, outline="#cfe8f7", fill="#1a2c38")
        bfill = 1.0 if ro == "brine_full" else (0.35 if ro != "none" else 0)
        if bfill:
            c.create_rectangle(bx0 + 1, G - 50 * bfill, bx1 - 1, G - 1, fill="#d9c27a", outline="")
        self._pipe((CAB1, G - 40, bx0, G - 40), 3)
        self._label((bx0 + bx1) / 2, G - 58, "brine", size=6)

        # --- seawall, tide gate, canal ---
        ty = TIDE_Y.get(s["tide"], G + 62)
        c.create_rectangle(WALL1, ty, W, H, fill="#1f6fa8", outline="")
        for i in range(3):
            x = WALL1 + 6 + i * 20 + (self.tick * 2) % 20
            c.create_arc(x, ty - 5, x + 14, ty + 5, start=0, extent=180, style="arc", outline="#9fd3ff")
        c.create_rectangle(WALL0, G - 12, WALL1, H, fill="#9aa0a6", outline="")
        self._label(WALL0 - 4, H - 14, "seawall", size=6, anchor="e")
        self._pipe((TX1, OUT_Y, WALL0, OUT_Y), 6)                                  # outfall pipe
        if gate_open:
            c.create_line(WALL1, OUT_Y - 9, WALL1 + 16, OUT_Y + 7, fill="#48bb78", width=5)
        else:
            c.create_line(WALL1 + 2, OUT_Y - 10, WALL1 + 2, OUT_Y + 10, fill="#fc8181", width=5)
        self._label(672, OUT_Y + 26, "TIDE GATE\n" + ("OPEN" if gate_open else "CLOSED"),
                    color="#48bb78" if gate_open else "#fc8181", size=7, bold=True)
        if not gate_open and s["tide"] in ("high", "king tide"):
            self._label(672, OUT_Y + 54, "blocks backflow", color="#fc8181", size=6)
        self._label(670, G - 30, f"canal ({s['tide']})", size=7)

        # --- animated water paths ---
        if raining:
            self._flow((86, G - 60, 86, G + 10, 232, G + 10), "#9fd3ff", 2)     # roof
            self._flow((100, G - 2, 226, G - 2, 250, G + 20), "#9fd3ff", 2)    # street -> curb cut
            self._flow((290, G + 24, 290, G + 52, TX0, G + 52), "#9fd3ff", 2)  # swale -> tank
        sprinkler_line = (CAB0 + 10, G - 12, CAB0 + 10, G + 16, SPRINKLERS[0], G + 16)
        riser = (TX1 - 12, max(TY0, wy), TX1 - 12, G + 6, CAB0 + 22, G - 14)
        riser = (TX1 - 12, max(TY0, wy), TX1 - 12, G + 6, CAB0 + 22, G + 6, CAB0 + 22, G - 14)
        status_y = TY1 + 28
        if a in ("REUSE", "PRE-DRAIN"):
            self._flow(riser, "#48bb78")
            self._flow(sprinkler_line, "#48bb78")
            if a == "REUSE":
                self._label(CAB0 - 6, G - 125, "+ business supply", color="#48bb78",
                            size=7, anchor="e")
        elif a == "FILTER":
            # Treat only: tank -> sediment -> carbon -> RO membrane. Brine goes to the
            # brine tank. Clean water is held, NOT sprayed on the park.
            self._flow(riser, "#90cdf4")
            (sx, _), (cx, _), (mx, _) = RO_CARTS
            self._flow((CAB0 + 30, G - 22, sx + 4, G - 22, sx + 4, G - 80, cx + 4, G - 80,
                        cx + 4, G - 40, mx + 4, G - 40, mx + 4, G - 80), "#90cdf4", 2)
            self._flow((CAB1, G - 40, bx0, G - 40), "#d9c27a")
            self._label(CAB0 + 38, G + 20, "clean water held\n(no spraying)", color="#90cdf4", size=6)
        elif a == "RELEASE" and gate_open:
            self._flow((TX1, OUT_Y, WALL1 + 30, OUT_Y + 10), "#ecc94b", 4)
        if irrigate:
            for sx in SPRINKLERS:
                self._spray(sx, G - 8)

        # --- status line under the tank so the picture says what the action is doing ---
        if a == "STORE":
            self._label((TX0 + TX1) / 2, status_y, "STORING: valves closed, nothing leaves",
                        color=ACTION_COLOR["STORE"], size=7, bold=True)
        elif a == "ESCALATE":
            self._label((TX0 + TX1) / 2, status_y, "PUMP LOCKED: waiting for human operator",
                        color=ACTION_COLOR["ESCALATE"], size=7, bold=True)
        elif a == "RELEASE" and not gate_open:
            self._label((TX0 + TX1) / 2, status_y, "RELEASE BLOCKED: tide gate closed",
                        color=ACTION_COLOR["ESCALATE"], size=7, bold=True)

        # --- action banner ---
        if a:
            col = ACTION_COLOR.get(a, "#eaf6ff")
            blink = a == "ESCALATE" and (self.tick // 5) % 2
            c.create_rectangle(2, 2, W - 2, 34, fill="#062033",
                               outline=col if not blink else "#062033", width=3)
            c.create_text(W / 2, 18, fill=col, font=_f(13, True),
                          text=f"ACTION: {a}" + ("   ⚠ HUMAN OPERATOR NEEDED" if a == "ESCALATE" else ""))
        else:
            c.create_rectangle(2, 2, W - 2, 34, fill="#062033", outline="#1d4a66")
            c.create_text(W / 2, 18, fill="#8fb8cc", font=_f(10),
                          text="Press RUN DECISION to see the action")
