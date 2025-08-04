import tkinter as tk
import ctypes
import sys
from tkinter import messagebox
import platform

from symlink_mover.app import App
from symlink_mover.settings import load_settings, save_settings
from symlink_mover.i18n_manager import i18n

print("Main: Starting application...")

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def get_system_theme():
    if platform.system() == "Windows":
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
            # AppsUseLightTheme: 0 for dark, 1 for light
            # SystemUsesLightTheme: 0 for dark, 1 for light
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return "light" if value == 1 else "dark"
        except Exception:
            pass
    return "light" # Default to light if detection fails

if __name__ == "__main__":
    if is_admin():
        settings = load_settings()
        
        # Initialize i18n with saved language or system default
        i18n.set_language(settings.get("language"))
        print(f"Main: i18n initialized. Current language: {i18n.current_lang}")

        root = tk.Tk()
        app = App(root, settings)
        root.mainloop()

        # Save settings on exit
        save_settings(app.settings)

    else:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(i18n.get_string("privilege_error_title"), i18n.get_string("privilege_error_message"))
        root.destroy()
        sys.exit(1)
