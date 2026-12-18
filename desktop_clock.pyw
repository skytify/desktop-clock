import tkinter as tk
from tkinter import colorchooser
import time
import ctypes
import json
import os
import sys
import colorsys
import locale
import subprocess

try:
    locale.setlocale(locale.LC_TIME, "")
except Exception:
    pass

user32 = ctypes.windll.user32
HWND_BOTTOM = 1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010

def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def get_config_path():
    return os.path.join(get_base_dir(), "config.json")

CONFIG_FILE = get_config_path()

DEFAULT_SETTINGS = {
    "x": 1600,
    "y": 800,
    "font_family": "Consolas",
    "font_size": 40,
    "font_color": "#FFFFFF",
    "date_color": "#AAAAAA",
    "show_seconds": True,
    "autostart": False
}
settings = DEFAULT_SETTINGS.copy()

def load_settings():
    global settings
    if not os.path.exists(CONFIG_FILE):
        save_settings()
        return
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            for key in settings.keys():
                if key in data:
                    settings[key] = data[key]
    except Exception as e:
        print("Ошибка загрузки:", e)
        save_settings()

def save_settings():
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Ошибка сохранения:", e)

def get_startup_folder():
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")

def get_shortcut_path():
    return os.path.join(get_startup_folder(), "DesktopClock.lnk")

def get_target_for_autostart():
    if getattr(sys, "frozen", False):
        return sys.executable
    else:
        python_exe = sys.executable
        pythonw = os.path.join(os.path.dirname(python_exe), "pythonw.exe")
        if os.path.exists(pythonw):
            return pythonw
        return python_exe

def get_arguments_for_autostart():
    if getattr(sys, "frozen", False):
        return ""
    return f'"{os.path.abspath(__file__)}"'

def set_autostart(enabled):
    startup = get_startup_folder()
    shortcut = get_shortcut_path()

    if enabled:
        try:
            target = get_target_for_autostart()
            args = get_arguments_for_autostart()
            ps_script = (
                f'$WshShell = New-Object -ComObject WScript.Shell; '
                f'$Shortcut = $WshShell.CreateShortcut("{shortcut}"); '
                f'$Shortcut.TargetPath = "{target}"; '
                f'$Shortcut.Arguments = \'{args}\'; '
                f'$Shortcut.WorkingDirectory = "{get_base_dir()}"; '
                f'$Shortcut.Save()'
            )
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_script],
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            return True
        except Exception as e:
            print("Ошибка создания автозапуска:", e)
            return False
    else:
        try:
            if os.path.exists(shortcut):
                os.remove(shortcut)
            return True
        except Exception as e:
            print("Ошибка удаления автозапуска:", e)
            return False

def is_autostart_enabled():
    return os.path.exists(get_shortcut_path())

root = tk.Tk()
root.withdraw()
root.overrideredirect(True)

transparent_color = "#010101"
root.config(bg=transparent_color)
root.attributes("-transparentcolor", transparent_color)

load_settings()

frame = tk.Frame(root, bg=transparent_color, padx=25, pady=20)
frame.pack(expand=True, fill="both")

time_label = tk.Label(frame, bg=transparent_color)
time_label.pack()

date_label = tk.Label(frame, bg=transparent_color)
date_label.pack()

def get_time_string():
    if settings.get("show_seconds", True):
        return time.strftime("%H:%M:%S")
    return time.strftime("%H:%M")

def get_date_string():
    return time.strftime("%A, %B %d").capitalize()

def apply_settings():
    time_font = (settings["font_family"], settings["font_size"], "bold")
    date_font = (settings["font_family"], max(10, settings["font_size"] // 3))
    
    time_label.config(font=time_font, fg=settings["font_color"])
    date_label.config(font=date_font, fg=settings["date_color"])
    
    time_label.config(text=get_time_string())
    date_label.config(text=get_date_string())
    
    root.update_idletasks()
    req_width = frame.winfo_reqwidth()
    req_height = frame.winfo_reqheight()
    
    current_x = root.winfo_x()
    current_y = root.winfo_y()
    
    root.geometry(f"{req_width}x{req_height}+{current_x}+{current_y}")

def update_time():
    time_label.config(text=get_time_string())
    date_label.config(text=get_date_string())
    root.after(1000, update_time)

is_dragging = False
offset_x = 0
offset_y = 0

def start_move(event):
    global offset_x, offset_y, is_dragging
    is_dragging = True
    offset_x = event.x
    offset_y = event.y

def do_move(event):
    if is_dragging:
        x = root.winfo_x() + event.x - offset_x
        y = root.winfo_y() + event.y - offset_y
        root.geometry(f"+{x}+{y}")

def stop_move(event):
    global is_dragging
    is_dragging = False
    settings["x"] = root.winfo_x()
    settings["y"] = root.winfo_y()
    save_settings()
    root.after(100, send_to_bottom)

def send_to_bottom():
    if not is_dragging:
        hwnd = user32.GetParent(root.winfo_id())
        user32.SetWindowPos(hwnd, HWND_BOTTOM, 0, 0, 0, 0, 
                            SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE)
    root.after(1500, send_to_bottom)

def show_menu(event):
    menu.tk_popup(event.x_root, event.y_root)

def close_app():
    root.destroy()

def reset_settings():
    global settings
    settings = DEFAULT_SETTINGS.copy()
    save_settings()
    set_autostart(settings["autostart"])
    root.deiconify()
    apply_settings()
    root.geometry(f"+{settings['x']}+{settings['y']}")
    root.after(100, send_to_bottom)

menu = tk.Menu(root, tearoff=0)
menu.add_command(label="Настройки", command=lambda: open_settings(root))
menu.add_command(label="Сбросить настройки", command=reset_settings)
menu.add_separator()
menu.add_command(label="Закрыть часы", command=close_app)

for widget in (time_label, date_label, frame, root):
    widget.bind("<ButtonPress-1>", start_move)
    widget.bind("<B1-Motion>", do_move)
    widget.bind("<ButtonRelease-1>", stop_move)
    widget.bind("<Button-3>", show_menu)

def open_settings(main_root=None):
    settings_win = tk.Toplevel()
    settings_win.title("Настройки часов")
    settings_win.geometry("400x720")
    settings_win.attributes("-topmost", True)
    settings_win.resizable(False, False)
    
    settings_win.configure(bg="#0a1128")
    
    canvas = tk.Canvas(settings_win, width=400, height=720, highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    
    hue_offset = 0
    
    def draw_gradient():
        nonlocal hue_offset
        canvas.delete("gradient")
        
        for i in range(720):
            lightness = 0.15 + (i / 720) * 0.35 + (hue_offset % 0.1)
            r, g, b = colorsys.hls_to_rgb(0.6, lightness, 1.0) 
            color = f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"
            canvas.create_line(0, i, 400, i, fill=color, tags="gradient")
            
        hue_offset += 0.003
        settings_win.after(40, draw_gradient)

    draw_gradient()

    lbl_font = ("Segoe UI", 11, "bold")
    txt_color = "white"

    temp_family = tk.StringVar(value=settings["font_family"])
    temp_size = tk.IntVar(value=settings["font_size"])
    temp_color = tk.StringVar(value=settings["font_color"])
    temp_date_color = tk.StringVar(value=settings["date_color"])
    temp_show_seconds = tk.BooleanVar(value=settings.get("show_seconds", True))
    temp_autostart = tk.BooleanVar(value=is_autostart_enabled())

    lbl_font_txt = tk.Label(settings_win, text="Шрифт:", font=lbl_font, bg="#0d1b3e", fg=txt_color)
    canvas.create_window(200, 50, window=lbl_font_txt)
    
    safe_fonts = [
        "Arial", "Consolas", "Courier New", "Segoe UI", "Tahoma", 
        "Times New Roman", "Verdana", "Impact", "Comic Sans MS", 
        "Microsoft YaHei", "Trebuchet MS", "Georgia", "Palatino Linotype", "Lucida Console"
    ]
    
    if settings["font_family"] not in safe_fonts:
        safe_fonts.insert(0, settings["font_family"])
        
    font_menu = tk.OptionMenu(settings_win, temp_family, *safe_fonts)
    font_menu.config(width=20, bg="#1a2a4c", fg="white", highlightthickness=0, relief="flat")
    canvas.create_window(200, 90, window=font_menu)

    lbl_size_txt = tk.Label(settings_win, text="Размер шрифта:", font=lbl_font, bg="#0d1b3e", fg=txt_color)
    canvas.create_window(200, 140, window=lbl_size_txt)
    
    size_spinbox = tk.Spinbox(settings_win, from_=10, to=200, textvariable=temp_size, width=20, 
                              bg="#1a2a4c", fg="white", buttonbackground="#2a3a5c", relief="flat", insertbackground="white")
    canvas.create_window(200, 180, window=size_spinbox, height=30)

    def pick_color():
        color = colorchooser.askcolor(title="Цвет цифр", color=temp_color.get())[1]
        if color:
            temp_color.set(color)
            color_btn.config(bg=color)

    lbl_c1 = tk.Label(settings_win, text="Цвет цифр:", font=lbl_font, bg="#0d1b3e", fg=txt_color)
    canvas.create_window(200, 230, window=lbl_c1)
    
    color_btn = tk.Button(settings_win, text="Выбрать цвет", bg=temp_color.get(), width=20, relief="flat", command=pick_color, cursor="hand2")
    canvas.create_window(200, 270, window=color_btn, height=30)

    def pick_date_color():
        color = colorchooser.askcolor(title="Цвет даты", color=temp_date_color.get())[1]
        if color:
            temp_date_color.set(color)
            date_color_btn.config(bg=color)

    lbl_c2 = tk.Label(settings_win, text="Цвет даты:", font=lbl_font, bg="#0d1b3e", fg=txt_color)
    canvas.create_window(200, 320, window=lbl_c2)
    
    date_color_btn = tk.Button(settings_win, text="Выбрать цвет", bg=temp_date_color.get(), width=20, relief="flat", command=pick_date_color, cursor="hand2")
    canvas.create_window(200, 360, window=date_color_btn, height=30)

    sec_check = tk.Checkbutton(
        settings_win,
        text="Показывать секунды",
        variable=temp_show_seconds,
        bg="#0d1b3e",
        fg="white",
        selectcolor="#1a2a4c",
        activebackground="#0d1b3e",
        activeforeground="white",
        font=("Segoe UI", 10),
        highlightthickness=0
    )
    canvas.create_window(200, 400, window=sec_check)

    autostart_check = tk.Checkbutton(
        settings_win,
        text="Автозапуск с Windows",
        variable=temp_autostart,
        bg="#0d1b3e",
        fg="white",
        selectcolor="#1a2a4c",
        activebackground="#0d1b3e",
        activeforeground="white",
        font=("Segoe UI", 10),
        highlightthickness=0
    )
    canvas.create_window(200, 435, window=autostart_check)

    def apply_and_close():
        settings["font_family"] = temp_family.get()
        settings["font_size"] = temp_size.get()
        settings["font_color"] = temp_color.get()
        settings["date_color"] = temp_date_color.get()
        settings["show_seconds"] = temp_show_seconds.get()
        settings["autostart"] = temp_autostart.get()
        
        set_autostart(settings["autostart"])
        
        save_settings()
        apply_settings()
        settings_win.destroy()
        
        if not root.winfo_viewable():
            root.deiconify()
            root.geometry(f"+{settings['x']}+{settings['y']}")
            update_time()
            root.after(100, send_to_bottom)

    def cancel():
        settings_win.destroy()
        if not root.winfo_viewable():
            root.deiconify()
            root.geometry(f"+{settings['x']}+{settings['y']}")
            update_time()
            root.after(100, send_to_bottom)

    def reset_from_settings():
        global settings
        settings = DEFAULT_SETTINGS.copy()
        save_settings()
        set_autostart(settings["autostart"])
        apply_settings()
        root.geometry(f"+{settings['x']}+{settings['y']}")
        settings_win.destroy()
        if not root.winfo_viewable():
            root.deiconify()
            update_time()
        root.after(100, send_to_bottom)

    btn_save = tk.Button(settings_win, text="Сохранить и запустить", command=apply_and_close, 
                         bg="#2b5cff", fg="white", font=("Segoe UI", 10, "bold"), 
                         relief="flat", cursor="hand2", activebackground="#4a7cff")
    canvas.create_window(200, 510, window=btn_save, width=220, height=40)

    btn_reset = tk.Button(settings_win, text="Сбросить настройки", command=reset_from_settings, 
                          bg="#8a2be2", fg="white", font=("Segoe UI", 10, "bold"), 
                          relief="flat", cursor="hand2", activebackground="#a04cff")
    canvas.create_window(200, 570, window=btn_reset, width=220, height=40)

    btn_cancel = tk.Button(settings_win, text="Отмена", command=cancel, 
                           bg="#1a2a4c", fg="white", font=("Segoe UI", 10), 
                           relief="flat", cursor="hand2", activebackground="#2a3a5c")
    canvas.create_window(200, 630, window=btn_cancel, width=220, height=40)

def start_app():
    root.deiconify()
    root.geometry(f"+{settings['x']}+{settings['y']}")
    update_time()
    apply_settings()
    root.geometry(f"+{settings['x']}+{settings['y']}")
    if not root.winfo_viewable():
        open_settings()
    root.after(100, send_to_bottom)

root.after(100, start_app)
root.mainloop()