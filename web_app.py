"""
web_app.py
A lightweight Flask web frontend for the Weather App.

Routes:
- /           : Login (GET/POST)
- /register   : Create a new account
- /dashboard  : Weather dashboard (requires login)
- /map        : Returns a full HTML map view for a city (uses `maps_library`)
- /chat       : POST endpoint for chatbot messages

Run:
    pip install -r requirements.txt
    python web_app.py

By default it listens on http://127.0.0.1:5000
"""

import os
import json
import re
from flask import Flask, render_template, request, redirect, url_for, session, flash, Response, jsonify
import requests
from maps_library import get_openstreetmap_html, get_map_coordinates_info

# Constants
BASE_URL = "https://api.open-meteo.com/v1/forecast"
USERS_FILE = "users.json"
DEMO_USERS = {
    "admin": "password123",
    "user": "user123",
    "john": "john456"
}

# Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("WEATHER_APP_SECRET", "dev-secret-change-this")

# Utilities

def load_saved_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_custom_user(username: str, password: str):
    saved = load_saved_users()
    saved[username] = password
    with open(USERS_FILE, 'w') as f:
        json.dump(saved, f, indent=2)


def fetch_weather(lat, lon):
    params = {
        "latitude": lat,
        "longitude": lon,
        # include weathercode and max wind for better condition info
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weathercode,windspeed_10m_max",
        "timezone": "auto",
        "forecast_days": 7
    }
    r = requests.get(BASE_URL, params=params, timeout=10)
    r.raise_for_status()
    return r.json()


def map_weathercode_to_condition(code):
    # Open-Meteo weather codes mapping
    # 0: Clear sky
    # 1-3: Mainly clear / partly cloudy / overcast
    # 45,48: Fog
    # 51-67: Drizzle / Rain
    # 71-77: Snow
    # 80-86: Rain showers
    # 95-99: Thunderstorm
    if code == 0:
        return "sunny", "Sunny"
    if code in (1, 2):
        return "partly_cloudy", "Partly Cloudy"
    if code == 3:
        return "cloudy", "Cloudy"
    if code in (45, 48):
        return "fog", "Fog"
    if 51 <= code <= 67 or 80 <= code <= 86:
        return "rain", "Rain"
    if 71 <= code <= 77:
        return "snow", "Snow"
    if 95 <= code <= 99:
        return "thunder", "Thunderstorm"
    return "unknown", "Unknown"


def format_weather_structured(city, data, forecast_type):
    dates = data["daily"]["time"]
    temps_max = data["daily"].get("temperature_2m_max", [])
    temps_min = data["daily"].get("temperature_2m_min", [])
    precip = data["daily"].get("precipitation_sum", [])
    weathercodes = data["daily"].get("weathercode", [])
    winds_max = data["daily"].get("windspeed_10m_max", [])

    forecast = []
    from datetime import datetime
    for i, date in enumerate(dates[:7]):
        date_obj = datetime.strptime(date, "%Y-%m-%d")
        formatted_date = date_obj.strftime("%a, %b %d")
        code = int(weathercodes[i]) if i < len(weathercodes) else None
        icon_key, condition = map_weathercode_to_condition(code) if code is not None else ("unknown", "Unknown")
        wind = winds_max[i] if i < len(winds_max) else None
        item = {
            "date": formatted_date,
            "max": temps_max[i] if i < len(temps_max) else None,
            "min": temps_min[i] if i < len(temps_min) else None,
            "precip": precip[i] if i < len(precip) else None,
            "code": code,
            "condition": condition,
            "icon": url_for_static_icon(icon_key),
            "wind_max": wind
        }
        forecast.append(item)

    # Weekly summary (averages)
    week_summary = None
    try:
        week_max = sum(temps_max[:7]) / len(temps_max[:7])
        week_min = sum(temps_min[:7]) / len(temps_min[:7])
        week_summary = {"avg_high": week_max, "avg_low": week_min}
    except Exception:
        week_summary = None

    return {"city": city, "forecast": forecast, "week_summary": week_summary, "forecast_type": forecast_type}


def url_for_static_icon(key: str) -> str:
    # Build relative path to static icon files
    return f"/static/images/{key}.svg"


# Available cities (reuse the app list)
CITIES = {
    # Europe
    "Paris": {"lat": 48.8566, "lon": 2.3522},
    "London": {"lat": 51.5074, "lon": -0.1278},
    "Berlin": {"lat": 52.5200, "lon": 13.4050},
    "Madrid": {"lat": 40.4168, "lon": -3.7038},
    "Rome": {"lat": 41.9028, "lon": 12.4964},
    "Amsterdam": {"lat": 52.3676, "lon": 4.9041},
    "Vienna": {"lat": 48.2082, "lon": 16.3738},
    "Brussels": {"lat": 50.8503, "lon": 4.3517},
    "Prague": {"lat": 50.0755, "lon": 14.4378},
    "Budapest": {"lat": 47.4979, "lon": 19.0402},
    "Warsaw": {"lat": 52.2297, "lon": 21.0122},
    "Moscow": {"lat": 55.7558, "lon": 37.6173},
    "Lisbon": {"lat": 38.7223, "lon": -9.1393},
    "Athens": {"lat": 37.9838, "lon": 23.7275},
    "Dublin": {"lat": 53.3498, "lon": -6.2603},
    "Stockholm": {"lat": 59.3293, "lon": 18.0686},
    "Oslo": {"lat": 59.9139, "lon": 10.7522},
    "Copenhagen": {"lat": 55.6761, "lon": 12.5683},
    "Helsinki": {"lat": 60.1695, "lon": 24.9354},
    "Zurich": {"lat": 47.3769, "lon": 8.5472},
    
    # North America
    "Washington": {"lat": 38.9072, "lon": -77.0369},
    "Ottawa": {"lat": 45.4215, "lon": -75.6972},
    "Mexico City": {"lat": 19.4326, "lon": -99.1332},
    
    # South America
    "Brasilia": {"lat": -15.7939, "lon": -47.8822},
    "Buenos Aires": {"lat": -34.6037, "lon": -58.3816},
    "Santiago": {"lat": -33.4489, "lon": -70.6693},
    "Lima": {"lat": -12.0464, "lon": -77.0428},
    "Bogota": {"lat": 4.7110, "lon": -74.0055},
    
    # Asia
    "Tokyo": {"lat": 35.6762, "lon": 139.6503},
    "Beijing": {"lat": 39.9042, "lon": 116.4074},
    "New Delhi": {"lat": 28.7041, "lon": 77.1025},
    "Bangkok": {"lat": 13.7563, "lon": 100.5018},
    "Jakarta": {"lat": -6.2088, "lon": 106.8456},
    "Seoul": {"lat": 37.5665, "lon": 126.9780},
    "Singapore": {"lat": 1.3521, "lon": 103.8198},
    "Manila": {"lat": 14.5995, "lon": 120.9842},
    "Hanoi": {"lat": 21.0285, "lon": 105.8542},
    "Kuala Lumpur": {"lat": 3.1390, "lon": 101.6869},
    
    # Africa
    "Cairo": {"lat": 30.0444, "lon": 31.2357},
    "Lagos": {"lat": 6.5244, "lon": 3.3792},
    "Johannesburg": {"lat": -26.2023, "lon": 28.0436},
    "Nairobi": {"lat": -1.2864, "lon": 36.8172},
    "Algiers": {"lat": 36.7372, "lon": 3.0869},
    "Marrakech": {"lat": 31.6295, "lon": -8.0047},
    "Kinshasa": {"lat": -4.3276, "lon": 15.3136},
    
    # Oceania
    "Sydney": {"lat": -33.8688, "lon": 151.2093},
    "Canberra": {"lat": -35.2809, "lon": 149.1300},
    "Wellington": {"lat": -41.2865, "lon": 174.7762},
    "Port Moresby": {"lat": -9.4438, "lon": 147.1803},
    "Fiji": {"lat": -18.1248, "lon": 178.0494},
    
    # Original cities
    "New York": {"lat": 40.7128, "lon": -74.0060},
}


# Weather Chatbot
class WeatherChatbot:
    """Simple chatbot that answers weather questions about available cities."""
    
    def __init__(self):
        self.forecast_cache = {}  # {username: {city: forecast_data}}
    
    def set_forecast(self, username, city, forecast_data):
        """Store forecast data for a user to use in chat responses."""
        if username not in self.forecast_cache:
            self.forecast_cache[username] = {}
        self.forecast_cache[username][city] = forecast_data
    
    def get_response(self, username, user_message):
        """Generate a response to a user message about weather."""
        msg_lower = user_message.lower()
        
        # Check for simple greeting
        if any(word in msg_lower for word in ['hi', 'hello', 'hey']):
            cities_list = ", ".join(list(CITIES.keys())[:10]) + f", and {len(CITIES)-10} more..."
            return f"Hello! I'm a weather chatbot. I know about weather in {len(CITIES)} cities worldwide (capitals across all continents). Ask me about any city!"
        
        # Extract city name from message
        city_name = None
        for city in CITIES.keys():
            if city.lower() in msg_lower:
                city_name = city
                break
        
        if not city_name:
                return f"I have weather data for {len(CITIES)} cities across Europe, Asia, Africa, Americas, and Oceania. Try asking about major capitals like Paris, Tokyo, Cairo, Sydney, etc!"
        
        # Get cached forecast for this user and city
        if username not in self.forecast_cache or city_name not in self.forecast_cache[username]:
            return f"I don't have forecast data for {city_name} yet. Please fetch the weather from the dashboard first!"
        
        forecast = self.forecast_cache[username][city_name].get('forecast', [])
        if not forecast:
            return f"No forecast data available for {city_name}."
        
        first_day = forecast[0]
        
        # Answer specific questions
        if any(word in msg_lower for word in ['temperature', 'temp', 'hot', 'cold', 'degree']):
            high = first_day.get('max')
            low = first_day.get('min')
            if high is not None and low is not None:
                return f"In {city_name}, the high will be {high}°C and the low {low}°C."
            return f"Temperature data unavailable for {city_name}."
        
        if any(word in msg_lower for word in ['condition', 'weather', 'sunny', 'rain', 'cloud']):
            condition = first_day.get('condition', 'Unknown')
            return f"The weather in {city_name} is expected to be {condition}."
        
        if any(word in msg_lower for word in ['wind', 'breezy']):
            wind = first_day.get('wind_max')
            if wind is not None:
                return f"Wind speed in {city_name} is expected to be {wind} m/s."
            return f"Wind data unavailable for {city_name}."
        
        if any(word in msg_lower for word in ['rain', 'precip', 'wet']):
            precip = first_day.get('precip')
            if precip is not None:
                return f"Precipitation in {city_name} is expected to be {precip} mm."
            return f"Precipitation data unavailable for {city_name}."
        
        # Default response
        return f"Today in {city_name}: {first_day.get('condition', 'Unknown')} with a high of {first_day.get('max', 'N/A')}°C and low of {first_day.get('min', 'N/A')}°C."


# Initialize chatbot
chatbot = WeatherChatbot()


# Routes
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or not password:
            flash('Enter username and password', 'warning')
            return redirect(url_for('login'))

        all_users = DEMO_USERS.copy()
        all_users.update(load_saved_users())
        if username in all_users and all_users[username] == password:
            session['user'] = username
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'danger')
            return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or not password:
            flash('Enter username and password', 'warning')
            return redirect(url_for('register'))
        if len(password) < 6:
            flash('Password must be at least 6 characters', 'warning')
            return redirect(url_for('register'))

        all_users = DEMO_USERS.copy()
        all_users.update(load_saved_users())
        if username in all_users:
            flash('Username already exists', 'warning')
            return redirect(url_for('register'))

        save_custom_user(username, password)
        session['user'] = username
        flash('Account created and logged in', 'success')
        return redirect(url_for('dashboard'))

    return render_template('register.html')


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    weather_text = None
    city = list(CITIES.keys())[0]
    forecast_type = 'Daily (7 days)'
    forecast = None
    week_summary = None

    if request.method == 'POST':
        city = request.form.get('city')
        forecast_type = request.form.get('forecast')
        coords = CITIES.get(city)
        try:
            data = fetch_weather(coords['lat'], coords['lon'])
            structured = format_weather_structured(city, data, forecast_type)
            # structured forecast may be empty if API returned partial results
            forecast = structured.get('forecast')
            week_summary = structured.get('week_summary')
            if not forecast:
                # Fallback to a readable summary if no structured forecast
                weather_text = 'No detailed forecast available from API at this time.'
                forecast = None
            else:
                weather_text = None
                # Cache forecast for chatbot
                chatbot.set_forecast(session.get('user'), city, structured)
        except Exception as e:
            weather_text = f"Error fetching weather: {str(e)}"
            forecast = None
            week_summary = None

    return render_template('dashboard.html', user=session.get('user'), cities=CITIES.keys(), selected_city=city, forecast_type=forecast_type, weather_text=weather_text, forecast=forecast, week_summary=week_summary)


@app.route('/map')
def map_view():
    # Returns a full HTML page with an OpenStreetMap view for the requested city
    city = request.args.get('city')
    if not city or city not in CITIES:
        return "City not found", 404
    coords = CITIES[city]
    html = get_openstreetmap_html(city, coords['lat'], coords['lon'])
    return Response(html, mimetype='text/html')


@app.route('/chat', methods=['POST'])
def chat():
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.get_json()
    user_message = data.get('message', '').strip()
    
    if not user_message:
        return jsonify({'error': 'Empty message'}), 400
    
    bot_response = chatbot.get_response(session.get('user'), user_message)
    return jsonify({'response': bot_response})


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


if __name__ == '__main__':
    # For local development only
    app.run(debug=True)
