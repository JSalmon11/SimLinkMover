import json
import os
import locale
import sys

class I18nManager:
    def __init__(self, lang_code=None):
        self.translations = {}
        print("I18nManager: Initializing...")
        self.load_translations()
        print(f"I18nManager: Translations loaded: {list(self.translations.keys())}")
        self.current_lang = self._detect_system_language() if lang_code is None else lang_code
        print(f"I18nManager: System language detected: {self.current_lang}")
        self.set_language(self.current_lang)
        print(f"I18nManager: Current language set to: {self.current_lang}")

    def load_translations(self):
        if getattr(sys, 'frozen', False): # Check if running from a PyInstaller bundle
            base_path = sys._MEIPASS
            print(f"I18nManager: Running from frozen bundle. sys._MEIPASS: {base_path}")
        else:
            base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            print(f"I18nManager: Running from source. Base path: {base_path}")

        i18n_dir = os.path.join(base_path, 'i18n')
        print(f"I18nManager: Looking for i18n directory at: {i18n_dir}")

        if not os.path.exists(i18n_dir):
            print(f"I18nManager ERROR: i18n directory NOT found at {i18n_dir}")
            return

        print(f"I18nManager: i18n directory found. Listing contents...")
        try:
            for filename in os.listdir(i18n_dir):
                if filename.endswith('.json'):
                    lang_code = filename[:-5] # Remove .json
                    filepath = os.path.join(i18n_dir, filename)
                    print(f"I18nManager: Found translation file: {filepath} for lang: {lang_code}")
                    with open(filepath, 'r', encoding='utf-8') as f:
                        self.translations[lang_code] = json.load(f)
                        print(f"I18nManager: Successfully loaded {lang_code} translations.")
        except Exception as e:
            print(f"I18nManager ERROR: Failed to list or load files from {i18n_dir}: {e}")

    def _detect_system_language(self):
        try:
            system_locale = locale.getlocale()[0]
            if system_locale:
                lang_code = system_locale.split('_')[0]
                if lang_code in self.translations:
                    return lang_code
        except Exception:
            pass
        return 'en' # Default to English if detection fails or language not available

    def set_language(self, lang_code):
        if lang_code in self.translations:
            self.current_lang = lang_code
        else:
            self.current_lang = 'en' # Fallback to English

    def get_string(self, key, **kwargs):
        translation = self.translations.get(self.current_lang, {}).get(key, self.translations.get('en', {}).get(key, key))
        return translation.format(**kwargs)

    def get_available_languages(self):
        return sorted(list(self.translations.keys()))

# Global instance
i18n = I18nManager()
