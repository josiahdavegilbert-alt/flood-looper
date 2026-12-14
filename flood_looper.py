#!/usr/bin/env python3
"""Flood Looper Control - Block 4 (Miami-Dade)
2027 Presidential SI Challenge school prototype. Simulation only, not an official flood warning.

Desktop GUI (tkinter) for Windows/Mac/Linux AND Raspberry Pi OS desktop.
  python flood_looper.py          -> GUI
  python flood_looper.py --cli     -> terminal mode (works headless on the Pi)
  python flood_looper.py --test    -> run the scenario test and print the score
  python flood_looper.py --daemon  -> background loop: read sensors, decide, log (kiosk mode)
      optional: --env coastal|inland   --lat 25.76 --lon -80.19   --interval 15
"""
import argparse, datetime, sys

# Windows consoles can choke on emoji; replace anything they can't show.
try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass

import rules, db, sensors, scenarios

SAFETY = ("Simulation only - not an official flood warning. Never drink stormwater; "
          "reuse means irrigation and non-potable supply with extra treatment. "
          "Follow Miami-Dade County and NWS alerts; call 911 in an emergency. "
          "Decisions use team-written rules, not trained machine learning. "
          "The RO filter makes water cleaner for non-potable reuse only; it is slow, "
          "so it never replaces releasing a nearly full tank.")

OPTS_RAIN = ["none", "light", "heavy", "extreme"]
OPTS_SOIL = ["dry", "damp", "saturated"]
OPTS_TIDE = ["low", "normal", "high", "king tide"]
OPTS_CANAL = ["low", "normal", "high"]
OPTS_ENV = ["coastal", "inland"]
OPTS_WATER = ["clear", "cloudy", "muddy"]
OPTS_RO = list(rules.RO_STATES)
OPTS_GATE = ["auto", "open", "closed"]
BRINE_NOTE = ("🧂 BRINE: reject water stays in the brine tank. Release it only at low/normal tide "
              "with the gate open. Never irrigate with brine.")


def resolve_gate(gate, tide):
    """The outfall gate is one-way and works by itself: it shuts when the water outside is
    high (high or king tide on the coast, a high canal inland) and opens otherwise.
    'auto' follows that level; 'open'/'closed' are manual overrides for testing."""
    if gate in ("open", "closed"):
        return gate
    return "closed" if tide in ("high", "king tide") else "open"


def site_line(site):
    """One line describing a checked site, or nothing when no site was checked."""
    if not site:
        return ""
    e = f"{site['elev_ft']} ft" if site.get("elev_ft") is not None else "elevation unknown"
    flag = " - LOW-LYING: 70% trigger at high/king tide" if site.get("elev_relevant") else ""
    return f"\n📍 SITE: {e}, FEMA zone {site.get('flood_zone', 'unknown')}{flag}"


def run_decision(rain, soil, tank, tide, water, salty, gate="auto", mode="MANUAL", ro="none",
                 site=None, env="coastal"):
    """env: 'coastal' uses the tide. 'inland' has no tide: the 'tide' value is then the
    canal level (low / normal / high), and there is no king tide."""
    if env == "inland" and tide not in OPTS_CANAL:
        tide = "normal"
    gate = resolve_gate(gate, tide)
    relevant = bool(site and site.get("elev_relevant"))
    elev = site.get("elev_ft") if site else None
    d = rules.decide(rain, soil, float(tank), tide, water, salty, gate, ro, relevant)
    p = rules.predict(float(tank), rain, soil, tide, d["action"], elev)
    rec = dict(rain=rain, soil=soil, tank=float(tank), tide=tide, water=water,
               salty=salty, gate=gate, ro=ro, env=env,
               pred_2h=p["tank_2h"], pred_6h=p["tank_6h"], **d)
    if site:
        rec.update(lat=site.get("lat"), lon=site.get("lon"), elev_ft=elev,
                   flood_zone=site.get("flood_zone"))
    rid = db.log(rec, mode)
    return rid, d, p


# ---------------- CLI ----------------

def cli(args):
    db.init()
    if args.test:
        results, score = scenarios.run()
        for x in results:
            mark = "OK " if x["correct"] else "MISS"
            print(f"#{x['n']:>2} {mark} expected {x['expected']:<9} got {x['got']:<9} "
                  f"{x['inputs']['rain']}/{x['inputs']['soil']}/{x['inputs']['tank']}%/"
                  f"{x['inputs']['tide']}/{x['inputs']['water']}")
        n = len(results)
        print(f"Score: {score}/{n}  (v1 1-10: {sum(x['correct'] for x in results[:10])}/10, "
              f"RO 11-18: {sum(x['correct'] for x in results[10:18])}/8, "
              f"gate 19-21: {sum(x['correct'] for x in results[18:21])}/3, "
              f"v0.2/site 22-{n}: {sum(x['correct'] for x in results[21:])}/{n - 21})")
        return
    if args.daemon:
        import time, weather
        env = args.env
        site = None
        if args.lat is not None and args.lon is not None:
            import site_context
            site = site_context.get_site_profile(args.lat, args.lon)
            if site["source"] in ("invalid coordinates", "couldn't verify"):
                print(f"Site: {site['source']} - default thresholds are used.")
                site = None
            else:
                site["lat"], site["lon"] = args.lat, args.lon
                print(f"Site: elevation {site['elev_ft']} ft, FEMA zone {site['flood_zone']}, "
                      f"low-lying: {'YES' if site['elev_relevant'] else 'no'} ({site['source']})")
        print(f"Flood Looper daemon ({env}). Ctrl+C to stop.")
        while True:
            try:
                s = sensors.read_all()
                fc = weather.get_forecast(site["lat"], site["lon"]) if site else weather.get_forecast()
                rain = fc["rain"] if fc else "none"
                notes = [] if fc else ["rain unverified, assumed none"]
                if env == "inland":
                    tide = "normal"
                    notes.append("canal level not measured, assumed normal")
                else:
                    tide, _src = weather.get_tide()
                    if tide is None:
                        tide = "normal"
                        notes.append("tide unverified, assumed normal")
                rid, d, p = run_decision(rain, s["soil"], s["tank"], tide,
                                         s["water"], s["salty"], mode="DAEMON", ro=s["ro"],
                                         site=site, env=env)
                srcs = set(s["sources"].values())
                if "simulated" in srcs:
                    notes.append("some sensor values are SIMULATED")
                print(f"[{datetime.datetime.now():%H:%M:%S}] rain {rain}, tide {tide}, tank {s['tank']}% "
                      f"-> {d['action']} (risk {d['risk']}, "
                      f"human check {'YES' if d['human_check'] else 'no'})"
                      + (f"  [{'; '.join(notes)}]" if notes else ""))
                time.sleep(args.interval * 60)
            except KeyboardInterrupt:
                print("Stopped.")
                return
    # one-shot manual
    if args.inputs:
        parts = [x.strip() for x in args.inputs.split(",")]
        if len(parts) not in (6, 7):
            print("Need 6 or 7 values: rain,soil,tank,tide,water,salty[,ro]  "
                  "e.g. none,damp,35,normal,clear,yes,ready")
            return
        rain, soil, tank, tide, water, salty = parts[:6]
        ro = parts[6] if len(parts) == 7 else "none"
        if ro not in rules.RO_STATES:
            print(f"RO status must be one of: {', '.join(rules.RO_STATES)}")
            return
        rid, d, p = run_decision(rain, soil, tank, tide, water, salty == "yes", ro=ro)
        print(f"ACTION: {d['action']}\nWHY: {d['why']}\nRISK: {d['risk']}\n"
              f"HUMAN CHECK: {'Yes' if d['human_check'] else 'No - routine'}\n"
              f"NEXT: 2h tank {p['tank_2h']}% | 6h tank {p['tank_6h']}%\nLogged as #{rid}"
              + (f"\n{BRINE_NOTE}" if d["action"] == "FILTER" else ""))
    else:
        print(__doc__)


# ---------------- GUI ----------------

def gui():
    import tkinter as tk
    from tkinter import ttk, messagebox
    import visual
    db.init()
    root = tk.Tk()
    root.title("Flood Looper Control - Block 4")
    root.geometry("1260x760")
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    bg = "#062033"
    root.configure(bg=bg)
    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True, padx=10, pady=10)

    def frame(title):
        f = tk.Frame(nb, bg=bg); nb.add(f, text=title); return f

    def pick(parent, label, options, default, row):
        tk.Label(parent, text=label, bg=bg, fg="#8fb8cc").grid(row=row, column=0, sticky="w", pady=3)
        var = tk.StringVar(value=default)
        ttk.Combobox(parent, textvariable=var, values=options, state="readonly", width=18).grid(row=row, column=1, sticky="w")
        return var

    def num(parent, label, default, row):
        tk.Label(parent, text=label, bg=bg, fg="#8fb8cc").grid(row=row, column=0, sticky="w", pady=3)
        var = tk.StringVar(value=str(default))
        ttk.Spinbox(parent, textvariable=var, from_=0, to=100, width=6).grid(row=row, column=1, sticky="w")
        return var

    def tide_pick(parent, coastal_label, inland_label, row):
        """Tide dropdown that becomes a Canal level dropdown when the site is inland.
        Returns (variable, apply_env)."""
        lab = tk.Label(parent, text=coastal_label, bg=bg, fg="#8fb8cc")
        lab.grid(row=row, column=0, sticky="w", pady=3)
        var = tk.StringVar(value="normal")
        cb = ttk.Combobox(parent, textvariable=var, values=OPTS_TIDE, state="readonly", width=18)
        cb.grid(row=row, column=1, sticky="w")

        def apply_env(env):
            if env == "inland":
                lab.configure(text=inland_label)
                cb.configure(values=OPTS_CANAL)
                if var.get() not in OPTS_CANAL:
                    var.set("normal")
            else:
                lab.configure(text=coastal_label)
                cb.configure(values=OPTS_TIDE)
        return var, apply_env

    def site_box(parent, row):
        """Optional lat/lon boxes + CHECK SITE. Returns a function giving the checked site
        (dict) or None. Editing the coordinates clears the old check."""
        tk.Label(parent, text="Site lat, lon (optional)", bg=bg, fg="#8fb8cc").grid(
            row=row, column=0, sticky="w", pady=3)
        lat, lon = tk.StringVar(), tk.StringVar()
        fr = tk.Frame(parent, bg=bg)
        fr.grid(row=row, column=1, sticky="w")
        ttk.Entry(fr, textvariable=lat, width=10).pack(side="left")
        ttk.Entry(fr, textvariable=lon, width=10).pack(side="left", padx=4)
        default_text = "Site: not checked - default thresholds are used."
        info = tk.Label(parent, text=default_text, bg=bg, fg="#8fb8cc", wraplength=380, justify="left")
        info.grid(row=row + 1, column=0, columnspan=2, sticky="w")
        state = {"site": None}

        def reset(*_):
            state["site"] = None
            info.configure(text=default_text)

        def check():
            try:
                import site_context
            except ImportError:
                info.configure(text="Site: site_context.py is missing - pull the latest files.")
                return
            p = site_context.get_site_profile(lat.get(), lon.get())
            if p["source"] in ("invalid coordinates", "couldn't verify"):
                state["site"] = None
                info.configure(text=f"Site: {p['source']} - default thresholds are used.")
                return
            p["lat"], p["lon"] = float(lat.get()), float(lon.get())
            state["site"] = p
            e = f"{p['elev_ft']} ft" if p["elev_ft"] is not None else "unknown"
            info.configure(text=f"Site: elevation {e}, FEMA zone {p['flood_zone']}, "
                                f"low-lying: {'YES' if p['elev_relevant'] else 'no'} ({p['source']})")
        lat.trace_add("write", reset)
        lon.trace_add("write", reset)
        ttk.Button(fr, text="📍 CHECK SITE", command=check).pack(side="left", padx=4)
        return lambda: state["site"]

    def show_result(out, mode, d, p, rid, tank, site=None):
        colors = {"STORE": "#4fd1c5", "REUSE": "#48bb78", "PRE-DRAIN": "#ed8936",
                  "RELEASE": "#ecc94b", "ESCALATE": "#fc8181", "FILTER": "#90cdf4"}
        out.configure(fg=colors.get(d["action"], "#eaf6ff"))
        alert = "\n📱 ALERT: Tank above 80% - releasing or escalating." if tank >= 80 else ""
        out.configure(state="normal")
        out.delete("1.0", "end")
        out.insert("end", f"{mode}\n\n"
                  f"✅ ACTION: {d['action']}\n"
                  f"💡 WHY: {d['why']}\n"
                  f"📈 RISK: {d['risk']}   |   RULE #{d['rule']}\n"
                  f"👤 HUMAN CHECK: {'Yes - see rule ' + str(d['rule']) if d['human_check'] else 'No - routine'}\n"
                  f"📈 NEXT: 2h tank ~{p['tank_2h']}% | 6h tank ~{p['tank_6h']}% (estimate)\n"
                  f"📝 LOG: saved to database as reading #{rid}{site_line(site)}{alert}\n"
                  + (f"\n{BRINE_NOTE}\n" if d["action"] == "FILTER" else ""))
        out.configure(state="disabled")

    def _link(vars_, view):
        """Redraw the diagram whenever any input changes. Gate 'auto' follows the tide
        (coastal) or the canal level (inland)."""
        def push(*_):
            st = {k: (var.get() == "yes" if k == "salty" else var.get())
                  for k, var in vars_.items()}
            env = st.pop("env", "coastal")
            if env == "inland" and st.get("tide") not in OPTS_CANAL:
                st["tide"] = "normal"
            if "gate" in st:
                st["gate"] = resolve_gate(st["gate"], st.get("tide", "normal"))
            view.set_state(**st)
        for var in vars_.values():
            var.trace_add("write", push)
        push()

    # ---- MANUAL ----
    fm = frame(" 🟢 MANUAL ")
    m_env = pick(fm, "Environment", OPTS_ENV, "coastal", 0)
    m_tide, m_tide_apply = tide_pick(fm, "Tide", "Canal level", 4)
    v = {"env": m_env,
         "rain": pick(fm, "Rain", OPTS_RAIN, "none", 1),
         "soil": pick(fm, "Soil", OPTS_SOIL, "dry", 2),
         "tank": num(fm, "Tank % full", 50, 3),
         "tide": m_tide,
         "gate": pick(fm, "Gate (auto follows tide/canal)", OPTS_GATE, "auto", 5),
         "water": pick(fm, "Water", OPTS_WATER, "clear", 6),
         "salty": pick(fm, "Salty?", ["no", "yes"], "no", 7),
         "ro": pick(fm, "RO filter", OPTS_RO, "ready", 8)}
    m_env.trace_add("write", lambda *_: m_tide_apply(m_env.get()))
    mview = visual.SystemView(fm)
    mview.grid(row=0, column=2, rowspan=13, padx=16, pady=6, sticky="n")
    _link(v, mview)
    out = tk.Text(fm, height=14, width=52, bg="#08304a", fg="#eaf6ff", relief="flat", wrap="word")
    out.grid(row=10, column=0, columnspan=2, sticky="we", pady=12, padx=4)
    manual_site = site_box(fm, 11)

    def do_manual():
        try:
            site = manual_site()
            rid, d, p = run_decision(v["rain"].get(), v["soil"].get(), v["tank"].get(),
                                     v["tide"].get(), v["water"].get(),
                                     v["salty"].get() == "yes", v["gate"].get(), "MANUAL",
                                     v["ro"].get(), site, v["env"].get())
            show_result(out, "🟢 MANUAL MODE (" + v["env"].get() + ")", d, p, rid,
                        float(v["tank"].get()), site)
            mview.set_action(d["action"])
        except Exception as e:
            messagebox.showerror("Input error", str(e))
    ttk.Button(fm, text="▶ RUN DECISION", command=do_manual).grid(row=9, column=0, pady=8, sticky="w")

    # ---- LIVE ----
    fl = frame(" 🔴 LIVE ")
    ttk.Label(fl, text="Fetches NWS rain (and the NOAA water level when Coastal); sensors fill the rest.",
              background=bg, foreground="#8fb8cc").grid(row=0, column=0, columnspan=2, sticky="w")
    l_env = pick(fl, "Environment", OPTS_ENV, "coastal", 1)
    l_tide, l_tide_apply = tide_pick(fl, "Tide (from NOAA)", "Canal level (manual)", 3)
    lv = {"env": l_env,
          "rain": pick(fl, "Rain (from forecast)", OPTS_RAIN, "none", 2),
          "tide": l_tide,
          "soil": pick(fl, "Soil", OPTS_SOIL, "dry", 4),
          "tank": num(fl, "Tank % full", 50, 5),
          "water": pick(fl, "Water", OPTS_WATER, "clear", 6),
          "salty": pick(fl, "Salty?", ["no", "yes"], "no", 7),
          "ro": pick(fl, "RO filter", OPTS_RO, "ready", 8),
          "gate": pick(fl, "Gate (auto follows tide/canal)", OPTS_GATE, "auto", 9)}
    l_env.trace_add("write", lambda *_: l_tide_apply(l_env.get()))
    lview = visual.SystemView(fl)
    lview.grid(row=0, column=2, rowspan=17, padx=16, pady=6, sticky="n")
    _link(lv, lview)
    stat = tk.Label(fl, text="Real data: -", bg=bg, fg="#8fb8cc", wraplength=420, justify="left")
    stat.grid(row=11, column=0, columnspan=2, sticky="w")
    lout = tk.Text(fl, height=12, width=52, bg="#08304a", fg="#eaf6ff", relief="flat", wrap="word")
    lout.grid(row=12, column=0, columnspan=2, sticky="we", pady=10, padx=4)
    live_site = site_box(fl, 13)

    def fetch_live():
        import weather
        site = live_site()
        inland = lv["env"].get() == "inland"
        fc = weather.get_forecast(site["lat"], site["lon"]) if site else weather.get_forecast()
        tide, tsrc = (None, None) if inland else weather.get_tide()
        if fc is None and tide is None:
            stat.configure(text="Real data: No - couldn't verify any source. Use Manual.")
            return
        if fc:
            lv["rain"].set(fc["rain"])
        if tide:
            lv["tide"].set(tide)
        parts = []
        if fc: parts.append("rain ✓")
        if tide: parts.append("tide ✓")
        stat.configure(text="Real data: " + (", ".join(parts) if parts else "No")
                       + "  |  Sources: NWS api.weather.gov"
                       + (f", {tsrc}" if tide else "")
                       + ("  |  Inland: set the canal level by hand" if inland else ""))
    ttk.Button(fl, text="🌐 FETCH LIVE DATA", command=fetch_live).grid(row=10, column=0, pady=6, sticky="w")

    def do_live():
        site = live_site()
        rid, d, p = run_decision(lv["rain"].get(), lv["soil"].get(), lv["tank"].get(),
                                 lv["tide"].get(), lv["water"].get(),
                                 lv["salty"].get() == "yes", lv["gate"].get(), "LIVE", lv["ro"].get(),
                                 site, lv["env"].get())
        show_result(lout, "🔴 LIVE MODE (" + lv["env"].get() + ")", d, p, rid,
                    float(lv["tank"].get()), site)
        lview.set_action(d["action"])
    ttk.Button(fl, text="▶ RUN DECISION", command=do_live).grid(row=10, column=1, pady=6, sticky="w")

    def fill_from_sensors():
        s = sensors.read_all()
        lv["tank"].set(str(s["tank"]))
        lv["soil"].set(s["soil"])
        lv["water"].set(s["water"])
        lv["salty"].set("yes" if s["salty"] else "no")
        lv["ro"].set(s["ro"])
        srcs = ", ".join(f"{k} [{x}]" for k, x in s["sources"].items())
        warn = "  |  SIMULATED values are for development only, not live." if "simulated" in s["sources"].values() else ""
        stat.configure(text=f"Sensors filled the form: {srcs}{warn}")
    ttk.Button(fl, text="📡 FILL FROM SENSORS", command=fill_from_sensors).grid(row=15, column=0, pady=6, sticky="w")

    # ---- SENSORS ----
    fs = frame(" 🔌 SENSORS ")
    ttk.Label(fs, text="Reads Raspberry Pi hardware if present; otherwise SIMULATED values (clearly labeled).",
              background=bg, foreground="#8fb8cc").grid(row=0, column=0, sticky="w")
    sout = tk.Text(fs, height=8, bg="#08304a", fg="#eaf6ff", relief="flat")
    sout.grid(row=1, column=0, sticky="we", pady=8)

    def read_sensors():
        s = sensors.read_all()
        sout.delete("1.0", "end")
        sout.insert("end", f"Tank: {s['tank']}%  [{s['sources']['tank']}]\n"
                    f"Soil: {s['soil']}  [{s['sources']['soil']}]\n"
                    f"Water: {s['water']}, salty: {'yes' if s['salty'] else 'no'}  [{s['sources']['water']}]\n"
                    f"RO filter: {s['ro']}  (salt rejection {s['ro_detail']['salt_rejection'] if s['ro_detail']['salt_rejection'] is not None else '-'})  [{s['sources']['ro']}]\n\n"
                    "SIMULATED values are for development only and are never shown as live.")
    ttk.Button(fs, text="📡 READ SENSORS", command=read_sensors).grid(row=2, column=0, sticky="w")

    # ---- RUN TEST ----
    ft = frame(" 🧪 RUN TEST ")
    cols = ("n", "inputs", "expected", "got", "correct")
    tree = ttk.Treeview(ft, columns=cols, show="headings", height=21)
    for c, w in zip(cols, (30, 320, 90, 90, 60)):
        tree.heading(c, text=c.upper()); tree.column(c, width=w)
    tree.grid(row=0, column=0, sticky="we")
    lbl = tk.Label(ft, text="Score: -", bg=bg, fg="#4fd1c5", font=("Segoe UI", 12, "bold"))
    lbl.grid(row=1, column=0, pady=8, sticky="w")

    def do_test():
        for i in tree.get_children(): tree.delete(i)
        results, score = scenarios.run()
        for x in results:
            s = x["inputs"]
            tree.insert("", "end", values=(x["n"],
                f"{s['rain']} / {s['soil']} / {s['tank']}% / {s['tide']} / {s['water']}"
                + (" / salty" if s.get("salty") else "")
                + (f" / gate {s['gate']}" if s.get("gate") else "")
                + (f" / RO {s['ro']}" if s.get("ro") else "")
                + (" / low site" if s.get("elev_relevant") else ""),
                x["expected"], x["got"], "Y" if x["correct"] else "N"))
        misses = [x["n"] for x in results if not x["correct"]]
        lbl.configure(text=f"Score: {score}/{len(results)}" + (f"   Misses: {misses}" if misses else "   All correct"))

    ttk.Button(ft, text="▶ RUN ALL TESTS", command=do_test).grid(row=2, column=0, pady=6, sticky="w")

    # ---- LOG ----
    fg_ = frame(" 📝 LOG ")
    lcols = ("id", "time", "mode", "rain", "soil", "tank", "tide", "gate", "water", "salty",
             "ro", "action", "risk", "check")
    widths = (40, 120, 70, 60, 75, 55, 75, 60, 65, 65, 80, 85, 60, 65)
    ltree = ttk.Treeview(fg_, columns=lcols, show="headings", height=18)
    for c, w in zip(lcols, widths):
        ltree.heading(c, text=c.upper()); ltree.column(c, width=w, anchor="w")
    ltree.grid(row=0, column=0, columnspan=4, sticky="we", padx=4, pady=4)
    lsb = ttk.Scrollbar(fg_, orient="vertical", command=ltree.yview)
    ltree.configure(yscrollcommand=lsb.set)
    lsb.grid(row=0, column=4, sticky="ns")

    def refresh_log():
        for i in ltree.get_children(): ltree.delete(i)
        for r in db.rows(500):
            ltree.insert("", "end", values=(
                r["id"], r["ts"].strftime("%m-%d %H:%M:%S"), r["mode"], r["rain"], r["soil"],
                f"{r['tank']:.0f}%", r["tide"], r.get("gate") or "open", r["water"],
                "yes" if r["salty"] else "no", r.get("ro") or "none", r["action"], r["risk"],
                "Yes" if r["human_check"] else "-"))
    ttk.Button(fg_, text="🔄 Refresh", command=refresh_log).grid(row=1, column=0, pady=6)
    def do_export():
        path = db.export_csv()
        messagebox.showinfo("Exported", f"Saved {path}")
    ttk.Button(fg_, text="💾 Export CSV", command=do_export).grid(row=1, column=1, pady=6)
    acc = tk.Label(fg_, text="", bg=bg, fg="#8fb8cc", wraplength=900, justify="left")
    def show_acc():
        a = rules.accuracy_summary(db.rows(500))
        acc.configure(text=f"Prediction accuracy: {a['checked']} checked, mean error "
                            f"{a['mean_error'] if a['mean_error'] is not None else '-'} pts. {a['note']}")
        acc.grid(row=2, column=0, columnspan=4, sticky="w", padx=4)
    ttk.Button(fg_, text="📊 Prediction accuracy", command=show_acc).grid(row=1, column=2, pady=6)
    def do_clear():
        if messagebox.askyesno("Clear log", "Delete every saved reading? Export a CSV first if you need it."):
            db.clear(); refresh_log(); acc.configure(text="")
    ttk.Button(fg_, text="🗑 Clear log", command=do_clear).grid(row=1, column=3, pady=6)
    refresh_log()
    # keep the log current: refresh whenever the LOG tab is opened
    nb.bind("<<NotebookTabChanged>>",
            lambda e: refresh_log() if nb.index(nb.select()) == nb.index(fg_) else None)

    # ---- ABOUT ----
    fa = frame(" ℹ️ ABOUT ")
    tk.Label(fa, text=SAFETY, bg=bg, fg="#eaf6ff", wraplength=640, justify="left").grid(row=0, column=0, padx=10, pady=10, sticky="nw")

    root.mainloop()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Flood Looper Control - Block 4")
    ap.add_argument("--cli", action="store_true", help="terminal mode")
    ap.add_argument("--test", action="store_true", help="run all test scenarios")
    ap.add_argument("--daemon", action="store_true", help="loop: read sensors, decide, log")
    ap.add_argument("--interval", type=int, default=15, help="daemon minutes between readings")
    ap.add_argument("--env", choices=["coastal", "inland"], default="coastal", help="daemon environment")
    ap.add_argument("--lat", type=float, default=None, help="daemon site latitude (optional)")
    ap.add_argument("--lon", type=float, default=None, help="daemon site longitude (optional)")
    ap.add_argument("inputs", nargs="?", help="one-shot inputs: rain, soil, tank percent, tide, water, salty yes/no, optional RO status")
    args = ap.parse_args()
    if args.cli or args.test or args.daemon or args.inputs:
        cli(args)
    else:
        try:
            gui()
        except Exception:
            print("No display found. Use --cli on a headless Pi.")
            cli(argparse.Namespace(cli=True, test=False, daemon=False, interval=15, inputs=None,
                                   env="coastal", lat=None, lon=None))
