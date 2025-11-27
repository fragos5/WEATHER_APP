import sys
import requests
import json
import os
from datetime import datetime, timedelta
import tempfile
import webbrowser

import ui_dearpygui

try:
    import dearpygui.dearpygui as dpg
except Exception:
    dpg = None
from PyQt5.QtWidgets import (QApplication, QWidget, QLabel, QLineEdit, 
                             QPushButton, QVBoxLayout, QHBoxLayout, 
                             QComboBox, QTextEdit, QMainWindow, QMessageBox,
                             QTabWidget)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWebEngineWidgets import QWebEngineView
from maps_library import get_openstreetmap_html, get_map_coordinates_info

# Using Open-Meteo API (free, no API key required)
BASE_URL = "https://api.open-meteo.com/v1/forecast"
USERS_FILE = "users.json"

# Store for demo users
DEMO_USERS = {
    "admin": "password123",
    "user": "user123",
    "john": "john456"
}

class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.weather_app = None
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Weather App - Login")
        self.setGeometry(300, 300, 400, 300)
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Title
        title = QLabel("Weather Forecast App")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Subtitle
        subtitle = QLabel("Login to Access Weather Data")
        subtitle_font = QFont()
        subtitle_font.setPointSize(11)
        subtitle.setFont(subtitle_font)
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)
        
        layout.addSpacing(20)
        
        # Username field
        username_layout = QHBoxLayout()
        username_layout.addWidget(QLabel("Username:"))
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter username")
        username_layout.addWidget(self.username_input)
        layout.addLayout(username_layout)
        
        # Password field
        password_layout = QHBoxLayout()
        password_layout.addWidget(QLabel("Password:"))
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter password")
        self.password_input.setEchoMode(QLineEdit.Password)
        password_layout.addWidget(self.password_input)
        layout.addLayout(password_layout)
        
        layout.addSpacing(10)
        
        # Buttons layout
        buttons_layout = QHBoxLayout()
        
        login_btn = QPushButton("Login")
        login_btn.clicked.connect(self.handle_login)
        buttons_layout.addWidget(login_btn)
        
        register_btn = QPushButton("Register")
        register_btn.clicked.connect(self.handle_register)
        buttons_layout.addWidget(register_btn)
        
        layout.addLayout(buttons_layout)
        
        # Demo credentials info
        info_label = QLabel("Demo Credentials:\nUsername: admin | Password: password123\nUsername: user | Password: user123")
        info_label.setStyleSheet("color: gray; font-size: 9px;")
        info_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(info_label)
        
        main_widget.setLayout(layout)
    
    def handle_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        
        if not username or not password:
            QMessageBox.warning(self, "Error", "Please enter both username and password!")
            return
        
        # Check against demo users and saved users
        all_users = DEMO_USERS.copy()
        
        # Load saved users from file
        if os.path.exists(USERS_FILE):
            try:
                with open(USERS_FILE, 'r') as f:
                    saved_users = json.load(f)
                    all_users.update(saved_users)
            except:
                pass
        
        if username in all_users and all_users[username] == password:
            QMessageBox.information(self, "Success", f"Welcome, {username}!")
            self.open_weather_app(username)
        else:
            QMessageBox.critical(self, "Error", "Invalid username or password!")
            self.password_input.clear()
    
    def handle_register(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        
        if not username or not password:
            QMessageBox.warning(self, "Error", "Please enter both username and password!")
            return
        
        if len(password) < 6:
            QMessageBox.warning(self, "Error", "Password must be at least 6 characters!")
            return
        
        # Load existing users
        all_users = DEMO_USERS.copy()
        if os.path.exists(USERS_FILE):
            try:
                with open(USERS_FILE, 'r') as f:
                    saved_users = json.load(f)
                    all_users.update(saved_users)
            except:
                pass
        
        if username in all_users:
            QMessageBox.warning(self, "Error", "Username already exists!")
            return
        
        # Save new user
        all_users[username] = password
        try:
            # Only save custom users (not demo users)
            custom_users = {k: v for k, v in all_users.items() if k not in DEMO_USERS}
            with open(USERS_FILE, 'w') as f:
                json.dump(custom_users, f)
            QMessageBox.information(self, "Success", f"Account created! Welcome, {username}!")
            self.open_weather_app(username)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save user: {str(e)}")
    
    def open_weather_app(self, username):
        self.weather_app = WeatherApp(username)
        self.weather_app.show()
        self.close()


class WeatherApp(QMainWindow):
    def __init__(self, username):
        super().__init__()
        self.username = username
        self.cities = {
            "New York": {"lat": 40.7128, "lon": -74.0060},
            "London": {"lat": 51.5074, "lon": -0.1278},
            "Tokyo": {"lat": 35.6762, "lon": 139.6503},
            "Paris": {"lat": 48.8566, "lon": 2.3522},
            "Sydney": {"lat": -33.8688, "lon": 151.2093}
        }
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Weather App - Daily & Weekly Forecast")
        self.setGeometry(100, 100, 900, 800)
        
        # Main widget
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Weather Forecast App")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # City selection and controls
        control_layout = QHBoxLayout()
        control_layout.addWidget(QLabel("Select City:"))
        self.city_combo = QComboBox()
        self.city_combo.addItems(self.cities.keys())
        control_layout.addWidget(self.city_combo)
        
        control_layout.addWidget(QLabel("Forecast Type:"))
        self.forecast_combo = QComboBox()
        self.forecast_combo.addItems(["Daily (7 days)", "Weekly"])
        control_layout.addWidget(self.forecast_combo)
        
        self.get_btn = QPushButton("Get Weather")
        self.get_btn.clicked.connect(self.fetch_weather)
        control_layout.addWidget(self.get_btn)
        layout.addLayout(control_layout)
        
        # Tab widget for weather and map
        self.tabs = QTabWidget()
        
        # Weather Tab
        weather_widget = QWidget()
        weather_layout = QVBoxLayout()
        weather_layout.addWidget(QLabel("Weather Information:"))
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setMinimumHeight(300)
        weather_layout.addWidget(self.result_text)
        weather_widget.setLayout(weather_layout)
        self.tabs.addTab(weather_widget, "Weather")
        
        # Map Tab
        map_widget = QWidget()
        map_layout = QVBoxLayout()
        self.map_view = QWebEngineView()
        map_layout.addWidget(self.map_view)
        map_widget.setLayout(map_layout)
        self.tabs.addTab(map_widget, "Map")
        
        # Location Info Tab
        info_widget = QWidget()
        info_layout = QVBoxLayout()
        info_layout.addWidget(QLabel("Location Information:"))
        self.location_text = QTextEdit()
        self.location_text.setReadOnly(True)
        info_layout.addWidget(self.location_text)
        info_widget.setLayout(info_layout)
        self.tabs.addTab(info_widget, "Location Info")
        
        layout.addWidget(self.tabs)
        main_widget.setLayout(layout)
    
    def fetch_weather(self):
        city = self.city_combo.currentText()
        coords = self.cities[city]
        forecast_type = self.forecast_combo.currentText()
        
        try:
            self.result_text.setText(f"Fetching weather for {city}...\n")
            
            # API parameters
            params = {
                "latitude": coords["lat"],
                "longitude": coords["lon"],
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
                "timezone": "auto",
                "forecast_days": 7
            }
            
            response = requests.get(BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()
            
            # Format results
            result = f"Weather Forecast for {city}\n"
            result += f"{'='*40}\n\n"
            
            dates = data["daily"]["time"]
            temps_max = data["daily"]["temperature_2m_max"]
            temps_min = data["daily"]["temperature_2m_min"]
            precip = data["daily"]["precipitation_sum"]
            
            if "Daily" in forecast_type:
                result += "Daily Forecast (Next 7 Days):\n"
                result += f"{'Date':<12} {'Max':<8} {'Min':<8} {'Precip':<10}\n"
                result += "-" * 40 + "\n"
                
                for i, date in enumerate(dates[:7]):
                    date_obj = datetime.strptime(date, "%Y-%m-%d")
                    formatted_date = date_obj.strftime("%a, %b %d")
                    result += f"{formatted_date:<12} {temps_max[i]:.1f}°C  {temps_min[i]:.1f}°C  {precip[i]:.1f}mm\n"
            else:
                result += "Weekly Summary:\n"
                result += f"{'Week':<10} {'Avg High':<12} {'Avg Low':<12}\n"
                result += "-" * 40 + "\n"
                
                # Calculate weekly averages
                week_max = sum(temps_max[:7]) / 7
                week_min = sum(temps_min[:7]) / 7
                result += f"{'Week 1':<10} {week_max:.1f}°C       {week_min:.1f}°C\n"
            
            self.result_text.setText(result)
            
            # Display map
            self.display_map(city, coords)
            
            # Display location info
            location_info = get_map_coordinates_info(city, coords["lat"], coords["lon"])
            self.location_text.setText(location_info)
            
        except requests.exceptions.RequestException as e:
            self.result_text.setText(f"Error fetching weather data:\n{str(e)}")
        except Exception as e:
            self.result_text.setText(f"An error occurred:\n{str(e)}")
    
    def display_map(self, city: str, coords: dict):
        """Display map for the selected city using maps library"""
        html_content = get_openstreetmap_html(city, coords["lat"], coords["lon"])
        self.map_view.setHtml(html_content)
def main():
    # allow selecting the UI via command-line
    if "--dear" in sys.argv or "--dearpygui" in sys.argv:
        ui_dearpygui()
        return

    app = QApplication(sys.argv)
    login_window = LoginWindow()
    login_window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()