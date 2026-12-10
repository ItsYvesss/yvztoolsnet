import os
import sys
import ctypes
import json
import time
import threading
import subprocess
import traceback
import importlib.util
import urllib.request
import urllib.error
import urllib.parse
import re
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, colorchooser
from pathlib import Path
import tkinter.font as tkfont
from PIL import Image, ImageTk, ImageFilter, ImageOps

ARTWORK = {"whole_lotta_red":"whole_lotta_red_background.jpg","love_sick":"love_sick_background.jpg","dopamine":"dopamine_background.png","utopia":"Travis_Scott_-_Utopia.png","housewife":"housewife_background.jpg","plan_a":"plan_a_background.jpg","astroworld":"astroworld_background.png","yvl":"ken_carson_background.png"}
NEW_ACCENTS = {"whole_lotta_red":["#C51D35","#FF6879"],"love_sick":["#D64E85","#FFACD0"],"dopamine":["#2463EB","#83B9FF"],"utopia":["#A87948","#E6C49D"]}

APP_NAME = 'YVZTOOLS — NetMath Space'
from version import APP_VERSION, DISPLAY_VERSION

VERSION = APP_VERSION
BASE = Path(__file__).resolve().parent
# In a PyInstaller one-file build, __file__ points into temporary _MEIPASS.
# Installed executables live beside sys.executable, not in that temp folder.
INSTALL_DIR = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else BASE
CORE_PATH = BASE / 'yvznetmath_core.py'

spec = importlib.util.spec_from_file_location('yvznetmath_core', CORE_PATH)
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)

BG = '#070B1A'
PANEL = '#0D1330'
PANEL2 = '#121A3F'
TEXT = '#EAF0FF'
MUTED = '#8E9BCB'
BLUE = '#45A3FF'
PURPLE = '#A66BFF'
CYAN = '#55D7FF'
GREEN = '#45E0A8'
RED = '#FF6B8A'


class RoundedButton(tk.Canvas):
    """Small theme-aware rounded button with hover/pressed animation."""
    def __init__(self, master, text, command, fill, hover, fg='white', height=38, radius=16, **kwargs):
        super().__init__(master, height=height, highlightthickness=0, bd=0,
                         bg=master.cget('bg'), cursor='hand2', **kwargs)
        # Keep every primary action button on one consistent theme accent.
        try:
            theme_name = master.winfo_toplevel().theme_name
        except Exception:
            theme_name = ''
        if theme_name == 'dark':
            fill, hover = '#318BFA', '#58A8FF'
        elif theme_name in ('red', 'housewife'):
            fill, hover = ('#D92742', '#F0445E') if theme_name == 'red' else ('#E52E49', '#FF526B')
        elif theme_name == 'plan_a':
            fill, hover, fg = '#D6A83A', '#F2D06B', '#211704'
        elif theme_name in NEW_ACCENTS:
            fill, hover = NEW_ACCENTS[theme_name]
            fg = 'white'
        elif theme_name == 'orange':
            fill, hover = '#F28C28', '#FFAD4D'
        elif theme_name == 'yvl':
            fill, hover, fg = '#FFFFFF', '#D8D8D8', '#050505'
        elif theme_name == 'astroworld':
            # Premium black-and-gold treatment, matching YVL's strong contrast.
            if fill == PURPLE:
                fill, hover, fg = '#76521B', '#C89A35', '#FFF8E8'
            else:
                fill, hover, fg = '#D5A93F', '#F4D77A', '#171006'
        self.text = text
        self.command = command
        self.fill = fill
        self.hover = hover
        self.fg = fg
        self.height = height
        self.radius = radius
        self.enabled = True
        self._hover = False
        self._hover_progress = 0.0
        self._hover_target = 0.0
        self._hover_after = None
        self.bind('<Enter>', self._enter)
        self.bind('<Leave>', self._leave)
        self.bind('<ButtonPress-1>', self._press)
        self.bind('<ButtonRelease-1>', self._release)
        self.bind('<Configure>', lambda e: self._draw())
        self._draw()

    def _enter(self, _=None):
        if self.enabled:
            self._hover = True
            self._animate_hover(1.0)

    def _leave(self, _=None):
        self._hover = False
        self._animate_hover(0.0)

    def _animate_hover(self, target):
        self._hover_target = target
        if self._hover_after is None:
            self._tick_hover()

    def _tick_hover(self):
        self._hover_after = None
        delta = self._hover_target - self._hover_progress
        if abs(delta) < 0.04:
            self._hover_progress = self._hover_target
        else:
            self._hover_progress += delta * 0.38
        self._draw()
        if self._hover_progress != self._hover_target:
            try:
                self._hover_after = self.after(16, self._tick_hover)
            except tk.TclError:
                self._hover_after = None

    def _press(self, _=None):
        if self.enabled:
            self._draw(pressed=True)

    def _release(self, _=None):
        if self.enabled:
            self._draw()
            if self.command:
                self.command()

    def _draw(self, pressed=False):
        self.delete('all')
        if getattr(self, '_glass_corner', None) is not None:
            self.create_image(0, 0, image=self._glass_corner, anchor='nw')
        w = max(self.winfo_width(), 1)
        h = max(self.winfo_height(), 1)
        fill = _lerp_hex(self.fill, self.hover, self._hover_progress)
        if not self.enabled:
            fill = PANEL2
        yoff = 1 if pressed and self.enabled else 0
        r = min(self.radius, h // 2 - 1, w // 2 - 1)
        # Rounded rectangle made from a central rectangle + four circles.
        self.create_rectangle(r, yoff, w-r, h-yoff, fill=fill, outline='')
        self.create_rectangle(0, r+yoff, w, h-r-yoff, fill=fill, outline='')
        for x, y in ((r, r+yoff), (w-r, r+yoff), (r, h-r-yoff), (w-r, h-r-yoff)):
            self.create_oval(x-r, y-r, x+r, y+r, fill=fill, outline='')
        self.create_rectangle(r+2, yoff+2, w-r-2, h-yoff-2, outline=BLUE if self._hover and self.enabled else '', width=1)
        try:
            rainbow_mode = self.winfo_toplevel().theme_name == 'rainbow'
        except Exception:
            rainbow_mode = False
        if rainbow_mode and self.enabled:
            # Fill the complete button face with a smooth spectrum; no stripe underneath.
            import math
            spectrum = ['#FF3B30', '#FF8A00', '#FFD400', '#35C759', '#24C8FF', '#5856D6', '#BF5AF2']
            steps = min(max(w, 80), 180)
            for i in range(steps):
                x0 = i * w / steps
                x1 = (i + 1) * w / steps + 1
                edge = min(x0, w - x1)
                inset = 0
                if edge < r:
                    inset = r - math.sqrt(max(0, r * r - (r - edge) ** 2))
                y0 = yoff + inset
                y1 = h - yoff - inset
                position = (i / max(steps - 1, 1)) * (len(spectrum) - 1)
                segment = min(int(position), len(spectrum) - 2)
                color = _lerp_hex(spectrum[segment], spectrum[segment + 1], position - segment)
                self.create_rectangle(x0, y0, x1, y1, fill=color, outline='')
        # Use the Windows emoji font at a larger size for icon-only controls.
        # This keeps the refresh symbol fully visible inside its square button.
        icon_only = self.text in ('🔄', '⟳', '↻', '⟳️')
        button_font = ('Segoe UI Emoji', 18) if icon_only else ('Segoe UI Semibold', 9)
        self.create_text(w/2, h/2+yoff, text=self.text,
                         fill=self.fg if self.enabled else MUTED,
                         font=button_font, anchor='center')

    def state(self, states=None):
        if states:
            if 'disabled' in states:
                self.enabled = False
            if '!disabled' in states:
                self.enabled = True
            self._draw()


class SpaceBackground(tk.Canvas):
    def __init__(self, master, **kwargs):
        # Callers may provide these options; set defaults without passing them twice.
        kwargs.setdefault('highlightthickness', 0)
        kwargs.setdefault('bd', 0)
        super().__init__(master, **kwargs)
        self.master = master
        self.stars = []
        self.t = 0
        self.running = True
        self._yvl_background_source = None
        self._yvl_background_scaled = None
        self._yvl_background_size = None
        self._astroworld_background_source = None
        self._astroworld_background_scaled = None
        self._astroworld_background_size = None
        self._housewife_background_source = None
        self._housewife_background_scaled = None
        self._housewife_background_size = None
        self._plan_a_background_source = None
        self._plan_a_background_scaled = None
        self._plan_a_background_size = None
        try:
            self._housewife_background_source = Image.open(BASE / 'assets' / 'housewife_background.jpg').convert('RGB')
        except (OSError, ValueError):
            self._housewife_background_source = None
        try:
            self._plan_a_background_source = Image.open(BASE / 'assets' / 'plan_a_background.jpg').convert('RGB')
        except (OSError, ValueError):
            self._plan_a_background_source = None
        try:
            # Use high-quality PIL scaling for both premium artwork themes.
            self._yvl_background_source = Image.open(
                BASE / 'assets' / 'ken_carson_background.png').convert('RGB')
        except (OSError, ValueError):
            try:
                self._yvl_background_source = Image.open(
                    BASE / 'assets' / 'yvl_theme_art.gif').convert('RGB')
            except (OSError, ValueError):
                self._yvl_background_source = None
        try:
            self._astroworld_background_source = Image.open(
                BASE / 'assets' / 'astroworld_background.png').convert('RGB')
        except (OSError, ValueError):
            self._astroworld_background_source = None
        self._album_cache = {}
        self._seed_stars()
        self._bw, self._bh = 900, 650
        self.bind('<Configure>', self._on_resize)
        self.after(24, self.animate)

    def _on_resize(self, e):
        # Only remember the size; the animation loop repaints. Redrawing here on every
        # drag event is what made resizing laggy/stuck.
        self._bw, self._bh = e.width, e.height

    def _seed_stars(self):
        import random
        self.stars = []
        for i in range(95):
            self.stars.append([
                random.uniform(0, 1200), random.uniform(0, 900),
                random.choice([1, 1, 1, 2]),
                random.uniform(0.15, 0.65),
                random.uniform(0, 6.28),
            ])

    def animate(self):
        if not self.running:
            return
        self.t += 1
        self.draw()
        self.after(24, self.animate)

    def stop_animation(self):
        self.running = False

    def draw(self):
        self.delete('all')
        w = max(self.winfo_width(), self._bw, 1)
        h = max(self.winfo_height(), self._bh, 1)

        theme = getattr(self.master, 'theme_name', 'dark')
        # Paint the complete canvas first so no unpainted edge can reveal Tk's
        # default white widget background during a resize or theme switch.
        self.create_rectangle(0, 0, w, h, fill=BG, outline='', tags='base-background')
        palettes = {
            'dark': ([('#040714',0.0),('#071129',.25),('#0B1433',.52),('#17103A',.78),('#06091C',1.0)], '#77A5FF','#254BA5','#6337A0'),
            'rainbow': ([('#10051F',0.0),('#190A2C',.25),('#101832',.52),('#25103A',.78),('#08091C',1.0)], '#FF83D8','#42E8FF','#B56BFF'),
            'pink': ([('#FFF8FC',0.0),('#FFF1F7',.25),('#FFE8F1',.55),('#FFF7FB',1.0)], '#E88CAF','#F4B8D0','#E5A4C1'),
            'chocolate': ([('#241006',0.0),('#3B1B0B',.25),('#593018',.55),('#2D1308',1.0)], '#FFE0BD','#A65A2A','#C47A43'),
            'orange': ([('#160A02',0.0),('#221005',.25),('#321607',.55),('#431F09',1.0)], '#FFB15C','#8C4814','#C55D13'),
            'purple': ([('#090518',0.0),('#110822',.25),('#190D32',.55),('#241047',1.0)], '#C08CFF','#54309A','#7D4AC2'),
            'hacker': ([('#010302',0.0),('#031008',.3),('#04160A',.62),('#020905',1.0)], '#39FF88','#0B5E31','#168C48'),
            'red': ([('#070203',0.0),('#130407',.3),('#22070B',.62),('#090304',1.0)], '#FF526A','#741526','#9B263E'),
            'yvl': ([('#08060D',0.0),('#120F1B',.3),('#211A30',.62),('#09070F',1.0)], '#B69CFF','#594477','#9B7BFF'),
            'oreo': ([('#F7F3EE',0.0),('#E7E0D8',.3),('#C9BFB4',.62),('#F7F3EE',1.0)], '#3B2923','#6B5145','#241B18'),
            'astroworld': ([('#080603',0.0),('#171006',.35),('#241807',.72),('#090704',1.0)], '#E8C66A','#9A7024','#D5A943'),
            'housewife': ([('#180609',0.0),('#2B0A10',.35),('#4A111A',.72),('#160509',1.0)], '#FF7185','#9D1E35','#F0445E'),
            'plan_a': ([('#100B03',0.0),('#241A08',.35),('#3A2A0C',.72),('#120D04',1.0)], '#F2D06B','#8C671D','#D6A83A')
        }
        bands, star, arc1, arc2 = palettes.get(theme, palettes['dark'])

        for i in range(len(bands) - 1):
            y0 = int(h * bands[i][1])
            y1 = int(h * bands[i + 1][1])
            self.create_rectangle(0, y0, w, y1, fill=bands[i][0], outline='')

        # ASTROWORLD uses the same full-bleed, high-quality cover treatment as YVL,
        # with a warm dark-gold grade so the interface remains readable.
        if theme == 'astroworld' and self._astroworld_background_source is not None:
            try:
                target_size = (max(1, int(w)), max(1, int(h)))
                if self._astroworld_background_scaled is None or self._astroworld_background_size != target_size:
                    source = self._astroworld_background_source
                    scale = max(target_size[0] / source.width, target_size[1] / source.height)
                    resized_size = (max(target_size[0], int(source.width * scale + 0.5)),
                                    max(target_size[1], int(source.height * scale + 0.5)))
                    resized = source.resize(resized_size, Image.Resampling.LANCZOS)
                    left = (resized.width - target_size[0]) // 2
                    top = (resized.height - target_size[1]) // 2
                    cropped = resized.crop((left, top, left + target_size[0], top + target_size[1]))
                    shade = Image.new('RGB', target_size, '#080604')
                    cropped = Image.blend(cropped, shade, 0.34)
                    cropped = cropped.filter(ImageFilter.UnsharpMask(radius=1.1, percent=110, threshold=3))
                    self._astroworld_background_scaled = ImageTk.PhotoImage(cropped)
                    self._astroworld_background_size = target_size
                self.create_image(0, 0, image=self._astroworld_background_scaled,
                                  anchor='nw', tags='astroworld-background')
            except (tk.TclError, OSError, ValueError):
                self._astroworld_background_scaled = None
                self._astroworld_background_size = None

        # KEN CARSON artwork uses high-quality Lanczos resizing and a centered
        # cover crop. Cache by window size so resizing stays smooth and efficient.
        if theme == 'yvl' and self._yvl_background_source is not None:
            try:
                target_size = (max(1, int(w)), max(1, int(h)))
                if self._yvl_background_scaled is None or self._yvl_background_size != target_size:
                    source = self._yvl_background_source
                    scale = max(target_size[0] / source.width, target_size[1] / source.height)
                    resized_size = (max(target_size[0], int(source.width * scale + 0.5)),
                                    max(target_size[1], int(source.height * scale + 0.5)))
                    resized = source.resize(resized_size, Image.Resampling.LANCZOS)
                    left = (resized.width - target_size[0]) // 2
                    top = (resized.height - target_size[1]) // 2
                    cropped = resized.crop((left, top, left + target_size[0], top + target_size[1]))
                    cropped = cropped.filter(ImageFilter.UnsharpMask(radius=1.2, percent=115, threshold=3))
                    self._yvl_background_scaled = ImageTk.PhotoImage(cropped)
                    self._yvl_background_size = target_size
                self.create_image(0, 0, image=self._yvl_background_scaled,
                                  anchor='nw', tags='ken-carson-background')
            except (tk.TclError, OSError, ValueError):
                self._yvl_background_scaled = None
                self._yvl_background_size = None

        if theme == 'housewife' and self._housewife_background_source is not None:
            try:
                target_size = (max(1, int(w)), max(1, int(h)))
                if self._housewife_background_scaled is None or self._housewife_background_size != target_size:
                    source = self._housewife_background_source
                    scale = max(target_size[0] / source.width, target_size[1] / source.height)
                    resized_size = (max(target_size[0], int(source.width * scale + 0.5)), max(target_size[1], int(source.height * scale + 0.5)))
                    resized = source.resize(resized_size, Image.Resampling.LANCZOS)
                    left = (resized.width - target_size[0]) // 2
                    top = (resized.height - target_size[1]) // 2
                    cropped = resized.crop((left, top, left + target_size[0], top + target_size[1]))
                    cropped = Image.blend(cropped, Image.new('RGB', target_size, '#170307'), 0.28)
                    self._housewife_background_scaled = ImageTk.PhotoImage(cropped)
                    self._housewife_background_size = target_size
                self.create_image(0, 0, image=self._housewife_background_scaled, anchor='nw', tags='housewife-background')
            except (tk.TclError, OSError, ValueError):
                self._housewife_background_scaled = None
                self._housewife_background_size = None
        if theme == 'plan_a' and self._plan_a_background_source is not None:
            try:
                target_size = (max(1, int(w)), max(1, int(h)))
                if self._plan_a_background_scaled is None or self._plan_a_background_size != target_size:
                    source = self._plan_a_background_source
                    scale = max(target_size[0] / source.width, target_size[1] / source.height)
                    resized_size = (max(target_size[0], int(source.width * scale + 0.5)), max(target_size[1], int(source.height * scale + 0.5)))
                    resized = source.resize(resized_size, Image.Resampling.LANCZOS)
                    left = (resized.width - target_size[0]) // 2
                    top = (resized.height - target_size[1]) // 2
                    cropped = resized.crop((left, top, left + target_size[0], top + target_size[1]))
                    cropped = Image.blend(cropped, Image.new('RGB', target_size, '#171006'), 0.20)
                    self._plan_a_background_scaled = ImageTk.PhotoImage(cropped)
                    self._plan_a_background_size = target_size
                self.create_image(0, 0, image=self._plan_a_background_scaled, anchor='nw', tags='plan-a-background')
            except (tk.TclError, OSError, ValueError):
                self._plan_a_background_scaled = None
                self._plan_a_background_size = None
        if theme in NEW_ACCENTS:
            try:
                key = (theme, w, h)
                if key not in self._album_cache:
                    with Image.open(BASE / 'assets' / ARTWORK[theme]) as source:
                        art = ImageOps.fit(source.convert('RGB'), (w, h), method=Image.Resampling.LANCZOS)
                    art = Image.blend(art, Image.new('RGB', (w, h), '#080808'), 0.18)
                    self._album_cache = {key: ImageTk.PhotoImage(art)}
                self.create_image(0, 0, image=self._album_cache[key], anchor='nw')
            except (OSError, ValueError, tk.TclError):
                pass
        if theme in ARTWORK:
            return

        # Slow parallax stars. The phase creates a subtle twinkle.
        for s in self.stars:
            x, y, r, speed, phase = s
            xx = (x - self.t * speed * 1.2) % (w + 20) - 10
            yy = (y + math.sin(self.t * 0.012 + phase) * 7) % h
            twinkle = 0.65 + 0.35 * math.sin(self.t * 0.06 + phase)
            rr = max(1, r + (1 if twinkle > .92 else 0))
            self.create_oval(xx-rr, yy-rr, xx+rr, yy+rr, fill=star, outline='')

        # Moving nebula/orbit accents.
        drift = math.sin(self.t * 0.008) * 18
        self.create_oval(-180 + drift, h-300, 340 + drift, h+230,
                         outline=arc1, width=2)
        self.create_oval(w-360-drift, -160, w+190-drift, 380,
                         outline=arc2, width=2)
        self.create_oval(w*.50+drift, h*.16, w*.98+drift, h*.92,
                         outline=arc1, width=1)

        # Tiny shooting-star streak every so often.
        if (self.t // 8) % 75 == 0:
            sx = (self.t * 4) % max(w, 1)
            sy = 100 + (self.t * 2) % max(int(h*.55), 1)
            self.create_line(sx, sy, sx+34, sy+9,
                             fill={'dark':'#B9D7FF','pink':'#F1A8C5','purple':'#D7B8FF','chocolate':'#F0B27A','orange':'#FFD09A','hacker':'#6DFFAA','red':'#FF8797','rainbow':'#FF83D8','astroworld':'#E8C66A','plan_a':'#F2D06B'}.get(theme, '#B9D7FF'), width=2)

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f'{APP_NAME} {DISPLAY_VERSION}')
        self.minsize(820, 600)
        self._restore_window_geometry()
        self.resizable(True, True)
        self._fullscreen = False
        self.bind('<F11>', self._toggle_fullscreen)
        self.bind('<Escape>', lambda e: self._toggle_fullscreen(force=False) if self._fullscreen else None)
        # Keep the root/client-area background explicitly on the active theme color.
        # This prevents Windows/Tk from exposing a default-white strip around the placed canvas.
        self.configure(bg=BG, highlightthickness=0, bd=0)
        # Use the actual YVZTools brand icon for both the title bar and Windows taskbar.
        try:
            self.iconbitmap(str(BASE / 'yvztools.ico'))
        except (tk.TclError, OSError):
            pass
        try:
            self._window_icon_img = tk.PhotoImage(file=str(BASE / 'yvztools_logo.png'))
            self.iconphoto(True, self._window_icon_img)
            # Explicitly set both native Windows window/taskbar icon slots.
            # Tk's iconphoto alone can leave the generic Python icon on some builds.
            if sys.platform == 'win32':
                self.update_idletasks()
                icon_handle = ctypes.windll.user32.LoadImageW(
                    None, str(BASE / 'yvztools.ico'), 1, 0, 0, 0x0010 | 0x0040
                )
                if icon_handle:
                    hwnd = self.winfo_id()
                    ctypes.windll.user32.SendMessageW(hwnd, 0x0080, 0, icon_handle)
                    ctypes.windll.user32.SendMessageW(hwnd, 0x0080, 1, icon_handle)
                    self._native_app_icon_handle = icon_handle
        except (tk.TclError, OSError, AttributeError):
            self._window_icon_img = None
        self.protocol('WM_DELETE_WINDOW', self.on_exit)
        self.last_extracted = None
        self.last_tab = None
        self.chrome_ok = False
        self.busy = False
        self._status_check_running = False
        self._update_check_running = False
        self.theme_name = core.load_config().get('theme', 'dark')
        self.themes = {
            'dark': {
                'label':'🌌 SPACE BLUE', 'BG':'#050817','PANEL':'#0B1230','PANEL2':'#101A42',
                'TEXT':'#F2F6FF','MUTED':'#91A1CC','ACCENT':'#318BFA',
                'PURPLE':'#318BFA','CYAN':'#58A8FF','GREEN':'#4BE3B0','BORDER':'#263C82'
            },
            'pink': {
                'label':'🌸 ALL PINK', 'BG':'#FFF4F9','PANEL':'#FFEAF3','PANEL2':'#FFDCEB',
                'TEXT':'#54263C','MUTED':'#A96F89','ACCENT':'#F05A9D',
                'PURPLE':'#D94F91','CYAN':'#FF8FBE','GREEN':'#E86FA8','BORDER':'#F3A9C9'
            },
            'hacker': {
                'label':'☠ HACKER GREEN', 'BG':'#020604','PANEL':'#06110A','PANEL2':'#0A1B10',
                'TEXT':'#D7FFE4','MUTED':'#6EA77D','ACCENT':'#19E66B',
                'PURPLE':'#00B84A','CYAN':'#59FF9A','GREEN':'#39FF88','BORDER':'#135E32'
            },
            'red': {
                'label':'🔥 CRIMSON', 'BG':'#090304','PANEL':'#190608','PANEL2':'#260A0E',
                'TEXT':'#FFF1F2','MUTED':'#B9868D','ACCENT':'#D92742',
                'PURPLE':'#D92742','CYAN':'#F0445E','GREEN':'#58D89A','BORDER':'#6F1826'
            },
            'purple': {
                'label':'💜 NEON PURPLE', 'BG':'#090518','PANEL':'#120A2B','PANEL2':'#1B1040',
                'TEXT':'#F4EEFF','MUTED':'#A99AC7','ACCENT':'#A66BFF',
                'PURPLE':'#C9A8FF','CYAN':'#A98BFF','GREEN':'#B99AFF','BORDER':'#54309A'
            },
            'chocolate': {
                'label':'🍫 CHOCOLATE • COCOA & CARAMEL', 'BG':'#241006','PANEL':'#3B1B0B','PANEL2':'#593018',
                'TEXT':'#FFF4E8','MUTED':'#C9A88D','ACCENT':'#D28A50',
                'PURPLE':'#B97843','CYAN':'#F0C69A','GREEN':'#D28A50','BORDER':'#80502F'
            },
            'orange': {
                'label':'🍊 SOLAR ORANGE', 'BG':'#160A02','PANEL':'#261306','PANEL2':'#3A1D08',
                'TEXT':'#FFF5E8','MUTED':'#C7A27E','ACCENT':'#F28C28',
                'PURPLE':'#F28C28','CYAN':'#FFAD4D','GREEN':'#72E0A8','BORDER':'#8C4814'
            },
            'yvl': {
                'label':'♛ KEN CARSON • BLACK & WHITE', 'BG':'#050505','PANEL':'#101010','PANEL2':'#1B1B1B',
                'TEXT':'#FFFFFF','MUTED':'#A6A6A6','ACCENT':'#FFFFFF',
                'PURPLE':'#D8D8D8','CYAN':'#F2F2F2','GREEN':'#D0D0D0','BORDER':'#555555'
            },
            'oreo': {
                'label':'🍪 OREO • COCOA & CREAM', 'BG':'#F7F3EE','PANEL':'#FFFFFF','PANEL2':'#E8E0D8',
                'TEXT':'#241B18','MUTED':'#76665D','ACCENT':'#3B2923',
                'PURPLE':'#8A6B5B','CYAN':'#C5A995','GREEN':'#8C5E48','BORDER':'#C8B9AC'
            },
            'rainbow': {
                'label':'🌈 FULL SPECTRUM', 'BG':'#10091B','PANEL':'#1A1028','PANEL2':'#261735',
                'TEXT':'#FFFFFF','MUTED':'#D2C2E2','ACCENT':'#FF405F',
                'PURPLE':'#9B59FF','CYAN':'#24C8FF','GREEN':'#FFD43B','BORDER':'#8B4DB5'
            },
            'astroworld': {
                'label':'🌵 ASTROWORLD • GOLDEN HOUR', 'BG':'#080604','PANEL':'#100D09','PANEL2':'#1C160D',
                'TEXT':'#FFF8E8','MUTED':'#B9A77F','ACCENT':'#D5A93F',
                'PURPLE':'#8B6422','CYAN':'#F4D77A','GREEN':'#E0B94F','BORDER':'#76551D'
            },
            'housewife': {
                'label':'💋 HOUSEWIFE', 'BG':'#170509','PANEL':'#260910','PANEL2':'#381019',
                'TEXT':'#FFF0F2','MUTED':'#D49AA4','ACCENT':'#E52E49',
                'PURPLE':'#C51F3B','CYAN':'#FF7185','GREEN':'#F0445E','BORDER':'#8F1B30'
            },
            'plan_a': {
                'label':'✦ PLAN A', 'BG':'#100B03','PANEL':'#201707','PANEL2':'#30230B',
                'TEXT':'#FFF8E7','MUTED':'#C9B47C','ACCENT':'#D6A83A',
                'PURPLE':'#A77B25','CYAN':'#F2D06B','GREEN':'#E6BD55','BORDER':'#8C671D'
            }
        }
        self.themes.update({
            'whole_lotta_red': dict(label='WHOLE LOTTA RED', BG='#180508', PANEL='#180508', PANEL2='#180508', TEXT='#FFFFFF', MUTED='#E0DDE0', ACCENT='#C51D35', PURPLE='#C51D35', CYAN='#FF6879', GREEN='#FF6879', BORDER='#C51D35'),
            'love_sick': dict(label='LOVE SICK', BG='#25101C', PANEL='#25101C', PANEL2='#25101C', TEXT='#FFFFFF', MUTED='#E0DDE0', ACCENT='#D64E85', PURPLE='#D64E85', CYAN='#FFACD0', GREEN='#FFACD0', BORDER='#D64E85'),
            'dopamine': dict(label='DOPAMINE', BG='#08162D', PANEL='#08162D', PANEL2='#08162D', TEXT='#FFFFFF', MUTED='#E0DDE0', ACCENT='#2463EB', PURPLE='#2463EB', CYAN='#83B9FF', GREEN='#83B9FF', BORDER='#2463EB'),
            'utopia': dict(label='UTOPIA', BG='#211810', PANEL='#211810', PANEL2='#211810', TEXT='#FFFFFF', MUTED='#E0DDE0', ACCENT='#A87948', PURPLE='#A87948', CYAN='#E6C49D', GREEN='#E6C49D', BORDER='#A87948'),
        })
        if self.theme_name in ARTWORK:
            try:
                title_art = ARTWORK[self.theme_name]
                title_image = Image.open(BASE / 'assets' / title_art).convert('RGB')
                title_image.thumbnail((64, 64), Image.Resampling.LANCZOS)
                self._theme_title_icon = ImageTk.PhotoImage(title_image)
                self.iconphoto(True, self._theme_title_icon)
            except (tk.TclError, OSError, ValueError):
                self._theme_title_icon = None
        self.answer_style = self._load_answer_style(self.theme_name)
        self._apply_theme_constants()
        self._build_styles()
        self._build_ui()
        self.bind('<Configure>', self._on_window_resize, add='+')
        self.refresh_status()
        # refresh_status schedules its own lightweight background polling.
        self.check_update_status()

    def _restore_window_geometry(self):
        """Restore a sensible saved window size without accepting broken values."""
        geometry = '1180x760'
        try:
            saved = core.load_config().get('window_geometry', '')
            match = re.fullmatch(r'(\d+)x(\d+)([+-]\d+){2}', str(saved))
            if match:
                width, height = int(match.group(1)), int(match.group(2))
                if 820 <= width <= 3200 and 600 <= height <= 2400:
                    geometry = saved
        except (TypeError, ValueError, tk.TclError):
            pass
        self.geometry(geometry)

    def _save_window_geometry(self):
        """Persist the last normal window size and position."""
        try:
            if self.state() == 'normal' and not self._fullscreen:
                cfg = core.load_config()
                cfg['window_geometry'] = self.geometry()
                core.save_config(cfg)
        except (OSError, tk.TclError, TypeError):
            pass

    def _on_window_resize(self, event=None):
        """Keep the dashboard readable at every supported window width."""
        if event is not None and event.widget is not self:
            return
        width = max(self.winfo_width(), 820)
        compact = width < 1000
        side_pad = 12 if compact else 26
        gap = 6 if compact else 8
        bottom_pad = 10 if compact else 20
        try:
            # Update controls stay on their own dedicated header row.
            # Never re-pack them during resize: this keeps refresh beside status.
            self.grid_columnconfigure(0, weight=1, minsize=225 if compact else 275)
            self.grid_columnconfigure(1, weight=2, minsize=310 if compact else 390)
            self.header_frame.grid_configure(padx=side_pad)
            self.left_frame.grid_configure(padx=(side_pad, gap), pady=(0, bottom_pad))
            self.right_frame.grid_configure(padx=(gap, side_pad), pady=(0, bottom_pad))
        except (AttributeError, tk.TclError):
            pass

    def _toggle_fullscreen(self, event=None, force=None):
        self._fullscreen = (not self._fullscreen) if force is None else force
        self.attributes('-fullscreen', self._fullscreen)

    def _apply_theme_constants(self):
        global BG, PANEL, PANEL2, TEXT, MUTED, BLUE, PURPLE, CYAN, GREEN, RED
        t = self.themes.get(self.theme_name, self.themes['dark'])
        BG, PANEL, PANEL2 = t['BG'], t['PANEL'], t['PANEL2']
        TEXT, MUTED = t['TEXT'], t['MUTED']
        BLUE, PURPLE, CYAN, GREEN = t['ACCENT'], t['PURPLE'], t['CYAN'], t['GREEN']
        RED = (t['ACCENT'] if self.theme_name in ('red', 'orange') else
               '#D94F72' if self.theme_name == 'pink' else '#FF6B8A')

    def toggle_theme(self):
        # Theme selector shown from the main control deck.
        win = tk.Toplevel(self)
        win.title('YVZTOOLS • Choose Theme')
        win.geometry('520x500')
        win.resizable(False, False)
        win.configure(bg=BG)
        try:
            win.transient(self)
            win.grab_set()
        except Exception:
            pass

        tk.Label(win, text='YVZTOOLS THEME STUDIO',
                 bg=BG, fg=TEXT, font=('Segoe UI Black', 15)).pack(pady=(20, 4))
        tk.Label(win, text='Pick a visual style for your entire control center',
                 bg=BG, fg=MUTED, font=('Segoe UI', 9)).pack(pady=(0, 14))

        def choose(name):
            self._save_answer_style_for_theme()
            self.theme_name = name
            self.answer_style = self._load_answer_style(name)
            cfg = core.load_config()
            cfg['theme'] = name
            core.save_config(cfg)
            win.destroy()
            for child in list(self.winfo_children()):
                child.destroy()
            self._apply_theme_constants()
            try:
                if name in ARTWORK:
                    with Image.open(BASE / 'assets' / ARTWORK[name]) as source:
                        icon = source.convert('RGB')
                        icon.thumbnail((64, 64))
                    self._theme_title_icon = ImageTk.PhotoImage(icon)
                    self.iconphoto(True, self._theme_title_icon)
                elif getattr(self, '_window_icon_img', None):
                    self.iconphoto(True, self._window_icon_img)
            except (OSError, ValueError, tk.TclError):
                pass
            self.configure(bg=BG)
            self._build_styles()
            self._build_ui()
            self.refresh_status()

        canvas = tk.Canvas(win, bg=BG, highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(win, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y', padx=(0, 8), pady=8)
        canvas.pack(side='left', fill='both', expand=True, padx=(12, 0), pady=8)
        grid_frame = tk.Frame(canvas, bg=BG)
        window_id = canvas.create_window((0, 0), window=grid_frame, anchor='nw')
        grid_frame.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfigure(window_id, width=e.width))
        canvas.bind_all('<MouseWheel>', lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), 'units'))
        win.bind('<Destroy>', lambda e: win.unbind_all('<MouseWheel>') if e.widget is win else None)
        columns = 3
        for index, name in enumerate(self.themes):
            t = self.themes[name]
            card = tk.Frame(grid_frame, bg=t['PANEL'], highlightthickness=2,
                            highlightbackground=t['ACCENT'], width=124, height=124)
            card.grid(row=index // columns, column=index % columns, padx=7, pady=7, sticky='nsew')
            card.grid_propagate(False)
            tk.Frame(card, bg=t['ACCENT'], height=8).pack(fill='x')
            btn = tk.Button(card, text=t['label'], command=lambda x=name: choose(x),
                            bg=t['PANEL2'], fg=t['TEXT'], activebackground=t['ACCENT'],
                            activeforeground='white', relief='flat', bd=0,
                            wraplength=108, justify='center',
                            font=('Segoe UI Semibold', 9), cursor='hand2')
            btn.pack(fill='both', expand=True, padx=7, pady=7)
        for col in range(columns):
            grid_frame.grid_columnconfigure(col, weight=1)


    def _build_styles(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('TLabel', background=PANEL, foreground=TEXT, font=('Segoe UI', 9))
        style.configure('Muted.TLabel', background=PANEL, foreground=MUTED, font=('Segoe UI', 8))
        style.configure('Title.TLabel', background=BG, foreground=TEXT, font=('Segoe UI Semibold', 19))
        style.configure('Sub.TLabel', background=BG, foreground=MUTED, font=('Segoe UI', 8))
        style.configure('Card.TFrame', background=PANEL)
        style.configure('Card2.TFrame', background=PANEL2)
        accent_text = '#211704' if self.theme_name == 'plan_a' else ('#111111' if self.theme_name in ('yvl', 'astroworld') else 'white')
        style.configure('Accent.TButton', font=('Segoe UI Semibold', 8), foreground=accent_text, background=BLUE, padding=(8, 6), borderwidth=0)
        style.map('Accent.TButton', foreground=[('disabled', MUTED)], background=[('active', CYAN), ('disabled', PANEL2)])
        style.configure('Purple.TButton', font=('Segoe UI Semibold', 8), foreground=accent_text, background=BLUE, padding=(8, 6), borderwidth=0)
        style.map('Purple.TButton', foreground=[('disabled', MUTED)], background=[('active', CYAN), ('disabled', PANEL2)])
        style.configure('Soft.TButton', font=('Segoe UI Semibold', 8), foreground=accent_text, background=BLUE, padding=(8, 6), borderwidth=0)
        style.map('Soft.TButton', foreground=[('disabled', MUTED)], background=[('active', CYAN), ('disabled', PANEL2)])

    def _build_ui(self):
        bg = SpaceBackground(self, bg=BG, highlightthickness=0, bd=0, relief='flat')
        self._space_background = bg
        bg.place(x=0, y=0, relwidth=1, relheight=1)

        border = self.themes[self.theme_name]['BORDER']

        # Header
        top = tk.Frame(self, bg=BG)
        self.grid_columnconfigure(0, weight=1, minsize=275)
        self.grid_columnconfigure(1, weight=2, minsize=390)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        top.grid(row=0, column=0, columnspan=2, sticky='ew', padx=26, pady=(18, 10))
        self.header_frame = top
        title_row = tk.Frame(top, bg=BG)
        title_row.pack(fill='x')
        # Keep the header clean: show the YVZTOOLS title without a logo beside it.
        brand_text = tk.Frame(title_row, bg=BG)
        brand_text.pack(side='left', pady=(1, 0))
        tk.Label(brand_text, text='YVZTOOLS', bg=BG, fg=TEXT, font=('Segoe UI Black', 22)).pack(anchor='w')
        tagline = ('♛ KEN CARSON • BLACK LABEL' if self.theme_name == 'yvl' else
                   'TRAVIS SCOTT • ASTROWORLD' if self.theme_name == 'astroworld' else
                   'PLAN A • GOLD EDITION' if self.theme_name == 'plan_a' else
                   'HOUSEWIFE • CRIMSON EDITION' if self.theme_name == 'housewife' else
                   'NETMATH SPACE  /  DESKTOP CONTROL CENTER')
        if self.theme_name in NEW_ACCENTS:
            tagline = self.themes[self.theme_name]['label'] + ' • ALBUM EDITION'
        tk.Label(brand_text, text=tagline, bg=BG, fg=BLUE, font=('Segoe UI Semibold', 8)).pack(anchor='w', pady=(0, 1))
        # Update controls are grouped at the far right of the title row.
        # Put the refresh square AFTER the status card so it is visibly beside it.
        update_cluster = tk.Frame(title_row, bg=BG)
        self.header_update_cluster = update_cluster
        update_cluster.pack(side='right', anchor='e', padx=(8, 0), pady=(8, 0))
        self.update_status_box = tk.Label(update_cluster, text='CHECKING UPDATES…',
                 bg=PANEL2, fg=MUTED, font=('Segoe UI Semibold', 7), padx=8, pady=5,
                 highlightthickness=1, highlightbackground='#263C82')
        self.update_status_box.pack(side='left')
        self.refresh_update_button = RoundedButton(
            update_cluster, '🔄', lambda: self.check_update_status(force=True),
            PANEL2, CYAN, height=36, radius=8, width=36
        )
        self.refresh_update_button.pack(side='left', padx=(6, 0))
        tk.Label(update_cluster, text=DISPLAY_VERSION.upper(), bg=PANEL2, fg=CYAN,
                 font=('Segoe UI Semibold', 8), padx=10, pady=5).pack(side='left', padx=(6, 0))
        self.update_button = RoundedButton(update_cluster, 'UPDATE', self.open_updater,
                 BLUE, CYAN, height=28, radius=9, width=88)
        self.update_button.pack(side='left', padx=(6, 0))
        self.update_button.pack_forget()
        tk.Frame(top, bg=self.themes[self.theme_name]['BORDER'], height=1).pack(fill='x', pady=(10, 0))

        # Main two-column layout
        left = tk.Frame(self, bg=PANEL, highlightbackground=border, highlightthickness=1)
        left.grid(row=1, column=0, sticky='nsew', padx=(26, 8), pady=(0, 20))
        self.left_frame = left
        left.pack_propagate(False)
        right = tk.Frame(self, bg=PANEL, highlightbackground=border, highlightthickness=1)
        right.grid(row=1, column=1, sticky='nsew', padx=(8, 26), pady=(0, 20))
        self.right_frame = right

        # Left: control deck
        tk.Label(left, text='YOUR WORKSPACE', bg=PANEL, fg=BLUE, font=('Segoe UI Semibold', 8)).pack(anchor='w', padx=16, pady=(18, 3))
        tk.Label(left, text='COMMAND CENTER', bg=PANEL, fg=TEXT, font=('Segoe UI Semibold', 12)).pack(anchor='w', padx=16, pady=(0, 2))
        tk.Label(left, text='Start a session, scan, then solve', bg=PANEL, fg=MUTED, font=('Segoe UI', 8)).pack(anchor='w', padx=16, pady=(0, 13))

        self.btn_r = RoundedButton(left, '01   START CHROME [R]', self.start_chrome, BLUE, CYAN, height=46, radius=13)
        self.btn_r.pack(fill='x', padx=14, pady=5)
        self.btn_y = RoundedButton(left, '02   SCAN QUESTION', self.scan, PANEL2, BLUE, TEXT, height=46, radius=13)
        self.btn_y.pack(fill='x', padx=14, pady=5)
        # One-touch equivalent of keyboard shortcut 1: scan, capture the page,
        # and immediately send the question to Gemini using preset 1.
        self.btn_full = RoundedButton(left, 'SCAN FULL', lambda: self.scan(auto_solve=True),
                                      BLUE, CYAN, '#FFFFFF', height=48, radius=13)
        self.btn_full.pack(fill='x', padx=14, pady=5)
        self.btn_a = RoundedButton(left, '03   SOLVE WITH GEMINI', self.solve, PURPLE, CYAN, height=46, radius=13)
        self.btn_a.pack(fill='x', padx=14, pady=5)

        # Compact status card
        status = tk.Frame(left, bg=PANEL2, highlightbackground=border, highlightthickness=1)
        status.pack(fill='x', padx=14, pady=(17, 10))
        tk.Label(status, text='LIVE SYSTEM STATUS', bg=PANEL2, fg=CYAN,
                 font=('Segoe UI Semibold', 8)).pack(anchor='w', padx=12, pady=(11, 7))
        self.status_debug = tk.Label(status, text='Chrome connection: checking…', bg=PANEL2, fg=MUTED,
                                      font=('Segoe UI', 8), anchor='w')
        self.status_debug.pack(fill='x', padx=12, pady=2)
        self.status_scan = tk.Label(status, text='Question scan: none yet', bg=PANEL2, fg=MUTED,
                                     font=('Segoe UI', 8), anchor='w')
        self.status_scan.pack(fill='x', padx=12, pady=(2, 10))

        tk.Label(left, text='PERSONALIZE', bg=PANEL, fg=BLUE, font=('Segoe UI Semibold', 8)).pack(anchor='w', padx=16, pady=(10, 5))
        self.btn_theme = RoundedButton(left, '✦  CHANGE THEME', self.toggle_theme, PANEL2, PURPLE, TEXT, height=40, radius=12)
        self.btn_theme.pack(fill='x', padx=14, pady=4)
        self.btn_x = RoundedButton(left, 'EXIT YVZTOOLS', self.on_exit, PANEL2, BLUE, TEXT, height=40, radius=12)
        self.btn_x.pack(fill='x', padx=14, pady=4)

        tk.Label(left, text='KEYBOARD SHORTCUTS', bg=PANEL, fg=MUTED, font=('Segoe UI Semibold', 8)).pack(anchor='w', padx=16, pady=(15, 5))
        keys = tk.Frame(left, bg=PANEL)
        keys.pack(fill='x', padx=14)
        key_items = [('1','Auto scan + solve (same as SCAN FULL)'), ('R','Start Chrome / choose profile'), ('Y','Scan only'), ('A','Solve scanned'), ('L','Answer output style'), ('2-4','Presets'), ('T','Theme'), ('X','Exit')]
        for i, (key, label) in enumerate(key_items):
            row = tk.Frame(keys, bg=PANEL)
            row.pack(fill='x', pady=1)
            tk.Label(row, text=key, bg=PANEL2, fg=CYAN, width=5,
                     font=('Consolas', 8, 'bold')).pack(side='left')
            tk.Label(row, text=label, bg=PANEL, fg=TEXT,
                     font=('Segoe UI', 8)).pack(side='left', padx=8)

        self.bind('<r>', lambda e: self.start_chrome())
        self.bind('<R>', lambda e: self.start_chrome())
        self.bind('<y>', lambda e: self.scan())
        self.bind('<a>', lambda e: self.solve())
        self.bind('<x>', lambda e: self.on_exit())
        self.bind('<KeyPress-1>', lambda e: self.scan(auto_solve=True))
        self.bind('<c>', lambda e: self.copy_answer())
        self.bind('<C>', lambda e: self.copy_answer())
        self.bind('<KeyPress-2>', lambda e: self.quick_preset('2'))
        self.bind('<KeyPress-3>', lambda e: self.quick_preset('3'))
        self.bind('<KeyPress-4>', lambda e: self.quick_preset('4'))
        self.bind('<KeyPress-t>', lambda e: self.toggle_theme())
        self.bind('<KeyPress-l>', lambda e: self.edit_answer_style())
        self.bind('<KeyPress-L>', lambda e: self.edit_answer_style())

        # Right: live workspace
        header = tk.Frame(right, bg=PANEL)
        header.pack(fill='x', padx=18, pady=(17, 0))
        tk.Label(header, text='QUESTION WORKSPACE', bg=PANEL, fg=TEXT,
                 font=('Segoe UI Semibold', 12)).pack(side='left')
        self.live_dot = tk.Label(header, text='● READY', bg=PANEL, fg=GREEN,
                                 font=('Segoe UI Semibold', 8))
        self.live_dot.pack(side='right')
        self.page_label = tk.Label(right, text='Waiting for a Netmath / NetFrancais question — start Chrome, then scan.',
                                   bg=PANEL, fg=MUTED, font=('Segoe UI', 9), anchor='w')
        self.page_label.pack(fill='x', padx=18, pady=(4, 12))

        # Question card
        qcard = tk.Frame(right, bg=PANEL2, highlightbackground=border, highlightthickness=1)
        qcard.pack(fill='x', padx=16, pady=(0, 11))
        qhead = tk.Frame(qcard, bg=PANEL2)
        qhead.pack(fill='x', padx=12, pady=(8, 0))
        tk.Label(qhead, text='QUESTION', bg=PANEL2, fg=CYAN,
                 font=('Segoe UI Semibold', 9)).pack(side='left')
        tk.Label(qhead, text='SCANNED', bg=PANEL2, fg=MUTED,
                 font=('Segoe UI', 7)).pack(side='right')
        self.question = tk.Text(qcard, bg=PANEL2, fg=TEXT, insertbackground=TEXT,
                                selectbackground='#34488B', relief='flat', wrap='word',
                                font=('Segoe UI', 11), height=4, padx=4, pady=4)
        self.question.pack(fill='x', padx=12, pady=(3, 10))
        self.question.configure(state='disabled')

        # Solution card
        solcard = tk.Frame(right, bg=PANEL2, highlightbackground=border, highlightthickness=1)
        solcard.pack(fill='both', expand=True, padx=16, pady=(0, 11))
        solhead = tk.Frame(solcard, bg=PANEL2)
        solhead.pack(fill='x', padx=12, pady=(8, 0))
        tk.Label(solhead, text='AI SOLUTION', bg=PANEL2, fg=GREEN,
                 font=('Segoe UI Semibold', 9)).pack(side='left')
        progress_row = tk.Frame(solcard, bg=PANEL2)
        progress_row.pack(fill='x', padx=12, pady=(5, 2))
        self.solution_status = tk.Label(progress_row, text='WAITING', bg=PANEL2, fg=MUTED,
                                        font=('Segoe UI Semibold', 8))
        self.solution_status.pack(side='left')
        self.ai_eta = tk.Label(progress_row, text='', bg=PANEL2, fg=MUTED,
                               font=('Segoe UI', 8))
        self.ai_eta.pack(side='right')

        self.ai_progress = tk.Canvas(solcard, height=7, bg=PANEL2, highlightthickness=0, bd=0)
        self.ai_progress.pack(fill='x', padx=12, pady=(0, 7))
        self.ai_progress_value = 0
        self.ai_progress_mode = 'idle'
        self.ai_progress_after = None
        self.ai_progress_phase = 0
        self.ai_progress.bind('<Configure>', lambda e: self.draw_ai_progress())

        self.solution = tk.Text(solcard, bg=PANEL2, fg=TEXT, insertbackground=TEXT,
                                selectbackground='#34488B', relief='flat', wrap='word',
                                font=('Segoe UI', 11), padx=14, pady=10, spacing1=2, spacing3=3)
        self.solution.pack(fill='both', expand=True, padx=12, pady=(0, 10))
        self.solution.configure(state='disabled')

        # Copy only the final ANSWER section, never the AI explanation.
        self.style_answer_button = RoundedButton(solhead, 'STYLE [L]', self.edit_answer_style,
                                                PANEL2, PURPLE, TEXT, height=27, radius=10, width=94)
        self.style_answer_button.pack(side='right', padx=(7, 0))
        copy_fill, copy_hover, copy_text = BLUE, CYAN, 'white'
        if self.theme_name == 'yvl':
            copy_fill, copy_hover, copy_text = '#FFFFFF', '#D9D9D9', '#050505'
        elif self.theme_name == 'oreo':
            copy_fill, copy_hover, copy_text = '#3B2923', '#6B5145', '#FFFFFF'
        elif self.theme_name == 'astroworld':
            copy_fill, copy_hover, copy_text = '#D5A93F', '#F4D77A', '#171006'
        elif self.theme_name == 'plan_a':
            copy_fill, copy_hover, copy_text = '#D6A83A', '#F2D06B', '#211704'
        elif self.theme_name == 'purple':
            copy_fill, copy_hover, copy_text = '#7540C5', '#9A68E8', '#FFFFFF'
        self.copy_answer_button = RoundedButton(solhead, 'COPY ANSWER [C]', self.copy_answer,
                                                copy_fill, copy_hover, copy_text, height=35, radius=10, width=174)
        self.copy_answer_button.pack(side='right', padx=(6, 0))

        # Activity footer
        logcard = tk.Frame(right, bg=PANEL2, highlightbackground=border, highlightthickness=1)
        logcard.pack(fill='x', padx=16, pady=(0, 16))
        tk.Label(logcard, text='RECENT ACTIVITY', bg=PANEL2, fg=GREEN,
                 font=('Segoe UI Semibold', 8)).pack(anchor='w', padx=12, pady=(8, 2))
        self.log = tk.Text(logcard, bg=PANEL2, fg=MUTED, relief='flat', wrap='word',
                           font=('Consolas', 8), height=2, padx=3, pady=3)
        self.log.pack(fill='both', expand=True, padx=12, pady=(0, 5))
        self.log.configure(state='disabled')

        if self.theme_name in ARTWORK:
            self._install_glass_panels()
        self.write_log(f'{DISPLAY_VERSION} ready • R Start Chrome • C Copy answer • L Answer style • Y Scan • A Solve • 1-4 Presets • T Theme')

    def _install_glass_panels(self):
        # Tk widgets are opaque: composite the wallpaper into each frame instead.
        try:
            with Image.open(BASE / 'assets' / ARTWORK[self.theme_name]) as source:
                artwork = source.convert('RGB')
        except (OSError, ValueError):
            return
        frames = []
        def collect(widget):
            for child in widget.winfo_children():
                if isinstance(child, tk.Frame):
                    frames.append(child)
                    collect(child)
        collect(self)
        pending = [None]
        def paint():
            pending[0] = None
            if not self.winfo_exists() or not frames or not frames[0].winfo_exists():
                return
            w, h = max(1, self.winfo_width()), max(1, self.winfo_height())
            wall = ImageOps.fit(artwork, (w, h), method=Image.Resampling.LANCZOS)
            tint = '#35030D' if self.theme_name == 'housewife' else '#080808'
            wall = Image.blend(wall, Image.new('RGB', (w, h), tint), 0.40)
            self._glass_wall = wall
            for frame in frames:
                if not frame.winfo_exists() or frame.winfo_width() < 3 or frame.winfo_height() < 3:
                    continue
                x = frame.winfo_rootx() - self.winfo_rootx()
                y = frame.winfo_rooty() - self.winfo_rooty()
                crop = wall.crop((x, y, x + frame.winfo_width(), y + frame.winfo_height()))
                photo = ImageTk.PhotoImage(crop)
                label = getattr(frame, '_glass_label', None)
                if label is None:
                    label = tk.Label(frame, bd=0, highlightthickness=0)
                    frame._glass_label = label
                    label.place(x=0, y=0, relwidth=1, relheight=1)
                    label.lower()
                label.configure(image=photo)
                label._glass_photo = photo
                for child in frame.winfo_children():
                    if child is label or not isinstance(child, (tk.Label, tk.Text, RoundedButton)):
                        continue
                    cx = child.winfo_rootx() - self.winfo_rootx()
                    cy = child.winfo_rooty() - self.winfo_rooty()
                    region = wall.crop((cx, cy, cx + max(1, child.winfo_width()), cy + max(1, child.winfo_height())))
                    rgb = region.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
                    if self.theme_name == 'housewife' and isinstance(child, (tk.Text, tk.Label)):
                        child.configure(bg='#350910', fg='#FFF0F3')
                    else:
                        child.configure(bg='#%02x%02x%02x' % rgb)
                    if isinstance(child, RoundedButton):
                        child._glass_corner = ImageTk.PhotoImage(region)
                        child._draw()
        def schedule(event=None):
            if pending[0] is not None:
                self.after_cancel(pending[0])
            pending[0] = self.after(100, paint)
        for frame in frames:
            frame.bind('<Configure>', schedule, add='+')
        schedule()

    def write_log(self, text):
        self.log.configure(state='normal')
        self.log.insert('end', f'• {text}\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    def _load_answer_style(self, theme_name=None):
        """Load the output style saved specifically for the selected theme."""
        cfg = core.load_config()
        theme_name = theme_name or self.theme_name
        styles = cfg.get('answer_styles', {}) if isinstance(cfg, dict) else {}
        saved = styles.get(theme_name, {}) if isinstance(styles, dict) else {}

        # Migrate the old single-style setting to the currently active theme.
        if not saved and isinstance(cfg, dict):
            legacy = cfg.get('answer_style', {})
            if isinstance(legacy, dict) and legacy:
                saved = dict(legacy)
                styles = dict(styles) if isinstance(styles, dict) else {}
                styles[theme_name] = dict(saved)
                cfg['answer_styles'] = styles
                cfg.pop('answer_style', None)
                core.save_config(cfg)

        palette = self.themes.get(theme_name, self.themes['dark'])
        default_color = palette['TEXT']
        try:
            size = max(8, min(24, int(saved.get('size', 10))))
        except (TypeError, ValueError):
            size = 10
        family = str(saved.get('family', 'Segoe UI'))
        color = str(saved.get('color', default_color))
        if not re.fullmatch(r'#[0-9A-Fa-f]{6}', color):
            color = default_color
        return {'family': family, 'size': size, 'color': color,
                'bold': bool(saved.get('bold', False))}

    def _save_answer_style_for_theme(self):
        """Save the current output style without overwriting other themes."""
        cfg = core.load_config()
        styles = cfg.get('answer_styles', {})
        if not isinstance(styles, dict):
            styles = {}
        styles[self.theme_name] = dict(self.answer_style)
        cfg['answer_styles'] = styles
        cfg.pop('answer_style', None)
        core.save_config(cfg)

    def edit_answer_style(self):
        win = tk.Toplevel(self)
        win.title('YVZTOOLS • Answer Output Style')
        win.geometry('430x410')
        win.resizable(False, False)
        win.configure(bg=BG)
        win.transient(self)
        win.grab_set()

        tk.Label(win, text='ANSWER OUTPUT STYLE', bg=BG, fg=TEXT,
                 font=('Segoe UI Black', 15)).pack(pady=(18, 3))
        tk.Label(win, text=f'Customize the AI output for {self.themes[self.theme_name]["label"]}. Each theme saves its own style.',
                 bg=BG, fg=MUTED, font=('Segoe UI', 9), wraplength=390).pack(pady=(0, 14))
        form = tk.Frame(win, bg=PANEL)
        form.pack(fill='x', padx=20, pady=4)

        family_var = tk.StringVar(value=self.answer_style['family'])
        size_var = tk.IntVar(value=self.answer_style['size'])
        color_var = tk.StringVar(value=self.answer_style['color'])
        bold_var = tk.BooleanVar(value=self.answer_style['bold'])
        preview = tk.Label(form, text='The quick brown fox • x + 2 = 9',
                           bg=PANEL2, fg=color_var.get(),
                           font=(family_var.get(), size_var.get(),
                                 'bold' if bold_var.get() else 'normal'),
                           padx=10, pady=12, wraplength=350)
        preview.pack(fill='x', padx=12, pady=(12, 16))

        tk.Label(form, text='Font family', bg=PANEL, fg=TEXT,
                 font=('Segoe UI Semibold', 9)).pack(anchor='w', padx=14)
        families = sorted(set(tkfont.families(self)))
        if family_var.get() not in families:
            families.insert(0, family_var.get())
        family_box = ttk.Combobox(form, textvariable=family_var, values=families,
                                  state='readonly', font=('Segoe UI', 9))
        family_box.pack(fill='x', padx=12, pady=(4, 12))

        size_row = tk.Frame(form, bg=PANEL)
        size_row.pack(fill='x', padx=12, pady=(0, 10))
        tk.Label(size_row, text='Text size (8–24)', bg=PANEL, fg=TEXT,
                 font=('Segoe UI Semibold', 9)).pack(side='left')
        size_box = tk.Spinbox(size_row, from_=8, to=24, textvariable=size_var,
                              width=5, font=('Segoe UI', 9))
        size_box.pack(side='right')

        color_row = tk.Frame(form, bg=PANEL)
        color_row.pack(fill='x', padx=12, pady=(0, 10))
        tk.Label(color_row, text='Text color', bg=PANEL, fg=TEXT,
                 font=('Segoe UI Semibold', 9)).pack(side='left')
        color_swatch = tk.Label(color_row, text='  '+color_var.get()+'  ',
                                bg=color_var.get(), fg='#FFFFFF',
                                font=('Consolas', 9), padx=6, pady=4)
        color_swatch.pack(side='right')

        tk.Checkbutton(form, text='Bold output text', variable=bold_var,
                       bg=PANEL, fg=TEXT, selectcolor=PANEL2, activebackground=PANEL,
                       activeforeground=TEXT, font=('Segoe UI', 9)).pack(anchor='w', padx=12, pady=(0, 12))

        def update_preview(*_):
            try:
                size = max(8, min(24, int(size_var.get())))
                preview.configure(fg=color_var.get(),
                                  font=(family_var.get(), size, 'bold' if bold_var.get() else 'normal'))
            except (tk.TclError, ValueError):
                pass

        def choose_color():
            chosen = colorchooser.askcolor(color=color_var.get(), parent=win,
                                           title='Choose answer text color')
            if chosen and chosen[1]:
                color_var.set(chosen[1])
                color_swatch.configure(text='  '+chosen[1]+'  ', bg=chosen[1],
                                       fg='#FFFFFF' if sum(chosen[0] or (0, 0, 0)) < 390 else '#111111')
                update_preview()

        color_swatch.bind('<Button-1>', lambda _e: choose_color())
        color_swatch.configure(cursor='hand2')
        family_box.bind('<<ComboboxSelected>>', update_preview)
        size_box.bind('<KeyRelease>', update_preview)
        size_box.bind('<<Increment>>', update_preview)
        size_box.bind('<<Decrement>>', update_preview)
        bold_var.trace_add('write', update_preview)

        def save_style():
            try:
                size = max(8, min(24, int(size_var.get())))
            except (TypeError, ValueError):
                messagebox.showwarning('Invalid text size', 'Choose a text size from 8 to 24.', parent=win)
                return
            color = color_var.get()
            if not re.fullmatch(r'#[0-9A-Fa-f]{6}', color):
                messagebox.showwarning('Invalid color', 'Choose a valid text color.', parent=win)
                return
            self.answer_style = {'family': family_var.get(), 'size': size,
                                 'color': color, 'bold': bold_var.get()}
            self._save_answer_style_for_theme()
            current = self.solution.get('1.0', 'end-1c')
            self.set_text(self.solution, current)
            self.write_log('Answer output style saved.')
            win.destroy()

        actions = tk.Frame(win, bg=BG)
        actions.pack(fill='x', padx=20, pady=12)
        tk.Button(actions, text='RESET', command=lambda: (
            family_var.set('Segoe UI'), size_var.set(10), color_var.set(self.themes[self.theme_name]['TEXT']),
            bold_var.set(False), color_swatch.configure(text='  '+self.themes[self.theme_name]['TEXT']+'  ',
            bg=self.themes[self.theme_name]['TEXT']), update_preview()
        ), bg=PANEL2, fg=TEXT, activebackground=BLUE, relief='flat',
                  padx=16, pady=8).pack(side='left')
        tk.Button(actions, text='SAVE STYLE', command=save_style, bg=BLUE, fg='white',
                  activebackground=CYAN, relief='flat', padx=20, pady=8).pack(side='right')

    def set_text(self, widget, text):
        # Normalize escaped line breaks so Gemini output reads like an answer sheet.
        text = str(text or '').replace('\\r\\n', '\n').replace('\\r', '\n').replace('\\n', '\n')
        widget.configure(state='normal')
        widget.delete('1.0', 'end')
        widget.insert('1.0', text)

        if widget is self.solution:
            palette = self.themes.get(self.theme_name, self.themes['dark'])
            accent, cyan, green = palette['ACCENT'], palette['CYAN'], palette['GREEN']
            panel = palette['PANEL']
            answer_style = self.answer_style
            family, size = answer_style['family'], answer_style['size']
            text_color = answer_style['color']
            weight = 'bold' if answer_style['bold'] else 'normal'
            widget.configure(font=(family, size, weight), fg=text_color)
            widget.tag_configure('section_heading', foreground=accent,
                                 font=('Segoe UI Semibold', size, 'bold'),
                                 spacing1=8, spacing3=3)
            widget.tag_configure('answer_heading', foreground=green,
                                 font=('Segoe UI Black', min(24, size + 2), 'bold'),
                                 background=panel, spacing1=10, spacing3=4)
            widget.tag_configure('final_answer', foreground=text_color,
                                 font=(family, min(24, size + 1), 'bold' if answer_style['bold'] else 'normal'),
                                 background=panel, lmargin1=8, lmargin2=8,
                                 rmargin=8, spacing1=4, spacing3=8)
            widget.tag_configure('equation', foreground=text_color,
                                 font=(family, size, 'bold'),
                                 lmargin1=10, lmargin2=10)

            offset = 0
            answer_start = None
            answer_end = len(text)
            in_answer = False
            for line in text.splitlines(keepends=True):
                stripped = line.strip()
                normalized = re.sub(r'^[#*_\s]+|[#*_\s]+$', '', stripped).strip().rstrip(':').strip().upper()
                is_answer = bool(re.match(r'^(?:FINAL\s+)?ANSWER$', normalized))
                is_heading = bool(re.match(r'^(?:QUESTION|SOLUTION|EXPLANATION|WORKING|STEPS?|STEP\s*\d+)$', normalized))
                if is_answer:
                    widget.tag_add('answer_heading', f'1.0+{offset}c', f'1.0+{offset + len(line.rstrip())}c')
                    answer_start = offset + len(line)
                    in_answer = True
                elif is_heading:
                    widget.tag_add('section_heading', f'1.0+{offset}c', f'1.0+{offset + len(line.rstrip())}c')
                    if in_answer:
                        answer_end = offset
                        in_answer = False
                elif re.search(r'(?:=|≠|≤|≥|→|≈)', stripped):
                    widget.tag_add('equation', f'1.0+{offset}c', f'1.0+{offset + len(line.rstrip())}c')
                offset += len(line)

            if answer_start is not None:
                while answer_start < len(text) and text[answer_start:answer_start + 1] in ('\n', '\r', ' ', '\t'):
                    answer_start += 1
                if answer_end > answer_start:
                    widget.tag_add('final_answer', f'1.0+{answer_start}c', f'1.0+{answer_end}c')

        widget.configure(state='disabled')

    def copy_answer(self):
        """Copy only the final answer section from Gemini's formatted response."""
        try:
            response = self.solution.get('1.0', 'end-1c').strip()
        except tk.TclError:
            return

        # Normalize both real line breaks and literal backslash-n sequences from AI output.
        response = response.replace('\\r\\n', '\n').replace('\\r', '\n').replace('\\n', '\n')
        match = re.search(
            r'(?is)(?:^|\n)\s*(?:[*_]{0,2})\s*(?:FINAL\s+)?ANSWER\s*(?:[*_]{0,2})\s*:\s*(.*?)(?=\n\s*(?:(?:[*_]{0,2})\s*(?:QUESTION|SOLUTION)\s*(?:[*_]{0,2})\s*:|#{1,6}\s)|\Z)',
            response
        )
        if not match or not match.group(1).strip():
            self.write_log('Copy answer skipped • no final ANSWER section found.')
            messagebox.showinfo(
                'Copy Answer',
                'No clearly labelled ANSWER section was found. Generate the solution again, then try C.'
            )
            return

        answer = match.group(1).strip()
        self.clipboard_clear()
        self.clipboard_append(answer)
        self.update_idletasks()
        self.write_log('Final answer copied to clipboard.')
        self.set_solution_status('ANSWER COPIED ✓')
        self.ai_eta.config(text='Copied')

    @staticmethod
    def _version_parts(value):
        parts = [int(v) for v in re.findall(r'\d+', str(value or ''))]
        return tuple((parts + [0, 0, 0])[:3]) if parts else (0, 0, 0)

    def check_update_status(self, force=False):
        """Check the latest release; manual refresh bypasses the 15-minute cache."""
        if self._update_check_running:
            return
        self._update_check_running = True
        try:
            self.refresh_update_button.configure(state='disabled', text='…')
            if force:
                self.update_status_box.configure(
                    text='CHECKING FOR UPDATES…', bg=PANEL2, fg=MUTED,
                    highlightbackground='#263C82'
                )
        except tk.TclError:
            pass

        def read_cached_release():
            cache_path = INSTALL_DIR / 'release_cache.json'
            try:
                cached = json.loads(cache_path.read_text(encoding='utf-8'))
                tag = str(cached.get('tag_name') or '').strip()
                saved_at = int(cached.get('saved_at') or 0)
                if tag and saved_at and time.time() - saved_at < 30 * 24 * 60 * 60:
                    return tag
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                pass
            return None

        def write_cached_release(tag):
            cache_path = INSTALL_DIR / 'release_cache.json'
            try:
                temp_path = cache_path.with_suffix('.tmp')
                temp_path.write_text(json.dumps({'tag_name': tag, 'saved_at': int(time.time())}), encoding='utf-8')
                os.replace(str(temp_path), str(cache_path))
            except (OSError, TypeError):
                pass

        def worker():
            try:
                # Automatic checks use the shared 15-minute cache. A manual
                # refresh always contacts GitHub, even when that cache is fresh.
                cached = read_cached_release()
                cache_path = INSTALL_DIR / 'release_cache.json'
                cache_is_fresh = False
                try:
                    cache_data = json.loads(cache_path.read_text(encoding='utf-8'))
                    cache_is_fresh = bool(cached and time.time() - int(cache_data.get('saved_at') or 0) < 900)
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    pass

                latest = cached if cache_is_fresh and not force else None
                if not latest:
                    req = urllib.request.Request(
                        'https://github.com/ItsYvesss/yvztoolsnet/releases/latest',
                        headers={'User-Agent': 'YVZTools-Version-Check/6.7', 'Accept': 'text/html'}
                    )
                    with urllib.request.urlopen(req, timeout=15) as response:
                        final_url = response.geturl()
                    match = re.search(r'/releases/tag/([^/]+)', final_url)
                    if not match:
                        raise ValueError('GitHub did not return a stable release tag.')
                    latest = urllib.parse.unquote(match.group(1))
                    if not re.fullmatch(r'v?\d+(?:\.\d+){1,2}', latest):
                        raise ValueError('GitHub returned an invalid release version.')
                    if not latest.startswith('v'):
                        latest = 'v' + latest
                    write_cached_release(latest)

                is_outdated = self._version_parts(latest) > self._version_parts(APP_VERSION)
                self.after(0, lambda: self._show_update_status(latest, is_outdated))
            except Exception as exc:
                # On a manual refresh, report the connection problem honestly
                # instead of presenting an old cached result as a fresh check.
                cached = read_cached_release()
                try:
                    if cached and not force:
                        is_outdated = self._version_parts(cached) > self._version_parts(APP_VERSION)
                        self.after(0, lambda: self._show_update_status(cached, is_outdated))
                    else:
                        self.after(0, lambda: self._show_update_check_failed(str(exc)))
                except tk.TclError:
                    pass

        threading.Thread(target=worker, daemon=True).start()

    def _schedule_update_check(self):
        self._update_check_running = False
        try:
            self.refresh_update_button.configure(state='normal', text='↻')
            self.after(10000, self.check_update_status)
        except tk.TclError:
            pass

    def _show_update_status(self, latest, is_outdated):
        try:
            if is_outdated:
                self.update_status_box.configure(
                    text=f'UPDATE AVAILABLE • {latest.upper()}',
                    bg=PANEL2, fg=RED, highlightbackground=RED
                )
                self.update_button.pack(side='left', padx=(6, 0))
            else:
                self.update_status_box.configure(
                    text=f'UP TO DATE ✓ {DISPLAY_VERSION.upper()}',
                    bg=PANEL2, fg=GREEN, highlightbackground=GREEN
                )
                self.update_button.pack_forget()
        except tk.TclError:
            pass
        finally:
            self._schedule_update_check()

    def _show_update_check_failed(self, detail=''):
        try:
            self.update_status_box.configure(
                text='CONNECTION ISSUE • RETRYING', bg=PANEL2, fg=MUTED,
                highlightbackground='#263C82'
            )
            self.update_button.pack_forget()
        except tk.TclError:
            pass
        finally:
            self._schedule_update_check()

    def open_updater(self):
        """Launch the updater, then cleanly exit so the executable can be replaced."""
        updater_exe = INSTALL_DIR / 'YVZUPDATER.exe'
        try:
            if updater_exe.is_file():
                subprocess.Popen([str(updater_exe)], cwd=str(INSTALL_DIR))
                self.write_log('Updater launched • closing YVZNETMATH for a safe update.')
                self.after(350, self._exit_for_update)
            else:
                messagebox.showerror(
                    'Updater Not Found',
                    f'YVZUPDATER.exe was not found in the install folder:\\n{INSTALL_DIR}\\n\\nRun the latest official YVZTOOLS installer to restore the updater.'
                )
                self.write_log('Updater launch failed • YVZUPDATER.exe missing.')
        except OSError as exc:
            messagebox.showerror('Could Not Open Updater', str(exc))

    def _exit_for_update(self):
        """Exit without a second confirmation after the user explicitly chose UPDATE."""
        try:
            self._save_window_geometry()
        except Exception:
            pass
        try:
            self.destroy()
        except tk.TclError:
            pass

    def set_solution_status(self, text):
        try:
            self.solution_status.config(text=text)
        except Exception:
            pass


    def draw_ai_progress(self):
        """Draw the live estimated request progress with a bright moving head."""
        try:
            c = self.ai_progress
            c.delete('all')
            w = max(c.winfo_width(), 100)
            h = max(c.winfo_height(), 7)
            track = self.themes[self.theme_name]['BORDER']
            accent = BLUE if self.theme_name == 'dark' else PURPLE
            c.create_rectangle(0, 1, w, h - 1, fill=track, outline='')
            if self.ai_progress_mode == 'idle':
                return

            fill_w = int(w * max(0, min(100, self.ai_progress_value)) / 100)
            if fill_w > 0:
                c.create_rectangle(0, 1, fill_w, h - 1, fill=accent, outline='')
                # A moving cyan highlight makes the fill feel live rather than static.
                glow_width = min(34, max(10, fill_w))
                head_x = max(0, fill_w - glow_width + (self.ai_progress_phase % 9))
                head_x = min(head_x, max(0, fill_w - 2))
                c.create_rectangle(head_x, 1, min(fill_w, head_x + glow_width), h - 1,
                                   fill=CYAN, outline='')
            if self.ai_progress_mode == 'waiting':
                # Subtle shine moving along the filled section while the API responds.
                shine_x = int((self.ai_progress_phase * 5) % max(1, fill_w + 1))
                if fill_w > 12 and shine_x < fill_w:
                    c.create_rectangle(max(0, shine_x - 2), 1, min(fill_w, shine_x + 3),
                                       h - 1, fill='#E8FCFF', outline='')
        except Exception:
            pass

    def start_ai_progress(self):
        self.ai_progress_mode = 'waiting'
        self.ai_progress_value = 12
        self.ai_progress_phase = 0
        self.set_solution_status('PREPARING GEMINI REQUEST…')
        self.ai_eta.config(text='EST. 12% • Preparing request…')
        self.draw_ai_progress()
        self._tick_ai_progress()

    def _tick_ai_progress(self):
        if self.ai_progress_mode == 'idle':
            self.ai_progress_after = None
            return
        self.ai_progress_phase = (self.ai_progress_phase + 1) % 100
        if self.ai_progress_mode == 'waiting':
            # This is an estimated activity indicator, not byte-level network progress:
            # Gemini does not expose upload/processing percentages for this request.
            self.ai_progress_value = min(92, self.ai_progress_value + 0.55)
            self.ai_eta.config(text=f'EST. {int(self.ai_progress_value)}% • Sending / waiting…')
        self.draw_ai_progress()
        self.ai_progress_after = self.after(24, self._tick_ai_progress)

    def set_ai_stage(self, text, percent=None, eta=''):
        def update():
            is_request_stage = ('SENDING TO GEMINI' in text.upper()
                                or 'WAITING FOR RESPONSE' in eta.upper())
            self.ai_progress_mode = 'waiting' if is_request_stage else 'determinate'
            if percent is not None:
                self.ai_progress_value = percent
            self.set_solution_status(text)
            if is_request_stage:
                self.ai_eta.config(text=f'EST. {int(self.ai_progress_value)}% • Request in progress…')
            else:
                self.ai_eta.config(text=eta or (f'{int(self.ai_progress_value)}%' if percent is not None else ''))
            self.draw_ai_progress()
            if self.ai_progress_after is None and self.ai_progress_mode != 'idle':
                self.ai_progress_after = self.after(24, self._tick_ai_progress)
        self.after(0, update)

    def finish_ai_progress(self):
        def update():
            self.ai_progress_mode = 'determinate'
            self.ai_progress_value = 100
            self.set_solution_status('GEMINI RESPONSE READY')
            self.ai_eta.config(text='100% • Done ✓')
            self.draw_ai_progress()
            self.after(700, self.reset_ai_progress)
        self.after(0, update)

    def fail_ai_progress(self):
        """Stop the animation on request failure and leave a useful status."""
        self.ai_progress_mode = 'determinate'
        self.ai_eta.config(text=f'{int(self.ai_progress_value)}% • Failed')
        self.set_solution_status('REQUEST FAILED')
        self.draw_ai_progress()

    def reset_ai_progress(self):
        self.ai_progress_mode = 'idle'
        self.ai_progress_value = 0
        self.ai_progress_after = None
        self.ai_eta.config(text='')
        self.set_solution_status('WAITING')
        self.draw_ai_progress()

    def refresh_status(self):
        # Never perform the DevTools HTTP check on Tk's UI thread.
        # debug_port_alive() can wait up to ~1.5s when Chrome is closed, which
        # used to make the whole GUI visibly freeze every status interval.
        if not self._status_check_running:
            self._status_check_running = True
            threading.Thread(target=self._status_worker, daemon=True).start()
        self.after(1500, self.refresh_status)

    def _status_worker(self):
        try:
            ok = core.debug_port_alive()
        except Exception:
            ok = False
        def update():
            self.chrome_ok = ok
            self.status_debug.config(
                text=f"Chrome debug: {'CONNECTED :9222' if ok else 'not detected'}",
                fg=GREEN if ok else MUTED
            )
            self.status_scan.config(
                text=f"Last scan: {'ready' if self.last_extracted else 'none'}",
                fg=GREEN if self.last_extracted else MUTED
            )
            self._status_check_running = False
        self.after(0, update)

    def run_bg(self, fn):
        if self.busy:
            return
        self.busy = True
        for b in (self.btn_r, self.btn_y, self.btn_full, self.btn_a): b.state(['disabled'])
        threading.Thread(target=self._bg_wrap, args=(fn,), daemon=True).start()

    def _bg_wrap(self, fn):
        try:
            fn()
        except Exception as e:
            self.after(0, self.fail_ai_progress)
            self.after(0, lambda: self.write_log(f'Error: {e}'))
            self.after(0, lambda: messagebox.showerror('YVZTOOLS Error', str(e)))
        finally:
            self.busy = False
            self.after(0, lambda: [b.state(['!disabled']) for b in (self.btn_r, self.btn_y, self.btn_full, self.btn_a)])

    def start_chrome(self):
        """Open the two-step Scolab launcher: Chrome profile, then platform."""
        win = tk.Toplevel(self)
        win.title('YVZTOOLS • Choose Chrome Profile')
        win.geometry('500x330')
        win.resizable(False, False)
        win.configure(bg=PANEL)
        win.transient(self)
        win.grab_set()

        tk.Label(win, text='CHOOSE CHROME PROFILE', bg=PANEL, fg=TEXT,
                 font=('Segoe UI Semibold', 15)).pack(pady=(24, 5))
        tk.Label(win, text='Choose which Chrome profile should open Scolab.',
                 bg=PANEL, fg=MUTED, font=('Segoe UI', 9)).pack(pady=(0, 18))

        def choose(mode):
            win.destroy()
            self.choose_scolab_platform(mode)

        ttk.Button(win, text='MAIN PROFILE',
                   style='Accent.TButton',
                   command=lambda: choose('main')).pack(fill='x', padx=42, pady=7, ipady=8)
        tk.Label(win, text='Uses the YVZTools Main Chrome profile',
                 bg=PANEL, fg=MUTED, font=('Segoe UI', 8)).pack(pady=(0, 8))
        ttk.Button(win, text='SEPARATE PROFILE',
                   style='Purple.TButton',
                   command=lambda: choose('separate')).pack(fill='x', padx=42, pady=7, ipady=8)
        tk.Label(win, text='Uses a separate Chrome profile just for YVZTools',
                 bg=PANEL, fg=MUTED, font=('Segoe UI', 8)).pack(pady=(0, 8))
        ttk.Button(win, text='CANCEL', style='Soft.TButton',
                   command=win.destroy).pack(fill='x', padx=42, pady=(12, 18))

    def choose_scolab_platform(self, mode):
        """Show Netmath / Net français after the user selects a Chrome profile."""
        win = tk.Toplevel(self)
        win.title('YVZTOOLS • Select Scolab Platform')
        win.geometry('520x350')
        win.resizable(False, False)
        win.configure(bg=PANEL)
        win.transient(self)
        win.grab_set()

        tk.Label(win, text='SELECT A PLATFORM', bg=PANEL, fg=TEXT,
                 font=('Segoe UI Semibold', 15)).pack(pady=(24, 5))
        profile_label = 'Main Profile' if mode == 'main' else 'Separate Profile'
        tk.Label(win, text=f'Chrome profile: {profile_label}',
                 bg=PANEL, fg=MUTED, font=('Segoe UI', 9)).pack(pady=(0, 18))

        platforms = [
            ('NETMATH', 'Mathematics collections',
             'https://app.scolab.com/netmath/fr/bibliotheque/collections', 'Accent.TButton'),
            ('NET FRANÇAIS', 'French collections',
             'https://app.scolab.com/netfrancais/fr/bibliotheque/collections', 'Purple.TButton'),
        ]

        def launch(url, platform_name):
            win.destroy()

            def work():
                if core.debug_port_alive():
                    active_mode = core.load_config().get('active_chrome_profile')
                    if active_mode != mode:
                        self.after(0, lambda: messagebox.showwarning(
                            'Chrome Profile Already Running',
                            'A different or unmanaged YVZTools Chrome profile is already connected on port 9222. '
                            'Close that YVZTools Chrome window completely, then press R and try again.'
                        ))
                        return
                    if not self.open_debug_chrome_tab(url):
                        raise RuntimeError('Chrome is connected, but YVZTools could not open the selected Scolab page.')
                    self.after(0, lambda: self.write_log(
                        f'{platform_name} opened in the connected {profile_label}.'
                    ))
                    return

                if mode == 'main':
                    ok = self.launch_main_setup(url)
                else:
                    ok = self.launch_separate(url)

                if ok:
                    cfg = core.load_config()
                    cfg['active_chrome_profile'] = mode
                    cfg['active_chrome_url'] = url
                    core.save_config(cfg)
                    self.after(0, lambda: self.write_log(
                        f'{platform_name} opened in the {profile_label}.'
                    ))
                else:
                    self.after(0, lambda: messagebox.showwarning(
                        'Chrome Not Connected',
                        f'Chrome did not become available on port 9222. Check that Chrome opened correctly, then try again.'
                    ))
                    self.after(0, lambda: self.write_log(
                        f'{platform_name} could not connect through the {profile_label}.'
                    ))

            self.run_bg(work)

        for name, description, url, style in platforms:
            card = tk.Frame(win, bg=PANEL2, highlightbackground=self.themes[self.theme_name]['BORDER'],
                            highlightthickness=1, padx=14, pady=12)
            card.pack(fill='x', padx=32, pady=7)
            details = tk.Frame(card, bg=PANEL2)
            details.pack(side='left', fill='x', expand=True)
            tk.Label(details, text=name, bg=PANEL2, fg=TEXT,
                     font=('Segoe UI Semibold', 10)).pack(anchor='w')
            tk.Label(details, text=description, bg=PANEL2, fg=MUTED,
                     font=('Segoe UI', 8)).pack(anchor='w', pady=(3, 0))
            ttk.Button(card, text='OPEN', style=style,
                       command=lambda u=url, n=name: launch(u, n)).pack(side='right', padx=(12, 0))

        ttk.Button(win, text='BACK', style='Soft.TButton',
                   command=lambda: (win.destroy(), self.start_chrome())).pack(fill='x', padx=32, pady=(12, 18))

    def open_debug_chrome_tab(self, url):
        """Open a new tab through the already-connected Chrome DevTools endpoint."""
        encoded_url = urllib.parse.quote(url, safe='')
        endpoint = f'http://{core.DEBUG_HOST}:{core.DEBUG_PORT}/json/new?{encoded_url}'
        request = urllib.request.Request(endpoint, method='PUT')
        with urllib.request.urlopen(request, timeout=4) as response:
            return response.status == 200

    def launch_separate(self, url):
        chrome = core.find_chrome_exe()
        if not chrome:
            self.after(0, lambda: messagebox.showerror('Chrome', 'chrome.exe could not be located.'))
            return False
        core.ensure_app_dir()
        os.makedirs(core.CHROME_PROFILE_DIR, exist_ok=True)
        args = [
            chrome,
            f'--remote-debugging-port={core.DEBUG_PORT}',
            f'--user-data-dir={core.CHROME_PROFILE_DIR}',
            '--remote-allow-origins=*',
            '--no-first-run',
            '--no-default-browser-check',
            url,
        ]
        try:
            flags = getattr(subprocess, 'DETACHED_PROCESS', 0x00000008) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0x00000200)
            subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             stdin=subprocess.DEVNULL,
                             creationflags=flags if os.name == 'nt' else 0, close_fds=True)
        except OSError as exc:
            self.after(0, lambda: messagebox.showerror('Chrome Launch Failed', str(exc)))
            return False
        for _ in range(40):
            if core.debug_port_alive():
                return True
            time.sleep(.5)
        return False

    def launch_main_setup(self, url):
        """Launch the configured Main Chrome profile without leaving a console open."""
        chrome = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
        if not os.path.isfile(chrome):
            chrome = core.find_chrome_exe()
        if not chrome or not os.path.isfile(chrome):
            self.after(0, lambda: messagebox.showerror(
                'Chrome Not Found',
                'Could not find Google Chrome at the standard Program Files location or through automatic detection.'
            ))
            return False

        debug_profile = r'C:\ChromeDebugProfile'
        os.makedirs(debug_profile, exist_ok=True)
        args = [
            chrome,
            f'--remote-debugging-port={core.DEBUG_PORT}',
            f'--user-data-dir={debug_profile}',
            url,
        ]
        try:
            flags = getattr(subprocess, 'DETACHED_PROCESS', 0x00000008) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0x00000200)
            subprocess.Popen(
                args,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                creationflags=flags if os.name == 'nt' else 0,
                close_fds=True,
            )
        except OSError as exc:
            self.after(0, lambda: messagebox.showerror('Chrome Launch Failed', str(exc)))
            return False

        for _ in range(40):
            if core.debug_port_alive():
                return True
            time.sleep(.5)
        return False

    def _choose_tab(self, tabs):
        candidates = [t for t in tabs if t.get('type') == 'page' and any(h in ((t.get('url') or '')+' '+(t.get('title') or '')).lower() for h in core.SITE_HINTS)]
        if not candidates: return None
        if len(candidates) == 1: return candidates[0]
        result = {'idx': None}; ev = threading.Event()
        def show():
            win = tk.Toplevel(self); win.title('Choose tab'); win.geometry('720x320'); win.configure(bg=PANEL); win.grab_set()
            tk.Label(win, text='Multiple Netmath / NetFrancais tabs found', bg=PANEL, fg=TEXT, font=('Segoe UI Semibold', 8)).pack(pady=12)
            lb = tk.Listbox(win, bg=PANEL2, fg=TEXT, selectbackground='#34488B', relief='flat', font=('Segoe UI', 8))
            lb.pack(fill='both', expand=True, padx=18, pady=8)
            for t in candidates: lb.insert('end', f"{t.get('title','Untitled')}  —  {t.get('url','')}")
            def ok():
                s = lb.curselection(); result['idx'] = s[0] if s else 0; win.destroy(); ev.set()
            ttk.Button(win, text='Use selected tab', style='Accent.TButton', command=ok).pack(pady=10)
        self.after(0, show); ev.wait()
        return candidates[result['idx'] or 0]

    def scan(self, auto_solve=False):
        """Scan the current question; key 1 also sends it to Gemini for a solution."""
        def work():
            tabs = core.list_tabs()
            if tabs is None:
                raise RuntimeError('Chrome DevTools is not reachable. Press R first.')
            tab = self._choose_tab(tabs)
            if not tab: raise RuntimeError('No Netmath or NetFrancais tab found.')
            ws = tab.get('webSocketDebuggerUrl')
            if not ws: raise RuntimeError('Selected tab has no debugger websocket URL.')
            raw = core.evaluate_in_tab(ws, core.EXTRACTION_JS)
            data = json.loads(raw)
            self.last_extracted, self.last_tab = data, tab
            q = (data.get('questionText') or '(no readable text found)').strip()
            choices = data.get('choices') or []
            if choices:
                q += '\n\nAnswer choices:\n' + '\n'.join(f'{i+1}. {c}' for i, c in enumerate(choices))
            notes = []
            if data.get('hasImage'): notes.append('image')
            if data.get('hasCanvas'): notes.append('canvas')
            if data.get('hasSvgGraph'): notes.append('SVG graph')
            if data.get('geoWidget'): notes.append('interactive widget')
            if data.get('hasIframe'): notes.append('iframe')
            if notes: q += '\n\nVisual content detected: ' + ', '.join(notes) + '.'
            self.after(0, lambda: self.set_text(self.question, q))
            self.after(0, lambda: self.page_label.config(text=f"{data.get('pageTitle','Netmath')}  •  {data.get('pageUrl','')}"[:180], fg=CYAN))
            stamp = time.strftime('%H:%M:%S')
            self.after(0, lambda: self.set_solution_status('QUESTION UPDATED • ' + stamp))
            self.after(0, lambda: self.write_log(f'[{stamp}] LIVE FEED • Question updated.'))
            if auto_solve:
                if not (data.get('questionText') or '').strip() and not (data.get('choices') or []):
                    raise RuntimeError('The scan found no readable question text. Try Y to scan again or check whether the question is an image/interactive widget.')
                self.after(0, lambda: self.write_log('HOTKEY 1 • Scan complete; sending question to Gemini with saved-key + screenshot preset.'))
                self.do_solve('1')
        self.run_bg(work)

    def solve(self):
        if not self.last_extracted:
            messagebox.showinfo('Solve Question', 'Scan a question first with Y.')
            return
        self._preset_dialog()

    def _preset_dialog(self):
        # IMPORTANT: this dialog is created directly on the Tk/UI thread.
        # The old version scheduled it with after() and then blocked the UI
        # thread waiting on an Event, so the window could appear frozen or
        # never appear at all.
        win = tk.Toplevel(self)
        win.title('Solve Question — Gemini')
        win.geometry('560x400')
        win.configure(bg=PANEL)
        win.transient(self)
        win.grab_set()

        tk.Label(win, text='SOLVE QUESTION', bg=PANEL, fg=TEXT,
                 font=('Segoe UI Black', 14)).pack(pady=(22, 3))
        tk.Label(win, text='Choose your API-key and screenshot settings', bg=PANEL, fg=MUTED,
                 font=('Segoe UI', 8)).pack(pady=(0, 16))

        current = bool(os.environ.get('GEMINI_API_KEY') or core.load_config().get('gemini_api_key'))
        current_text = 'Saved API key detected' if current else 'No saved API key — you will be asked for one'
        tk.Label(win, text='API STATUS  •  ' + current_text, bg=PANEL2, fg=GREEN if current else RED,
                 font=('Segoe UI Semibold', 8), padx=12, pady=8).pack(fill='x', padx=30, pady=(0, 12))

        opts = [
            ('1', 'KEEP API KEY', 'TAKE SCREENSHOT', True, True),
            ('2', 'KEEP API KEY', 'NO SCREENSHOT', False, True),
            ('3', 'CHANGE API KEY', 'TAKE SCREENSHOT', True, False),
            ('4', 'CHANGE API KEY', 'NO SCREENSHOT', False, False),
        ]

        selected = {'choice': None}

        def choose(v):
            selected['choice'] = v
            win.destroy()

        for v, api_txt, shot_txt, _, _ in opts:
            frame = tk.Frame(win, bg=PANEL2, highlightbackground='#28366F', highlightthickness=1)
            frame.pack(fill='x', padx=30, pady=5)
            tk.Label(frame, text=f'[{v}]', bg=PANEL2, fg=CYAN,
                     font=('Consolas', 11, 'bold')).pack(side='left', padx=(12, 8), pady=11)
            tk.Label(frame, text=api_txt, bg=PANEL2, fg=TEXT,
                     font=('Segoe UI Semibold', 8)).pack(side='left', pady=11)
            tk.Label(frame, text='•', bg=PANEL2, fg=MUTED,
                     font=('Segoe UI', 8)).pack(side='left', padx=8)
            tk.Label(frame, text=shot_txt, bg=PANEL2, fg=PURPLE if 'SCREENSHOT' in shot_txt else MUTED,
                     font=('Segoe UI Semibold', 8)).pack(side='left', pady=11)
            ttk.Button(frame, text='SELECT', style='Purple.TButton' if v in ('1','3') else 'Accent.TButton',
                       command=lambda vv=v: choose(vv)).pack(side='right', padx=10, pady=6)

        ttk.Button(win, text='CANCEL', style='Soft.TButton', command=win.destroy).pack(fill='x', padx=30, pady=(12, 18))
        self.wait_window(win)

        if selected['choice']:
            self.run_bg(lambda: self.do_solve(selected['choice']))

    def quick_preset(self, preset):
        # 1/2/3/4 now work directly from the main app:
        # 1 = saved key + screenshot, 2 = saved key + no screenshot,
        # 3 = change key + screenshot, 4 = change key + no screenshot.
        if self.busy:
            return
        if not self.last_extracted:
            self.write_log('Scan a question first (Y).')
            self.set_solution_status('SCAN FIRST')
            return
        self.run_bg(lambda: self.do_solve(preset))

    def ask_key(self, old=None):
        # Called on the Tk thread through after(). Use wait_window so the
        # nested Tk event loop stays responsive while the worker waits.
        box = tk.Toplevel(self)
        box.title('Gemini API Key')
        box.geometry('600x250')
        box.configure(bg=PANEL)
        box.transient(self)
        box.grab_set()

        tk.Label(box, text='GEMINI API KEY', bg=PANEL, fg=TEXT,
                 font=('Segoe UI Black', 13)).pack(pady=(22, 5))
        tk.Label(box, text='Paste your Google Gemini API key. It will be saved locally.',
                 bg=PANEL, fg=MUTED, font=('Segoe UI', 8)).pack()

        entry = tk.Entry(box, bg=PANEL2, fg=TEXT, insertbackground=TEXT,
                         relief='flat', font=('Consolas', 9), show='•')
        entry.pack(fill='x', padx=30, pady=18, ipady=8)
        entry.focus_set()

        out = {'v': None}
        def ok(event=None):
            value = entry.get().strip()
            if value:
                out['v'] = value
                box.destroy()

        def cancel(event=None):
            box.destroy()

        ttk.Button(box, text='SAVE & CONTINUE', style='Accent.TButton', command=ok).pack(fill='x', padx=30, pady=4)
        ttk.Button(box, text='CANCEL', style='Soft.TButton', command=cancel).pack(fill='x', padx=30, pady=4)
        box.bind('<Return>', ok)
        box.bind('<Escape>', cancel)
        self.wait_window(box)
        return out['v']

    def do_solve(self, preset):
        cfg = core.load_config()
        key = os.environ.get('GEMINI_API_KEY') or (getattr(cfg, 'get', lambda *a: None)('gemini_api_key'))
        force_new = preset in ('3','4')
        want_ss = preset in ('1','3')
        if force_new or not key:
            ev = threading.Event(); holder={'v':None}
            def ask(): holder['v'] = self.ask_key(key); ev.set()
            self.after(0, ask); ev.wait(); key = holder['v']
            if key:
                cfg['gemini_api_key'] = key; core.save_config(cfg)
        if not key:
            raise RuntimeError('No Gemini API key was provided.')

        self.after(0, self.start_ai_progress)
        self.after(0, lambda: self.write_log('LIVE FEED • Preparing Gemini request.'))
        self.set_ai_stage('PREPARING GEMINI REQUEST…', 22, 'Building prompt…')
        self.after(0, lambda: self.write_log('LIVE FEED • Preparing the latest scanned question for Gemini.'))
        extracted = self.last_extracted
        question_text = (extracted.get('questionText') or '').strip()
        choices = extracted.get('choices') or []
        missing = []
        if extracted.get('hasImage'): missing.append('an image')
        if extracted.get('hasCanvas'): missing.append('a canvas element')
        if extracted.get('hasSvgGraph'): missing.append('an SVG graph/figure')
        if extracted.get('geoWidget'): missing.append('an interactive math widget')
        screenshot = None
        ws = (self.last_tab or {}).get('webSocketDebuggerUrl')
        if want_ss and ws:
            screenshot = core.capture_tab_screenshot_base64(ws)

        caveat = ''
        if missing and not screenshot:
            caveat = f"\\n\\nNOTE: The page also contains {', '.join(missing)} that was not extracted as text. Do not guess if it is required."
        choices_block = '\n\nAnswer choices shown on the page:\n' + '\n'.join(f'- {c}' for c in choices) if choices else ''
        prompt = (
            'You are a tutor helping a student understand a homework/quiz question extracted from a webpage (math or language-arts). '
            'Solve or answer it and explain your reasoning clearly, but be concise - short steps, no filler, no repeated ideas.\\n\\n'
            f'QUESTION TEXT (as extracted from the page):\\n{question_text}{choices_block}{caveat}\\n\\n'
            'Respond using exactly this format:\\nQUESTION:\\n<restate the question clearly, cleaned up>\\n\\n'
            'SOLUTION:\\n<brief step-by-step reasoning - as few steps as needed to justify the answer>\\n\\n'
            'ANSWER:\\n<final answer only>'
        )
        parts = []
        if screenshot:
            parts.append({'inlineData': {'mimeType': 'image/png', 'data': screenshot}})
        parts.append({'text': prompt})
        self.after(0, lambda: self.write_log('SENDING TO GEMINI' + (' • screenshot attached' if screenshot else ' • text only')))
        self.set_ai_stage('SENDING TO GEMINI…', 35, 'Waiting for response…')
        payload = {
            'contents': [{'role': 'user', 'parts': parts}],
            'generationConfig': {'maxOutputTokens': 700}
        }
        # Google documents x-goog-api-key for REST requests. Keep the key out
        # of the URL and provide a useful error if the model/key is rejected.
        resp = core.post_with_retry(
            url=core.GEMINI_API_URL,
            headers={'x-goog-api-key': key, 'Content-Type': 'application/json'},
            json=payload,
            timeout=60
        )
        if resp.status_code != 200:
            try:
                err = resp.json().get('error', {})
                detail = err.get('message') or resp.text[:500]
            except Exception:
                detail = resp.text[:500]
            if resp.status_code == 400:
                detail += '\n\nCheck that your Gemini API key is valid and that the Gemini API is enabled for it.'
            elif resp.status_code == 401 or resp.status_code == 403:
                detail += '\n\nThe API key was rejected. Use a valid Gemini API key.'
            elif resp.status_code == 404:
                detail += '\n\nThe selected Gemini model was not found. The app is configured for the current Flash model.'
            raise RuntimeError(f'Gemini API error ({resp.status_code})\n{detail}')
        try:
            body = resp.json()
        except Exception:
            raise RuntimeError('Gemini returned an invalid JSON response.')
        chunks=[]
        for cand in body.get('candidates', []):
            for part in cand.get('content',{}).get('parts',[]):
                if part.get('text'): chunks.append(part['text'])
        text='\n'.join(chunks).strip()
        if not text:
            block = body.get('promptFeedback', {})
            reason = block.get('blockReason')
            text = f'(Gemini returned no text{": " + reason if reason else ""}.)'
        self.after(0, lambda: self.set_text(self.solution, text))
        self.after(0, lambda: self.write_log('Gemini solution received.'))
        self.finish_ai_progress()

    def on_exit(self):
        if messagebox.askyesno('Exit YVZTOOLS', 'Close the app?'):
            self._save_window_geometry()
            self.destroy()


def _lerp_hex(a, b, t):
    t = max(0.0, min(1.0, t))
    a, b = a.lstrip('#'), b.lstrip('#')
    ca = [int(a[i:i+2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i+2], 16) for i in (0, 2, 4)]
    return '#%02x%02x%02x' % tuple(int(x + (y - x) * t) for x, y in zip(ca, cb))


class YVZSplash(tk.Tk):
    """Cinematic animated startup screen with a layered space scene and eased boot sequence."""
    W, H = 760, 460
    DURATION = 3.65
    PALETTES = {
        'dark':   dict(top='#030614', bot='#0B1233', star='#7FA9FF', ring1='#1B3A8C', ring2='#5B34A0', accent='#4A9BFF', accent2='#9A6BFF', text='#F4F7FF', sub='#61D8FF', muted='#91A1CC', track='#14204D'),
        'rainbow':dict(top='#10091B', bot='#321044', star='#FF405F', ring1='#24C8FF', ring2='#9B59FF', accent='#FF405F', accent2='#FFD43B', text='#FFFFFF', sub='#24C8FF', muted='#D2C2E2', track='#3A214F'),
        'pink':   dict(top='#FFF4F9', bot='#FFDCEB', star='#F05A9D', ring1='#FF8FBE', ring2='#D94F91', accent='#F05A9D', accent2='#FF8FBE', text='#54263C', sub='#D94F91', muted='#A96F89', track='#F3A9C9'),
        'hacker': dict(top='#010302', bot='#04180B', star='#39FF88', ring1='#0B5E31', ring2='#168C48', accent='#19E66B', accent2='#59FF9A', text='#D7FFE4', sub='#59FF9A', muted='#6EA77D', track='#0A2414'),
        'red':    dict(top='#070203', bot='#25080D', star='#FF526A', ring1='#741526', ring2='#9B263E', accent='#F0445E', accent2='#FF7586', text='#FFF1F2', sub='#FF7586', muted='#B9868D', track='#2A0C12'),
        'oreo':   dict(top='#F7F3EE', bot='#D8CEC4', star='#3B2923', ring1='#6B5145', ring2='#9B8172', accent='#3B2923', accent2='#76665D', text='#241B18', sub='#4B352C', muted='#76665D', track='#C8B9AC'),
        'astroworld': dict(top='#080604', bot='#1B1308', star='#F4D77A', ring1='#76521B', ring2='#D5A93F', accent='#D5A93F', accent2='#F4D77A', text='#FFF8E8', sub='#F4D77A', muted='#B9A77F', track='#241A0D'),
        'housewife': dict(top='#170509', bot='#3B0D18', star='#FF7185', ring1='#8F1B30', ring2='#E52E49', accent='#E52E49', accent2='#FF7185', text='#FFF0F2', sub='#FF7185', muted='#D49AA4', track='#42101B'),
        'plan_a': dict(top='#100B03', bot='#241A08', star='#F2D06B', ring1='#8C671D', ring2='#D6A83A', accent='#D6A83A', accent2='#F2D06B', text='#FFF8E7', sub='#F2D06B', muted='#C9B47C', track='#30230B'),
    }
    STAGES = [
        (0.00, 'INITIALIZING CORE SYSTEMS'),
        (0.22, 'LOADING NETMATH ENGINE'),
        (0.48, 'CALIBRATING INTERFACE'),
        (0.73, 'SYNCHRONIZING MODULES'),
        (0.94, 'READY FOR TAKEOFF'),
    ]

    def __init__(self):
        super().__init__()
        import random
        self.overrideredirect(True)
        theme = core.load_config().get('theme', 'dark')
        self.pal = dict(self.PALETTES.get(theme, self.PALETTES['dark']))
        if theme in NEW_ACCENTS:
            a, b = NEW_ACCENTS[theme]
            self.pal.update(accent=a, accent2=b, star=b, sub=b, ring1=a, ring2=b)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f'{self.W}x{self.H}+{(sw - self.W) // 2}+{(sh - self.H) // 2}')
        self.configure(bg=self.pal['top'])
        try:
            self.attributes('-topmost', True)
            self.attributes('-alpha', 0.0)
        except Exception:
            pass
        self.canvas = tk.Canvas(self, width=self.W, height=self.H, bg=self.pal['top'],
                                highlightthickness=0, bd=0)
        self.canvas.pack(fill='both', expand=True)

        c, P = self.canvas, self.pal
        # Rich static background: gradient, soft planetary haze and fine grid accents.
        for i in range(0, self.H, 3):
            c.create_rectangle(0, i, self.W, i + 3, outline='',
                               fill=_lerp_hex(P['top'], P['bot'], i / self.H))
        c.create_oval(205, 18, 555, 368, fill=_lerp_hex(P['top'], P['ring1'], 0.20), outline='')
        c.create_oval(250, 55, 510, 315, fill=_lerp_hex(P['top'], P['ring2'], 0.18), outline='')
        c.create_oval(300, 105, 460, 265, fill=_lerp_hex(P['top'], P['accent'], 0.13), outline='')
        for x in range(36, self.W, 48):
            c.create_line(x, 24, x, self.H - 24, fill=_lerp_hex(P['top'], P['ring1'], 0.16), width=1)
        for y in range(28, self.H, 48):
            c.create_line(24, y, self.W - 24, y, fill=_lerp_hex(P['top'], P['ring1'], 0.13), width=1)
        c.create_rectangle(14, 14, self.W - 14, self.H - 14,
                           outline=_lerp_hex(P['top'], P['ring1'], 0.65), width=1)

        if theme in ARTWORK:
            try:
                with Image.open(BASE / 'assets' / ARTWORK[theme]) as source:
                    art = ImageOps.fit(source.convert('RGB'), (self.W, self.H), method=Image.Resampling.LANCZOS)
                art = Image.blend(art, Image.new('RGB', art.size, '#080808'), 0.48)
                self._theme_splash_photo = ImageTk.PhotoImage(art)
                c.create_image(0, 0, image=self._theme_splash_photo, anchor='nw')
            except (tk.TclError, OSError, ValueError):
                pass

        rnd = random.Random(19)
        self.stars = [[rnd.uniform(24, self.W - 24), rnd.uniform(24, self.H - 24),
                       rnd.choice([1, 1, 1, 2]), rnd.uniform(10, 34),
                       rnd.uniform(0, 6.28), rnd.uniform(0.6, 1.8)] for _ in range(105)]
        self.t0 = time.perf_counter()
        self.last = self.t0
        self.after(16, self.animate)

    def animate(self):
        import math
        now = time.perf_counter()
        el = now - self.t0
        dt = min(0.05, max(0.001, now - self.last))
        self.last = now
        P, c = self.pal, self.canvas
        c.delete('dyn')

        # Smooth fade and a short, subtle ease-out at the end.
        fade_out_start = self.DURATION - 0.42
        alpha = min(1.0, el / 0.55)
        if el > fade_out_start:
            alpha = max(0.0, 1.0 - (el - fade_out_start) / 0.42)
        try:
            self.attributes('-alpha', alpha)
        except Exception:
            pass

        # Deep-space particles with independent drift and twinkle.
        for st in self.stars:
            st[0] -= st[3] * dt
            if st[0] < 22:
                st[0] = self.W - 22
                st[1] = 24 + ((st[1] * 1.37) % (self.H - 48))
            tw = 0.5 + 0.5 * math.sin(el * st[5] + st[4])
            color = _lerp_hex(_lerp_hex(P['top'], P['bot'], st[1] / self.H),
                              P['star'], 0.18 + 0.72 * tw)
            r = st[2] * (0.75 + tw * 0.35)
            c.create_oval(st[0] - r, st[1] - r, st[0] + r, st[1] + r,
                          fill=color, outline='', tags='dyn')
            if st[2] == 2 and tw > 0.86:
                c.create_line(st[0] - 5, st[1], st[0] + 5, st[1],
                              fill=_lerp_hex(P['top'], P['star'], 0.55), tags='dyn')

        # Layered reactor / orbit centerpiece.
        cx, cy = self.W / 2, 174
        pulse = 0.5 + 0.5 * math.sin(el * 2.4)
        c.create_oval(cx - 112, cy - 112, cx + 112, cy + 112,
                      outline=_lerp_hex(P['top'], P['accent'], 0.22 + pulse * 0.12),
                      width=18, tags='dyn')
        c.create_oval(cx - 94, cy - 94, cx + 94, cy + 94,
                      outline=_lerp_hex(P['bot'], P['ring1'], 0.72), width=2, tags='dyn')
        c.create_oval(cx - 75, cy - 75, cx + 75, cy + 75,
                      outline=_lerp_hex(P['bot'], P['ring2'], 0.82), width=2, tags='dyn')
        for rad, col, speed, extent, width in (
            (112, P['accent'], 54, 88, 4),
            (94, P['sub'], -86, 62, 3),
            (75, P['accent2'], 112, 112, 3),
        ):
            angle = (el * speed) % 360
            c.create_arc(cx-rad, cy-rad, cx+rad, cy+rad, start=angle,
                         extent=extent, style='arc', outline=col, width=width, tags='dyn')
            c.create_arc(cx-rad, cy-rad, cx+rad, cy+rad, start=angle+180,
                         extent=extent * 0.42, style='arc',
                         outline=_lerp_hex(P['top'], col, 0.72), width=2, tags='dyn')
            a = math.radians(angle + extent)
            px, py = cx + rad * math.cos(a), cy - rad * math.sin(a)
            c.create_oval(px-4, py-4, px+4, py+4, fill=P['text'], outline=col, width=2, tags='dyn')

        # Core glow and animated Y mark.
        core_r = 39 + pulse * 4
        c.create_oval(cx-core_r-12, cy-core_r-12, cx+core_r+12, cy+core_r+12,
                      fill=_lerp_hex(P['top'], P['accent'], 0.30), outline='', tags='dyn')
        c.create_oval(cx-core_r, cy-core_r, cx+core_r, cy+core_r,
                      fill=_lerp_hex(P['top'], P['ring1'], 0.58),
                      outline=P['accent'], width=2, tags='dyn')
        c.create_text(cx, cy-1, text='Y', fill=P['text'],
                      font=('Segoe UI Black', 42), tags='dyn')
        c.create_text(cx, cy+54, text='YVZTOOLS', fill=P['text'],
                      font=('Segoe UI Black', 25), tags='dyn')
        c.create_text(cx, cy+82, text='NETMATH SPACE', fill=P['sub'],
                      font=('Segoe UI Semibold', 10), tags='dyn')

        # Small telemetry labels make the screen feel like a live boot sequence.
        c.create_text(54, 80, anchor='w', text='SYSTEM BOOT', fill=P['sub'],
                      font=('Segoe UI Semibold', 8), tags='dyn')
        c.create_text(54, 98, anchor='w', text='SECURE SESSION  /  ONLINE', fill=P['muted'],
                      font=('Segoe UI', 7), tags='dyn')
        c.create_text(self.W-54, 80, anchor='e', text='YVZ SPACE NETWORK', fill=P['sub'],
                      font=('Segoe UI Semibold', 8), tags='dyn')
        c.create_text(self.W-54, 98, anchor='e', text='BUILD ' + DISPLAY_VERSION.upper(),
                      fill=P['muted'], font=('Segoe UI', 7), tags='dyn')

        # Cubic ease-out progress with a moving light sweep and bright leading edge.
        run = max(0.0, min(1.0, el / (self.DURATION - 0.42)))
        prog = 1 - (1 - run) ** 3
        x0, x1, y = 112, self.W - 112, 374
        c.create_line(x0, y, x1, y, width=10, capstyle='round',
                      fill=P['track'], tags='dyn')
        if prog > 0.005:
            xe = x0 + (x1 - x0) * prog
            c.create_line(x0, y, xe, y, width=18, capstyle='round',
                          fill=_lerp_hex(P['track'], P['accent'], 0.36), tags='dyn')
            c.create_line(x0, y, xe, y, width=8, capstyle='round',
                          fill=P['accent'], tags='dyn')
            glow = 8 + pulse * 3
            c.create_oval(xe-glow, y-glow, xe+glow, y+glow,
                          fill=P['text'], outline=P['sub'], width=2, tags='dyn')
            shine = x0 + ((el * 210) % max(1, (x1 - x0)))
            if shine < xe - 10:
                c.create_line(max(x0, shine-18), y, min(xe, shine+18), y,
                              fill=_lerp_hex(P['accent'], P['text'], 0.55),
                              width=2, capstyle='round', tags='dyn')

        stage = [label for threshold, label in self.STAGES if prog >= threshold][-1]
        c.create_text(x0, y+26, anchor='w', text=stage,
                      fill=P['muted'], font=('Segoe UI Semibold', 8), tags='dyn')
        c.create_text(x1, y+26, anchor='e', text=f'{int(prog * 100):02d}%',
                      fill=P['sub'], font=('Segoe UI Semibold', 10), tags='dyn')
        c.create_text(self.W/2, self.H-22, text='POWERED BY YVZTOOLS  •  INITIALIZING YOUR WORKSPACE',
                      fill=_lerp_hex(P['muted'], P['text'], 0.18),
                      font=('Segoe UI', 7), tags='dyn')

        if el < self.DURATION:
            self.after(16, self.animate)
        else:
            self.destroy()

def launch_app():
    """Start directly in YVZTools using the user's previously saved theme."""
    # Give Windows a stable application identity so the taskbar uses the
    # embedded YVZTools icon instead of the generic Python/PyInstaller icon.
    if sys.platform == 'win32':
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                'YVZTools.NetMath.Space'
            )
        except (AttributeError, OSError):
            pass
    splash = YVZSplash()
    splash.mainloop()
    app = App()
    app.mainloop()

if __name__ == '__main__':
    try:
        launch_app()
    except Exception:
        traceback.print_exc()
        raise
