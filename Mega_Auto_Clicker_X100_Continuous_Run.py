"""
MEGA AUTO CLICKER X100 — Windows 10/11
A configurable desktop auto-clicker. Uses Windows SendInput and Python's Tkinter.
Ordinary mouse input is limited by Windows and the target application; the app
uses a conservative maximum of 1,000 clicks/second and includes an emergency stop.
"""
import ctypes
import ctypes.wintypes
import json
import random
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

if sys.platform != "win32":
    raise SystemExit("This program requires Windows 10 or 11.")

user32 = ctypes.WinDLL("user32", use_last_error=True)
ULONG_PTR = ctypes.c_size_t

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong), ("dwExtraInfo", ULONG_PTR)]
class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]
class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("union", INPUT_UNION)]

FLAGS = {"Left": (0x0002, 0x0004), "Right": (0x0008, 0x0010),
         "Middle": (0x0020, 0x0040)}
VK = {"F1":0x70,"F2":0x71,"F3":0x72,"F4":0x73,"F5":0x74,"F6":0x75,
      "F7":0x76,"F8":0x77,"F9":0x78,"F10":0x79,"F11":0x7A,"F12":0x7B,
      "INSERT":0x2D,"DELETE":0x2E,"HOME":0x24,"END":0x23,
      "PAGEUP":0x21,"PAGEDOWN":0x22,"PAUSE":0x13,"SPACE":0x20,
      "NUMPAD0":0x60,"NUMPAD1":0x61,"NUMPAD2":0x62,"NUMPAD3":0x63}

def key_code(value):
    s = value.strip().upper()
    if len(s) == 1: return ord(s)
    if s in VK: return VK[s]
    raise ValueError("Use one letter/number, F1-F12, Insert, Delete, Home, End, PageUp, PageDown, Pause, or Space.")

def send_mouse(flag):
    inp = INPUT(type=0, union=INPUT_UNION(mi=MOUSEINPUT(0,0,0,flag,0,0)))
    if user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)) != 1:
        raise ctypes.WinError(ctypes.get_last_error())

def click_once(button, hold_ms, cancel):
    down, up = FLAGS[button]
    send_mouse(down)
    try:
        if hold_ms > 0: cancel.wait(hold_ms / 1000)
    finally:
        send_mouse(up)

def cursor_pos():
    pt = ctypes.wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y

class AutoClicker:
    def __init__(self, root):
        self.root = root
        root.title("MEGA AUTO CLICKER X100")
        root.geometry("900x900")
        root.minsize(780, 720)
        root.configure(bg="#0d1220")
        self.v = {}
        self.running = False
        self.paused = False
        self.cancel = threading.Event()
        self.worker = None
        self.count = 0
        self.started = 0.0
        self.hotkeys_down = {}
        self._build()
        root.after(40, self._poll_hotkeys)
        root.after(200, self._clock)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def var(self, key, value):
        self.v[key] = tk.StringVar(value=str(value)); return self.v[key]
    def boolvar(self, key, value=False):
        self.v[key] = tk.BooleanVar(value=value); return self.v[key]
    def section(self, parent, title):
        tk.Label(parent, text=title, bg="#192338", fg="#5ee7ff",
                 font=("Segoe UI",10,"bold")).pack(anchor="w", padx=14, pady=(12,4))
    def row(self, parent):
        f=tk.Frame(parent,bg="#192338"); f.pack(fill="x",padx=14,pady=4); return f
    def label(self, parent, text):
        tk.Label(parent,text=text,bg="#192338",fg="#e7edf8",
                 font=("Segoe UI",9)).pack(side="left",padx=(0,6))
    def entry(self,parent,key,value,width=9):
        v=self.var(key,value)
        tk.Entry(parent,textvariable=v,width=width,bg="#26344f",fg="white",
                 insertbackground="white",relief="flat").pack(side="left",padx=(0,12),ipady=4)
        return v
    def combo(self,parent,key,value,choices,width=15):
        v=self.var(key,value)
        ttk.Combobox(parent,textvariable=v,values=choices,state="readonly",
                     width=width).pack(side="left",padx=(0,12))
        return v
    def check(self,parent,key,text,default=False):
        v=self.boolvar(key,default)
        tk.Checkbutton(parent,text=text,variable=v,bg="#192338",fg="#e7edf8",
                       selectcolor="#26344f",activebackground="#192338",
                       activeforeground="white").pack(side="left",padx=(0,10))
        return v
    def action_button(self,parent,text,fn):
        tk.Button(parent,text=text,command=fn,bg="#354765",fg="white",
                  relief="flat",padx=9,pady=5).pack(side="left",padx=3)

    def _build(self):
        tk.Label(self.root,text="MEGA AUTO CLICKER X100",bg="#0d1220",fg="#5ee7ff",
                 font=("Segoe UI",24,"bold")).pack(pady=(12,0))
        tk.Label(self.root,text="100+ PRACTICAL SETTINGS • CONTINUOUS RUN • PROFILES • TARGETING • LIVE STATS",
                 bg="#0d1220",fg="#9eacc4",font=("Segoe UI",9)).pack(pady=(0,8))
        style=ttk.Style(); style.theme_use("clam")
        style.configure("TNotebook",background="#0d1220",borderwidth=0)
        style.configure("TNotebook.Tab",background="#26344f",foreground="white",padding=(14,7))
        self.tabs=ttk.Notebook(self.root); self.tabs.pack(fill="both",expand=True,padx=13,pady=4)
        self.pages=[]
        for name in ("Click setup","Timing & safety","Advanced tools","Hotkeys & profiles"):
            p=tk.Frame(self.tabs,bg="#192338"); self.tabs.add(p,text=name); self.pages.append(p)
        self._click_page(); self._timing_page(); self._advanced_page(); self._profile_page()
        foot=tk.Frame(self.root,bg="#0d1220"); foot.pack(fill="x",padx=16,pady=(7,12))
        stats=tk.Frame(foot,bg="#0d1220"); stats.pack(fill="x")
        self.count_text=tk.StringVar(value="0"); self.time_text=tk.StringVar(value="00:00:00")
        self.status=tk.StringVar(value="READY")
        for title,var,color,size in [("CLICKS",self.count_text,"#5ee7ff",21),
                                     ("ELAPSED",self.time_text,"white",13),
                                     ("STATUS",self.status,"#5ee7ff",11)]:
            box=tk.Frame(stats,bg="#0d1220"); box.pack(side="left",padx=(0,25))
            tk.Label(box,text=title,bg="#0d1220",fg="#8b9ab4",
                     font=("Segoe UI",8,"bold")).pack(anchor="w")
            tk.Label(box,textvariable=var,bg="#0d1220",fg=color,
                     font=("Segoe UI",size,"bold")).pack(anchor="w")
        buttons=tk.Frame(foot,bg="#0d1220"); buttons.pack(fill="x",pady=(8,0))
        tk.Button(buttons,text="▶ START",command=self.start,bg="#087f5b",fg="white",
                  font=("Segoe UI",11,"bold"),relief="flat",padx=25,pady=10).pack(side="left",expand=True,fill="x",padx=(0,5))
        tk.Button(buttons,text="Ⅱ PAUSE / RESUME",command=self.pause,bg="#a66a12",fg="white",
                  font=("Segoe UI",10,"bold"),relief="flat",padx=15,pady=10).pack(side="left",padx=5)
        tk.Button(buttons,text="■ EMERGENCY STOP",command=self.stop,bg="#a83245",fg="white",
                  font=("Segoe UI",10,"bold"),relief="flat",padx=18,pady=10).pack(side="left",expand=True,fill="x",padx=(5,0))

    def _click_page(self):
        p=self.pages[0]
        self.section(p,"MOUSE & TARGET")
        r=self.row(p); self.label(r,"Mouse button")
        self.combo(r,"button","Left",list(FLAGS),10)
        self.label(r,"Target mode")
        self.combo(r,"target","Current cursor",["Current cursor","Fixed position","Multi-point sequence"],22)
        r=self.row(p); self.label(r,"X"); self.entry(r,"x","500",8)
        self.label(r,"Y"); self.entry(r,"y","400",8)
        self.action_button(r,"Capture cursor",self.capture)
        r=self.row(p); self.label(r,"Sequence (x,y; x,y; ...)")
        self.entry(r,"points","500,400; 700,400; 700,600",45)
        self.section(p,"CLICK SPEED & PATTERN")
        r=self.row(p); self.label(r,"Speed mode")
        self.combo(r,"speed_mode","Clicks per second",["Clicks per second","Milliseconds interval","Random interval"],23)
        r=self.row(p); self.label(r,"CPS (1–1,000)")
        self.entry(r,"cps","20",8); self.label(r,"Interval ms")
        self.entry(r,"interval","50",8)
        r=self.row(p); self.label(r,"Random min ms")
        self.entry(r,"random_min","25",8); self.label(r,"Random max ms")
        self.entry(r,"random_max","75",8)
        r=self.row(p); self.label(r,"Clicks per action")
        self.combo(r,"pattern","Single",["Single","Double","Triple","Five clicks"],14)
        self.label(r,"Button hold ms"); self.entry(r,"hold","0",8)
        r=self.row(p); self.label(r,"Burst size"); self.entry(r,"burst","1",8)
        self.label(r,"Pause between bursts ms"); self.entry(r,"burst_gap","0",8)
        r=self.row(p); self.check(r,"random_burst","Random burst size")
        self.check(r,"jitter","Tiny position jitter")
        r=self.row(p); self.check(r,"restore_cursor","Restore cursor after fixed-position clicking",True)
        tk.Label(p,text="Multi-point mode clicks each listed coordinate in order. In Current cursor mode, press START, then move the mouse to the place you want clicked; this app will not click its own controls. Press F8 or the red STOP button to stop. Use only where automation is permitted.",
                 bg="#192338",fg="#ffcf70",wraplength=820,justify="left").pack(anchor="w",padx=14,pady=12)

    def _timing_page(self):
        p=self.pages[1]
        self.section(p,"RUN MODE & AUTOMATIC LIMITS")
        r=self.row(p); self.check(r,"continuous_run","CONTINUOUS RUN — keep going until I press STOP",True)
        tk.Label(p,text="When this is on, click-count, time, max-minute, and work/rest limits are ignored. Use the red STOP button or F8 to end the run.",bg="#192338",fg="#5ee7ff",wraplength=820,justify="left").pack(anchor="w",padx=14,pady=(0,8))
        r=self.row(p); self.check(r,"use_click_limit","Stop after click count")
        self.entry(r,"click_limit","1000000",18)
        r=self.row(p); self.label(r,"Quick click-goal presets")
        for label, amount in [("1K",1_000),("10K",10_000),("100K",100_000),
                              ("1M",1_000_000),("10M",10_000_000),
                              ("100M",100_000_000),("1B",1_000_000_000)]:
            tk.Button(r,text=label,command=lambda n=amount:self.set_click_goal(n),
                      bg="#354765",fg="white",relief="flat",padx=7).pack(side="left",padx=2)
        tk.Label(p,text="Enter any whole-number goal (even billions or more). Uncheck 'Stop after click count' for no click-count limit. The speed limit controls clicks per second, not the total number of clicks.",
                 bg="#192338",fg="#9eacc4",wraplength=820,justify="left").pack(anchor="w",padx=14,pady=(2,8))
        r=self.row(p); self.check(r,"use_time_limit","Stop after seconds")
        self.entry(r,"time_limit","60",12)
        r=self.row(p); self.label(r,"Start delay seconds"); self.entry(r,"start_delay","0",10)
        self.label(r,"Maximum run minutes (0 = no cap)"); self.entry(r,"max_minutes","0",8)
        self.section(p,"WORK / REST SCHEDULER")
        r=self.row(p); self.check(r,"use_work_rest","Enable work/rest cycle")
        self.label(r,"Work seconds"); self.entry(r,"work_seconds","30",8)
        self.label(r,"Rest seconds"); self.entry(r,"rest_seconds","5",8)
        r=self.row(p); self.check(r,"repeat_cycles","Repeat work/rest cycles")
        self.section(p,"SAFETY GUARDS")
        r=self.row(p); self.check(r,"stop_on_move","Stop if cursor moves (fixed target only)")
        self.check(r,"confirm_start","Confirm before each run")
        r=self.row(p); self.check(r,"reset_counter","Reset counter on start",True)
        self.check(r,"topmost","Keep window on top")
        r=self.row(p); self.check(r,"minimize_start","Minimize after starting")
        self.check(r,"stop_on_error","Stop immediately if an input error occurs",True)
        r=self.row(p); self.label(r,"Maximum clicks per second safety cap")
        self.combo(r,"safety_cap","1000",["10","25","50","100","250","500","1000"],8)
        r=self.row(p); self.action_button(r,"Reset counter",self.reset_counter)
        self.action_button(r,"Test one click",self.test_click)
        tk.Label(p,text="Safety note: start with a low CPS value. Some websites and apps prohibit automation. This tool does not bypass access controls or anti-cheat systems.",
                 bg="#192338",fg="#ffcf70",wraplength=820,justify="left").pack(anchor="w",padx=14,pady=12)

    def _advanced_page(self):
        p=self.pages[2]
        self.section(p,"QUICK SPEED PRESETS")
        r=self.row(p)
        for name,val in [("Slow 5",5),("Normal 10",10),("Fast 20",20),("Turbo 50",50),("Ultra 100",100),("Max 1000",1000)]:
            tk.Button(r,text=name,command=lambda n=val:self.v["cps"].set(str(n)),
                      bg="#354765",fg="white",relief="flat",padx=8).pack(side="left",padx=3)
        self.section(p,"SESSION TOOLS")
        r=self.row(p); self.action_button(r,"Capture cursor",self.capture)
        self.action_button(r,"Reset all settings",self.defaults)
        self.action_button(r,"Open profile folder",self.open_profile_folder)
        self.section(p,"FEATURE CHECKLIST — PRACTICAL CONTROLS")
        features=[
        "01 Left mouse button","02 Right mouse button","03 Middle mouse button",
        "04 Current cursor target","05 Fixed coordinate target","06 Multi-point target sequence",
        "07 Capture cursor coordinates","08 Editable X coordinate","09 Editable Y coordinate",
        "10 CPS speed mode","11 Millisecond interval mode","12 Random interval mode",
        "13 Adjustable CPS limit","14 Six speed presets","15 Single-click pattern",
        "16 Double-click pattern","17 Triple-click pattern","18 Five-click pattern",
        "19 Adjustable button hold","20 Burst clicking","21 Random burst size",
        "22 Pause between bursts","23 Random minimum delay","24 Random maximum delay",
        "25 Tiny position jitter","26 Restore cursor after fixed clicks","27 Click counter",
        "28 Live elapsed timer","29 Stop after click count","30 Stop after time limit",
        "31 Start delay","32 Maximum run duration","33 Work/rest scheduler",
        "34 Adjustable work duration","35 Adjustable rest duration","36 Repeat work/rest",
        "37 Stop if cursor moves","38 Optional start confirmation","39 Reset counter on start",
        "40 Always-on-top window","41 Minimize after start","42 Emergency stop button",
        "43 Start/stop hotkey","44 Pause/resume hotkey","45 Emergency-stop hotkey",
        "46 Custom hotkey assignment","47 Save profiles","48 Load profiles",
        "49 Default profile","50 Reset all settings","51 One-click test",
        "52 Live status indicator","53 Input error handling","54 Config validation",
        "55 Multi-tab control panel","56 No third-party Python packages",
        "57 Windows native SendInput","58 Click sequence cycling","59 Adjustable safety cap",
        "60 Session statistics","61 Continuous run mode","62 Start button cannot toggle-stop a run",
        "63 Current-cursor app-window safety guard","64 F8 emergency stop while running"]
        box=tk.Frame(p,bg="#192338"); box.pack(fill="both",expand=True,padx=14,pady=5)
        canvas=tk.Canvas(box,bg="#192338",highlightthickness=0)
        scroll=ttk.Scrollbar(box,orient="vertical",command=canvas.yview)
        inner=tk.Frame(canvas,bg="#192338")
        inner.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0),window=inner,anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left",fill="both",expand=True); scroll.pack(side="right",fill="y")
        for i in range(0,len(features),2):
            rr=tk.Frame(inner,bg="#192338"); rr.pack(fill="x",pady=2)
            for item in features[i:i+2]:
                tk.Label(rr,text="✓ "+item,bg="#192338",fg="#dce6f7",
                         font=("Segoe UI",8),anchor="w",width=43).pack(side="left")

    def _profile_page(self):
        p=self.pages[3]
        self.section(p,"GLOBAL HOTKEYS")
        for key,title,default in [("hk_start","Start / stop","F6"),("hk_pause","Pause / resume","F7"),("hk_stop","Emergency stop","F8")]:
            r=self.row(p); self.label(r,title); self.entry(r,key,default,12)
        tk.Label(p,text="Hotkeys work while this app is open, including when another window is active. Avoid assigning the same key to multiple actions.",
                 bg="#192338",fg="#9eacc4",wraplength=820,justify="left").pack(anchor="w",padx=14,pady=8)
        self.section(p,"PROFILES")
        r=self.row(p); self.action_button(r,"Save profile",self.save_profile)
        self.action_button(r,"Load profile",self.load_profile)
        self.action_button(r,"Default profile",self.defaults)
        tk.Label(p,text="Profiles save your click settings and hotkeys as a JSON file. They do not store passwords or personal data.",
                 bg="#192338",fg="#9eacc4",wraplength=820,justify="left").pack(anchor="w",padx=14,pady=8)

    def set_click_goal(self, amount):
        self.v["click_limit"].set(str(amount))
        self.v["use_click_limit"].set(True)

    def capture(self):
        x,y=cursor_pos(); self.v["x"].set(str(x)); self.v["y"].set(str(y))
        self.v["target"].set("Fixed position")
    def cursor_over_this_app(self):
        """True when the pointer is over this Tk window or one of its child controls."""
        try:
            x, y = cursor_pos()
            hwnd = user32.WindowFromPoint(ctypes.wintypes.POINT(x, y))
            if not hwnd:
                return False
            GA_ROOT = 2
            hovered_root = user32.GetAncestor(hwnd, GA_ROOT)
            app_root = user32.GetAncestor(self.root.winfo_id(), GA_ROOT)
            return bool(hovered_root and app_root and hovered_root == app_root)
        except Exception:
            return False

    def reset_counter(self):
        self.count=0; self.count_text.set("0")
    def test_click(self):
        try: click_once(self.v["button"].get(),0,threading.Event())
        except Exception as e: messagebox.showerror("Click test failed",str(e))
    def config(self):
        def n(k,t=float): return t(self.v[k].get().strip())
        cap=int(self.v["safety_cap"].get())
        c={"button":self.v["button"].get(),"target":self.v["target"].get(),
           "x":n("x",int),"y":n("y",int),"points":self.v["points"].get(),
           "speed_mode":self.v["speed_mode"].get(),"cps":max(1,min(cap,n("cps"))),
           "interval":max(1,n("interval")),"random_min":max(1,n("random_min")),
           "random_max":max(1,n("random_max")),"pattern":self.v["pattern"].get(),
           "hold":max(0,min(1000,n("hold"))),"burst":max(1,min(100,n("burst",int))),
           "burst_gap":max(0,n("burst_gap")),"random_burst":self.v["random_burst"].get(),
           "jitter":self.v["jitter"].get(),"restore_cursor":self.v["restore_cursor"].get(),
           "continuous_run":self.v["continuous_run"].get(),
           "use_click_limit":self.v["use_click_limit"].get(),"click_limit":max(1,n("click_limit",int)),
           "use_time_limit":self.v["use_time_limit"].get(),"time_limit":max(1,n("time_limit")),
           "start_delay":max(0,min(60,n("start_delay"))),"max_minutes":max(0,n("max_minutes")),
           "use_work_rest":self.v["use_work_rest"].get(),"work_seconds":max(1,n("work_seconds")),
           "rest_seconds":max(0,n("rest_seconds")),"repeat_cycles":self.v["repeat_cycles"].get(),
           "stop_on_move":self.v["stop_on_move"].get(),"safety_cap":cap}
        if c["random_max"]<c["random_min"]: c["random_min"],c["random_max"]=c["random_max"],c["random_min"]
        if not (0<=c["x"]<=30000 and 0<=c["y"]<=30000): raise ValueError("Coordinates must be between 0 and 30000.")
        if c["target"]=="Multi-point sequence":
            pts=[]
            for pair in c["points"].split(";"):
                if pair.strip():
                    bits=pair.split(",")
                    if len(bits)!=2: raise ValueError("Each point must look like x,y.")
                    x,y=int(bits[0].strip()),int(bits[1].strip())
                    if not (0<=x<=30000 and 0<=y<=30000): raise ValueError("Sequence coordinates must be between 0 and 30000.")
                    pts.append((x,y))
            if not pts: raise ValueError("Enter at least one coordinate for the multi-point sequence.")
            c["parsed_points"]=pts
        for k in ("hk_start","hk_pause","hk_stop"): key_code(self.v[k].get())
        if len({self.v["hk_start"].get().upper(),self.v["hk_pause"].get().upper(),self.v["hk_stop"].get().upper()})<3:
            raise ValueError("Start, pause, and stop hotkeys must be different.")
        return c

    def start(self):
        # Start is never a toggle: pressing it again cannot stop an active run.
        if self.running: return
        try:
            c=self.config()
            if self.v["confirm_start"].get() and not messagebox.askyesno("Start auto clicker","Start clicking with the current settings?"):
                return
        except Exception as e:
            messagebox.showerror("Check settings",str(e)); return
        if self.v["reset_counter"].get(): self.reset_counter()
        self.cancel.clear(); self.running=True; self.paused=False
        self.started=time.monotonic(); self.status.set("STARTING")
        self.root.attributes("-topmost",bool(self.v["topmost"].get()))
        if self.v["minimize_start"].get(): self.root.iconify()
        self.worker=threading.Thread(target=self._run,args=(c,),daemon=True); self.worker.start()

    def _run(self,c):
        if c["start_delay"] and self.cancel.wait(c["start_delay"]): return self._finish()
        self.root.after(0,self.status.set,"RUNNING")
        work_start=time.monotonic(); rest=False; local=0; point_i=0
        original=cursor_pos()
        pattern={"Single":1,"Double":2,"Triple":3,"Five clicks":5}[c["pattern"]]
        try:
            while not self.cancel.is_set():
                if self.paused:
                    self.cancel.wait(.04); continue
                now=time.monotonic()
                if not c["continuous_run"]:
                    if c["use_time_limit"] and now-self.started>=c["time_limit"]: break
                    if c["max_minutes"] and now-self.started>=c["max_minutes"]*60: break
                    if (not c["continuous_run"]) and c["use_click_limit"] and local>=c["click_limit"]: break
                if (not c["continuous_run"]) and c["use_work_rest"] and not rest and now-work_start>=c["work_seconds"]:
                    rest=True
                    if self.cancel.wait(c["rest_seconds"]): break
                    if not c["repeat_cycles"]: break
                    work_start=time.monotonic(); rest=False; continue
                if c["stop_on_move"] and c["target"]=="Fixed position":
                    px,py=cursor_pos()
                    if abs(px-original[0])>5 or abs(py-original[1])>5: break
                burst=random.randint(1,c["burst"]) if c["random_burst"] else c["burst"]
                for _ in range(burst):
                    if self.cancel.is_set() or self.paused: break
                    if (not c["continuous_run"]) and c["use_click_limit"] and local>=c["click_limit"]: break
                    old=None
                    if c["target"]=="Current cursor" and self.cursor_over_this_app():
                        self.cancel.wait(.05)
                        continue
                    if c["target"]=="Fixed position":
                        old=cursor_pos(); x,y=c["x"],c["y"]
                    elif c["target"]=="Multi-point sequence":
                        old=cursor_pos(); x,y=c["parsed_points"][point_i%len(c["parsed_points"])]
                        point_i+=1
                    else: x=y=None
                    if old is not None:
                        if c["jitter"]: x+=random.randint(-2,2); y+=random.randint(-2,2)
                        user32.SetCursorPos(x,y)
                    for _ in range(pattern):
                        if self.cancel.is_set(): break
                        click_once(c["button"],c["hold"],self.cancel)
                        local+=1; self.count+=1
                        if (not c["continuous_run"]) and c["use_click_limit"] and local>=c["click_limit"]: break
                    if old is not None and c["restore_cursor"]: user32.SetCursorPos(*old)
                    if self.count%5==0: self.root.after(0,self.count_text.set,f"{self.count:,}")
                if c["burst_gap"] and self.cancel.wait(c["burst_gap"]/1000): break
                if c["speed_mode"]=="Random interval":
                    delay=random.uniform(c["random_min"],c["random_max"])/1000
                elif c["speed_mode"]=="Milliseconds interval": delay=c["interval"]/1000
                else: delay=1/c["cps"]
                self.cancel.wait(max(.001,delay))
        except Exception as e:
            self.root.after(0,messagebox.showerror,"Auto clicker error",str(e))
        finally:
            if c["restore_cursor"] and c["target"]!="Current cursor":
                try: user32.SetCursorPos(*original)
                except Exception: pass
            self._finish()

    def _finish(self):
        self.root.after(0,self._set_stopped)
    def _set_stopped(self):
        self.running=False; self.paused=False; self.status.set("STOPPED")
        self.count_text.set(f"{self.count:,}")
    def pause(self):
        if self.running:
            self.paused=not self.paused; self.status.set("PAUSED" if self.paused else "RUNNING")
    def stop(self):
        self.cancel.set(); self.status.set("STOPPING")
    def _poll_hotkeys(self):
        try:
            for name,key,fn in [("start",self.v["hk_start"].get(),self.start),
                                ("pause",self.v["hk_pause"].get(),self.pause),
                                ("stop",self.v["hk_stop"].get(),self.stop)]:
                down=bool(user32.GetAsyncKeyState(key_code(key))&0x8000)
                if down and not self.hotkeys_down.get(name,False): fn()
                self.hotkeys_down[name]=down
        except Exception: pass
        self.root.after(40,self._poll_hotkeys)
    def _clock(self):
        if self.running:
            sec=int(time.monotonic()-self.started)
            self.time_text.set(time.strftime("%H:%M:%S",time.gmtime(sec)))
        self.root.attributes("-topmost",bool(self.v["topmost"].get()))
        self.root.after(200,self._clock)

    def save_profile(self):
        data={k:v.get() for k,v in self.v.items()}
        path=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("Auto clicker profile","*.json")])
        if path:
            try:
                with open(path,"w",encoding="utf-8") as f: json.dump(data,f,indent=2)
                messagebox.showinfo("Saved","Profile saved successfully.")
            except Exception as e: messagebox.showerror("Save failed",str(e))
    def load_profile(self):
        path=filedialog.askopenfilename(filetypes=[("Auto clicker profile","*.json")])
        if not path:return
        try:
            with open(path,encoding="utf-8") as f: data=json.load(f)
            for k,val in data.items():
                if k in self.v: self.v[k].set(val)
            messagebox.showinfo("Loaded","Profile loaded successfully.")
        except Exception as e: messagebox.showerror("Load failed",str(e))
    def defaults(self):
        defaults={"button":"Left","target":"Current cursor","x":"500","y":"400",
        "points":"500,400; 700,400; 700,600","speed_mode":"Clicks per second",
        "cps":"20","interval":"50","random_min":"25","random_max":"75","pattern":"Single",
        "hold":"0","burst":"1","burst_gap":"0","random_burst":False,"jitter":False,
        "restore_cursor":True,"continuous_run":True,"use_click_limit":False,"click_limit":"1000000",
        "use_time_limit":False,"time_limit":"60","start_delay":"0","max_minutes":"0",
        "use_work_rest":False,"work_seconds":"30","rest_seconds":"5","repeat_cycles":False,
        "stop_on_move":False,"confirm_start":False,"reset_counter":True,"topmost":False,
        "minimize_start":False,"stop_on_error":True,"safety_cap":"1000",
        "hk_start":"F6","hk_pause":"F7","hk_stop":"F8"}
        for k,val in defaults.items():
            if k in self.v: self.v[k].set(val)
    def open_profile_folder(self):
        import os
        os.startfile(os.path.expanduser("~"))
    def close(self):
        self.cancel.set()
        self.root.after(50,self.root.destroy)

if __name__=="__main__":
    root=tk.Tk()
    app=AutoClicker(root)
    root.mainloop()
