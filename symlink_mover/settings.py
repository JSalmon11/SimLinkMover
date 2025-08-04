import json
import os

def get_config_path():
    # Get the user's application data directory
    app_data_dir = os.environ.get('APPDATA') or \
                   os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming')
    
    app_config_dir = os.path.join(app_data_dir, "SymlinkMover")
    os.makedirs(app_config_dir, exist_ok=True)
    return os.path.join(app_config_dir, "config.json")

def load_settings():
    config_file = get_config_path()
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            settings = json.load(f)
            # Ensure new settings keys are present with default values if not found
            if "center_on_startup" not in settings:
                settings["center_on_startup"] = True
            return settings
    return {"language": None, "theme": None, "center_on_startup": True}

def save_settings(settings):
    config_file = get_config_path()
    with open(config_file, 'w') as f:
        json.dump(settings, f, indent=4)