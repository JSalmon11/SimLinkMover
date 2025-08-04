import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import threading
import queue
import platform

from .logic import move_and_link_worker, link_only_worker
from .i18n_manager import i18n
from .settings import save_settings
import sys # Added import for sys

class App:
    def __init__(self, root, settings):
        self.root = root
        self.settings = settings
        self.root.title(i18n.get_string("app_title"))
        self.root.geometry("650x350") # Increased height for menus
        self.root.resizable(False, False)
        # Set application icon
        try:
            # Determine the correct path for the icon when running from PyInstaller
            if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
                icon_path = os.path.join(sys._MEIPASS, 'assets', 'IconoApp.png')
            else:
                icon_path = "assets/IconoApp.png"
            self.root.iconphoto(True, tk.PhotoImage(file=icon_path))
        except tk.TclError:
            print("Warning: Could not load application icon. Ensure 'assets/IconoApp.png' exists and is a valid PNG.")

        # Always center window on startup
        self.center_window()

        self.source_path = tk.StringVar()
        self.dest_path = tk.StringVar()
        self.worker_queue = queue.Queue()

        # --- Menu Bar ---
        self.menubar = tk.Menu(self.root)
        self.root.config(menu=self.menubar)

        # Language Menu
        self.language_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label=i18n.get_string("language_menu"), menu=self.language_menu)
        for lang_code in i18n.get_available_languages():
            self.language_menu.add_command(label=lang_code.upper(), command=lambda lc=lang_code: self.set_language(lc))

        # Theme Menu
        self.theme_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label=i18n.get_string("theme_menu"), menu=self.theme_menu)
        self.theme_menu.add_command(label=i18n.get_string("theme_light"), command=lambda: self.set_theme("light"))
        self.theme_menu.add_command(label=i18n.get_string("theme_dark"), command=lambda: self.set_theme("dark"))
        self.theme_menu.add_command(label=i18n.get_string("theme_system"), command=lambda: self.set_theme("system"))

        # Settings Menu
        self.settings_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label=i18n.get_string("settings_menu"), menu=self.settings_menu)

        # Monitor Selection Submenu
        self.monitor_menu = tk.Menu(self.settings_menu, tearoff=0)
        self.settings_menu.add_cascade(label=i18n.get_string("monitor_menu"), menu=self.monitor_menu)
        self.preferred_monitor_var = tk.StringVar()
        self.populate_monitor_menu()

        main_frame = tk.Frame(root, padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Path Widgets ---
        self.source_label = ttk.Label(main_frame, text=i18n.get_string("source_label"))
        self.source_label.pack(anchor=tk.W)
        source_frame = ttk.Frame(main_frame)
        source_frame.pack(fill=tk.X, pady=(2, 10))
        self.source_entry = ttk.Entry(source_frame, textvariable=self.source_path, width=80)
        self.source_entry.pack(side=tk.LEFT, expand=True, fill=tk.X)
        self.source_button = ttk.Button(source_frame, text=i18n.get_string("browse_button"), command=self.select_source)
        self.source_button.pack(side=tk.RIGHT, padx=(5, 0))

        self.dest_label = ttk.Label(main_frame, text=i18n.get_string("dest_label"))
        self.dest_label.pack(anchor=tk.W)
        dest_frame = ttk.Frame(main_frame)
        dest_frame.pack(fill=tk.X, pady=(2, 10))
        self.dest_entry = ttk.Entry(dest_frame, textvariable=self.dest_path, width=80)
        self.dest_entry.pack(side=tk.LEFT, expand=True, fill=tk.X)
        self.dest_button = ttk.Button(dest_frame, text=i18n.get_string("browse_button"), command=self.select_dest)
        self.dest_button.pack(side=tk.RIGHT, padx=(5, 0))

        # --- Contextual Help Panel ---
        help_frame = ttk.Frame(main_frame, height=50)
        help_frame.pack(fill=tk.X, pady=(15, 10), ipady=5)
        help_frame.pack_propagate(False)
        self.help_var = tk.StringVar()
        self.help_var.set(i18n.get_string("help_default"))
        self.help_label = ttk.Label(help_frame, textvariable=self.help_var, wraplength=600, justify=tk.LEFT, anchor='nw')
        self.help_label.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        # --- Action Buttons ---
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(pady=10)
        self.action_button = ttk.Button(action_frame, text=i18n.get_string("move_link_button"), command=self.start_move_thread)
        self.action_button.pack(side=tk.LEFT, padx=10)
        self.link_only_button = ttk.Button(action_frame, text=i18n.get_string("create_link_only_button"), command=self.start_link_only_thread)
        self.link_only_button.pack(side=tk.LEFT, padx=10)

        # --- Help Event Bindings ---
        self.action_button.bind("<Enter>", lambda event: self.show_move_help())
        self.action_button.bind("<Leave>", lambda event: self.hide_help())
        self.link_only_button.bind("<Enter>", lambda event: self.show_link_help())
        self.link_only_button.bind("<Leave>", lambda event: self.hide_help())

        # --- Status Bar ---
        self.status_var = tk.StringVar()
        self.status_var.set(i18n.get_string("status_ready"))
        ttk.Label(root, textvariable=self.status_var, anchor=tk.W).pack(side=tk.BOTTOM, fill=tk.X)
        
        # Apply initial theme
        self.apply_theme(self.settings.get("theme"))

        # Bind <Map> event to center window after it's displayed
        self.root.bind("<Map>", self.center_window_on_map)

        self.root.after(100, self.process_queue)

    def center_window_on_map(self, event=None):
        # Always center the window
        self.center_window(self.settings.get("preferred_monitor", 0)) # Default to primary monitor
        # Unbind after first map to prevent re-centering on subsequent maps (e.g., minimize/restore)
        self.root.unbind("<Map>")

    def center_window(self, monitor_index=0):
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()

        monitors = self.get_monitor_info()
        if monitors and monitor_index < len(monitors):
            monitor = monitors[monitor_index]
            monitor_x = monitor['x']
            monitor_y = monitor['y']
            monitor_width = monitor['width']
            monitor_height = monitor['height']
        else:
            # Fallback to primary screen if monitor_index is out of bounds or no monitors found
            monitor_x = self.root.winfo_screenx()
            monitor_y = self.root.winfo_screeny()
            monitor_width = self.root.winfo_screenwidth()
            monitor_height = self.root.winfo_screenheight()

        x = monitor_x + (monitor_width // 2) - (width // 2)
        y = monitor_y + (monitor_height // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def get_monitor_info(self):
        monitors = []
        if platform.system() == "Windows":
            try:
                import win32api
                import win32con
                # Get all monitor info
                for i, monitor_handle in enumerate(win32api.EnumDisplayMonitors()):
                    info = win32api.GetMonitorInfo(monitor_handle[0])
                    monitors.append({
                        'x': info['Monitor'][0],
                        'y': info['Monitor'][1],
                        'width': info['Monitor'][2] - info['Monitor'][0],
                        'height': info['Monitor'][3] - info['Monitor'][1],
                        'is_primary': (info['Flags'] & win32con.MONITORINFOF_PRIMARY) != 0
                    })
            except ImportError:
                print("Warning: pywin32 not installed. Multi-monitor support disabled.")
            except Exception as e:
                print(f"Error getting monitor info: {e}")
        
        # Fallback to Tkinter's primary screen info if win32api is not available or not Windows
        if not monitors:
            monitors.append({
                'x': self.root.winfo_screenx(),
                'y': self.root.winfo_screeny(),
                'width': self.root.winfo_screenwidth(),
                'height': self.root.winfo_screenheight(),
                'is_primary': True
            })
        return monitors

    def populate_monitor_menu(self):
        self.monitor_menu.delete(0, tk.END) # Clear existing items
        monitors = self.get_monitor_info()
        if not monitors:
            self.monitor_menu.add_command(label="No monitors found", state=tk.DISABLED)
            return

        # Add "Auto" option (primary monitor)
        self.monitor_menu.add_radiobutton(
            label="Auto (Primary)",
            variable=self.preferred_monitor_var,
            value="-1", # Use -1 to indicate auto/primary
            command=lambda: self.set_preferred_monitor(-1)
        )

        for i, monitor in enumerate(monitors):
            label = f"Monitor {i+1}"
            if monitor['is_primary']:
                label += " (Primary)"
            label += f" ({monitor['width']}x{monitor['height']})"
            self.monitor_menu.add_radiobutton(
                label=label,
                variable=self.preferred_monitor_var,
                value=str(i),
                command=lambda idx=i: self.set_preferred_monitor(idx)
            )
        
        # Set initial selection based on settings
        current_monitor_index = self.settings.get("preferred_monitor", 0)
        if current_monitor_index == -1:
            self.preferred_monitor_var.set("-1")
        elif current_monitor_index < len(monitors):
            self.preferred_monitor_var.set(str(current_monitor_index))
        else:
            self.preferred_monitor_var.set("0") # Default to first monitor if saved index is invalid

    def set_preferred_monitor(self, monitor_index):
        self.settings["preferred_monitor"] = monitor_index
        save_settings(self.settings)
        self.center_window(monitor_index) # Re-center immediately

    def show_move_help(self):
        self.help_var.set(i18n.get_string("help_move"))

    def show_link_help(self):
        self.help_var.set(i18n.get_string("help_link_only"))

    def hide_help(self):
        self.help_var.set(i18n.get_string("help_default"))

    def set_language(self, lang_code):
        i18n.set_language(lang_code)
        self.settings["language"] = lang_code
        save_settings(self.settings)
        self.refresh_ui_texts()

    def set_theme(self, theme_name):
        self.settings["theme"] = theme_name
        save_settings(self.settings)
        self.apply_theme(theme_name)

    def get_system_theme(self):
        if platform.system() == "Windows":
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
                value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                return "light" if value == 1 else "dark"
            except Exception:
                pass
        return "light" # Default to light if detection fails

    def apply_theme(self, theme_name):
        if theme_name == "system":
            actual_theme = self.get_system_theme()
            # Use native theme for system, or a sensible default if not available
            if platform.system() == "Windows":
                style = ttk.Style()
                style.theme_use('xpnative') # Or 'winnative'
            else:
                style = ttk.Style()
                style.theme_use('default') # Or 'clam', 'alt'
        else:
            actual_theme = theme_name

        if actual_theme == "dark":
            self.root.tk_setPalette(background='#2e2e2e', foreground='#ffffff', 
                                    activeBackground='#4a4a4a', activeForeground='#ffffff',
                                    highlightBackground='#2e2e2e', highlightForeground='#ffffff')
            # Configure ttk styles for dark mode
            style = ttk.Style()
            style.theme_use('clam') # A theme that's easier to customize
            style.configure('.', background='#2e2e2e', foreground='#ffffff')
            style.map('TButton', background=[('active', '#4a4a4a')])
            style.configure('TLabel', background='#2e2e2e', foreground='#ffffff')
            style.configure('TEntry', fieldbackground='#4a4a4a', foreground='#ffffff', insertbackground='#ffffff')
            style.configure('TFrame', background='#2e2e2e')
            style.configure('TMenu', background='#2e2e2e', foreground='#ffffff')
            style.map('TMenu', background=[('active', '#4a4a4a')])
            self.help_label.config(foreground='#ffffff') # Explicitly set for help_label

        else: # Light theme
            self.root.tk_setPalette(background='#f0f0f0', foreground='#000000', 
                                    activeBackground='#ececec', activeForeground='#000000',
                                    highlightBackground='#f0f0f0', highlightForeground='#000000')
            # Reset ttk styles to default light theme
            style = ttk.Style()
            style.theme_use('clam') # Or 'alt', 'default', etc.
            style.configure('.', background='#f0f0f0', foreground='#000000')
            style.map('TButton', background=[('active', '#ececec')])
            style.configure('TLabel', background='#f0f0f0', foreground='#000000')
            style.configure('TEntry', fieldbackground='#ffffff', foreground='#000000', insertbackground='#000000')
            style.configure('TFrame', background='#f0f0f0')
            style.configure('TMenu', background='#f0f0f0', foreground='#000000')
            style.map('TMenu', background=[('active', '#ececec')])
            self.help_label.config(foreground='#333333') # Explicitly set for help_label

    def refresh_ui_texts(self):
        self.root.title(i18n.get_string("app_title"))
        self.menubar.entryconfig(1, label=i18n.get_string("language_menu"))
        self.menubar.entryconfig(2, label=i18n.get_string("theme_menu"))
        self.menubar.entryconfig(3, label=i18n.get_string("settings_menu")) # Update settings menu label
        self.theme_menu.entryconfig(0, label=i18n.get_string("theme_light"))
        self.theme_menu.entryconfig(1, label=i18n.get_string("theme_dark"))
        self.theme_menu.entryconfig(2, label=i18n.get_string("theme_system"))
        
        # Update labels and buttons
        self.source_label.config(text=i18n.get_string("source_label"))
        self.dest_label.config(text=i18n.get_string("dest_label"))
        self.source_button.config(text=i18n.get_string("browse_button"))
        self.dest_button.config(text=i18n.get_string("browse_button"))

        self.action_button.config(text=i18n.get_string("move_link_button"))
        self.link_only_button.config(text=i18n.get_string("create_link_only_button"))
        self.status_var.set(i18n.get_string("status_ready"))
        self.help_var.set(i18n.get_string("help_default"))

        # Re-populate monitor menu to update labels
        self.populate_monitor_menu()

    def process_queue(self):
        try:
            message = self.worker_queue.get_nowait()
            if 'done' in message:
                self.enable_ui()
                self.status_var.set(i18n.get_string("status_ready"))
                if message.get('error'):
                    messagebox.showerror(i18n.get_string("error_title"), message['error'])
                else:
                    messagebox.showinfo(i18n.get_string("success_title"), message['message'])
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.process_queue)

    def select_source(self):
        path = filedialog.askdirectory(title=i18n.get_string("browse_button"))
        if path:
            self.source_path.set(path)

    def select_dest(self):
        path = filedialog.askdirectory(title=i18n.get_string("browse_button"))
        if path:
            self.dest_path.set(path)

    def disable_ui(self):
        for child in self.root.winfo_children():
            if isinstance(child, (ttk.Frame, tk.Frame)): # Check both ttk and tk Frames
                for widget in child.winfo_children():
                    if isinstance(widget, (ttk.Button, ttk.Entry, tk.Button, tk.Entry)): # Check both ttk and tk widgets
                        widget.config(state=tk.DISABLED)
                    elif isinstance(widget, (ttk.Frame, tk.Frame)): # Nested frames
                         for sub_widget in widget.winfo_children():
                             if isinstance(sub_widget, (ttk.Button, ttk.Entry, ttk.Label, tk.Button, tk.Entry, tk.Label)): # Include labels for disable
                                 sub_widget.config(state=tk.DISABLED)

    def enable_ui(self):
        for child in self.root.winfo_children():
            if isinstance(child, (ttk.Frame, tk.Frame)): # Check both ttk and tk Frames
                for widget in child.winfo_children():
                    if isinstance(widget, (ttk.Button, ttk.Entry, tk.Button, tk.Entry)): # Check both ttk and tk widgets
                        widget.config(state=tk.NORMAL)
                    elif isinstance(widget, (ttk.Frame, tk.Frame)): # Nested frames
                         for sub_widget in widget.winfo_children():
                             if isinstance(sub_widget, (ttk.Button, ttk.Entry, ttk.Label, tk.Button, tk.Entry, tk.Label)): # Include labels for enable
                                 sub_widget.config(state=tk.NORMAL)

    def start_move_thread(self):
        source = self.source_path.get()
        dest = self.dest_path.get()
        if not source or not dest:
            messagebox.showerror(i18n.get_string("error_title"), i18n.get_string("error_paths_empty"))
            return
        if not os.path.isdir(source):
            messagebox.showerror(i18n.get_string("error_title"), i18n.get_string("error_source_not_folder"))
            return
        self.disable_ui()
        self.status_var.set(i18n.get_string("status_delegating_move"))
        self.thread = threading.Thread(target=move_and_link_worker, args=(source, dest, self.worker_queue, self.root.winfo_id()))
        self.thread.daemon = True
        self.thread.start()

    def start_link_only_thread(self):
        source = self.source_path.get()
        dest = self.dest_path.get()
        if not source or not dest:
            messagebox.showerror(i18n.get_string("error_title"), i18n.get_string("error_paths_empty"))
            return
        self.disable_ui()
        self.status_var.set(i18n.get_string("status_creating_link"))
        self.thread = threading.Thread(target=link_only_worker, args=(source, dest, self.worker_queue))
        self.thread.daemon = True
        self.thread.start()
