"""
ui_dearpygui.py
A DearPyGui-based alternative UI for the Weather App.
Features:
- Login / Register screen using demo users + `users.json`
- Main weather window with city selection, forecast type, and results
- "Open Map" button opens an OpenStreetMap view in the browser (via `maps_library`)
- Futuristic styling using DearPyGui themes

Run: `python ui_dearpygui.py`
Dependencies: `dearpygui`, `requests`
"""

import os
import json
import requests
import tempfile
import webbrowser
from datetime import datetime

try:
    import dearpygui.dearpygui as dpg
except Exception as e:
    raise SystemExit("DearPyGui is required. Install with `pip install dearpygui`")

from maps_library import get_openstreetmap_html, get_map_coordinates_info

# Demo users (same as main app)
DEMO_USERS = {
    "admin": "password123",
    "user": "user123",
    "john": "john456"
}
USERS_FILE = "users.json"

# Cities (reuse the original set)
CITIES = {
    "New York": {"lat": 40.7128, "lon": -74.0060},
    "London": {"lat": 51.5074, "lon": -0.1278},
    "Tokyo": {"lat": 35.6762, "lon": 139.6503},
    "Paris": {"lat": 48.8566, "lon": 2.3522},
    "Sydney": {"lat": -33.8688, "lon": 151.2093}
}

# Utility functions

def load_saved_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_custom_user(username: str, password: str):
    saved = load_saved_users()
    saved[username] = password
    with open(USERS_FILE, 'w') as f:
        json.dump(saved, f, indent=2)


# Weather fetch (Open-Meteo)
BASE_URL = "https://api.open-meteo.com/v1/forecast"

def fetch_weather_data(lat, lon):
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "auto",
        "forecast_days": 7
    }
    r = requests.get(BASE_URL, params=params, timeout=10)
    r.raise_for_status()
    return r.json()


def format_weather_text(city, data, forecast_type):
    dates = data["daily"]["time"]
    temps_max = data["daily"]["temperature_2m_max"]
    temps_min = data["daily"]["temperature_2m_min"]
    precip = data["daily"]["precipitation_sum"]

    result = f"Weather Forecast for {city}\n"
    result += "=" * 40 + "\n\n"

    if "Daily" in forecast_type:
        result += "Daily Forecast (Next 7 Days):\n"
        result += f"{'Date':<14} {'Max':<8} {'Min':<8} {'Precip':<10}\n"
        result += "-" * 48 + "\n"
        for i, date in enumerate(dates[:7]):
            date_obj = datetime.strptime(date, "%Y-%m-%d")
            formatted_date = date_obj.strftime("%a, %b %d")
            result += f"{formatted_date:<14} {temps_max[i]:.1f}°C  {temps_min[i]:.1f}°C  {precip[i]:.1f}mm\n"
    else:
        result += "Weekly Summary:\n"
        result += f"{'Week':<10} {'Avg High':<12} {'Avg Low':<12}\n"
        result += "-" * 40 + "\n"
        week_max = sum(temps_max[:7]) / 7
        week_min = sum(temps_min[:7]) / 7
        result += f"{'Week 1':<10} {week_max:.1f}°C       {week_min:.1f}°C\n"

    return result


# DearPyGui UI

def create_theme():
    with dpg.theme() as global_theme:
        with dpg.theme_component(dpg.mvAll):
            dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (12, 12, 20), category=dpg.mvThemeCat_Core)
            dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (22, 24, 34), category=dpg.mvThemeCat_Core)
            dpg.add_theme_color(dpg.mvThemeCol_Button, (40, 45, 60), category=dpg.mvThemeCat_Core)
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (60, 75, 110), category=dpg.mvThemeCat_Core)
            dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (90, 120, 180), category=dpg.mvThemeCat_Core)
            dpg.add_theme_color(dpg.mvThemeCol_Text, (220, 230, 255), category=dpg.mvThemeCat_Core)
            dpg.add_theme_color(dpg.mvThemeCol_TitleBg, (8, 10, 18), category=dpg.mvThemeCat_Core)
            dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 8)
            dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 12, 12)
    return global_theme


class AppState:
    def __init__(self):
        self.window_main = None
        self.window_login = None
        self.logged_in_user = None


state = AppState()


# Callbacks

def on_register(sender, app_data):
    username = dpg.get_value("reg_username").strip()
    password = dpg.get_value("reg_password")

    if not username or not password:
        dpg.configure_item("status_text", default_value="Enter username and password")
        return
    if len(password) < 6:
        dpg.configure_item("status_text", default_value="Password must be at least 6 characters")
        return

    all_users = DEMO_USERS.copy()
    all_users.update(load_saved_users())
    if username in all_users:
        dpg.configure_item("status_text", default_value="Username already exists")
        return

    save_custom_user(username, password)
    dpg.configure_item("status_text", default_value=f"Account created for {username}")
    # Auto-login
    on_login(None, None)


def on_login(sender, app_data):
    username = dpg.get_value("login_username").strip()
    password = dpg.get_value("login_password")

    if not username or not password:
        dpg.configure_item("status_text", default_value="Please enter credentials")
        return

    all_users = DEMO_USERS.copy()
    all_users.update(load_saved_users())

    if username in all_users and all_users[username] == password:
        state.logged_in_user = username
        dpg.delete_item("login_window", children_only=False)
        open_main_window()
    else:
        dpg.configure_item("status_text", default_value="Invalid username or password")


def on_get_weather(sender, app_data):
    city = dpg.get_value("city_combo")
    forecast_type = dpg.get_value("forecast_combo")
    coords = CITIES[city]
    dpg.configure_item("result_text", default_value="Fetching...")
    try:
        data = fetch_weather_data(coords["lat"], coords["lon"])
        txt = format_weather_text(city, data, forecast_type)
        dpg.configure_item("result_text", default_value=txt)
    except Exception as e:
        dpg.configure_item("result_text", default_value=f"Error: {str(e)}")


def on_open_map(sender, app_data):
    city = dpg.get_value("city_combo")
    coords = CITIES[city]
    html = get_openstreetmap_html(city, coords["lat"], coords["lon"])
    fd, path = tempfile.mkstemp(suffix='.html')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(html)
    webbrowser.open('file://' + path)


def open_main_window():
    with dpg.window(tag="main_window", label=f"Weather - Logged in as {state.logged_in_user}", width=900, height=800):
        dpg.add_text("Futuristic Weather Interface", color=(160, 200, 255))
        dpg.add_spacing(count=1)
        dpg.add_combo(list(CITIES.keys()), default_value=list(CITIES.keys())[0], tag="city_combo")
        dpg.add_same_line(spacing=20)
        dpg.add_combo(["Daily (7 days)", "Weekly"], default_value="Daily (7 days)", tag="forecast_combo")
        dpg.add_same_line(spacing=20)
        dpg.add_button(label="Get Weather", callback=on_get_weather)
        dpg.add_spacing(count=1)
        dpg.add_input_text(tag="result_text", multiline=True, readonly=True, height=300, width=850)
        dpg.add_spacing(count=1)
        dpg.add_button(label="Open Map (OSM in browser)", callback=on_open_map)
        dpg.add_spacing(count=1)
        dpg.add_text("Location Info:", color=(190, 220, 255))
        dpg.add_input_text(tag="location_text", multiline=True, readonly=True, height=120, width=850)

    # fill location info when weather fetched by updating in on_get_weather


def create_login_window():
    with dpg.window(tag="login_window", label="Login", width=420, height=300, no_close=True):
        dpg.add_text("Welcome to the Futuristic Weather App", color=(200, 230, 255))
        dpg.add_spacing(count=1)
        dpg.add_input_text(label="Username", tag="login_username", hint="Enter username")
        dpg.add_input_text(label="Password", tag="login_password", password=True, hint="Enter password")
        dpg.add_spacing(count=1)
        dpg.add_button(label="Login", callback=on_login)
        dpg.add_same_line()
        dpg.add_button(label="Register", callback=on_register)
        dpg.add_spacing(count=1)
        dpg.add_text("Status:", color=(180,200,220))
        dpg.add_text("", tag="status_text")


def main():
    dpg.create_context()
    theme = create_theme()
    dpg.bind_theme(theme)

    # load a nicer font if present (optional)
    try:
        dpg_font = dpg.add_font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        dpg.bind_font(dpg_font)
    except Exception:
        pass

    create_login_window()
    dpg.create_viewport(title='Futuristic Weather App', width=1000, height=900)
    dpg.setup_dearpygui()
    dpg.show_viewport()
    dpg.start_dearpygui()
    dpg.destroy_context()


if __name__ == '__main__':
    main()
