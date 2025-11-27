"""
Google Maps Library for Weather App
Provides functions to generate Google Maps and OpenStreetMap displays
"""

def get_openstreetmap_html(city_name: str, latitude: float, longitude: float) -> str:
    """
    Generate HTML for OpenStreetMap display (no API key required)
    
    Args:
        city_name: Name of the city
        latitude: City latitude
        longitude: City longitude
    
    Returns:
        HTML string for map display
    """
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
        <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
        <style>
            body {{ margin: 0; padding: 0; font-family: Arial, sans-serif; }}
            #map {{ position: absolute; top: 0; bottom: 0; width: 100%; height: 100%; }}
            .info-box {{
                background: white;
                padding: 10px;
                border-radius: 5px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
        </style>
    </head>
    <body>
        <div id="map"></div>
        <script>
            var map = L.map('map').setView([{latitude}, {longitude}], 12);
            L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
                attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
                maxZoom: 19
            }}).addTo(map);
            
            var marker = L.marker([{latitude}, {longitude}]).addTo(map);
            marker.bindPopup('<div class="info-box"><b>{city_name}</b><br>Latitude: {latitude:.4f}<br>Longitude: {longitude:.4f}</div>').openPopup();
            
            // Add a circle to show location
            L.circle([{latitude}, {longitude}], {{
                color: 'blue',
                fillColor: '#30f',
                fillOpacity: 0.1,
                radius: 5000
            }}).addTo(map);
        </script>
    </body>
    </html>
    """
    return html_content


def get_google_maps_embed_html(city_name: str, latitude: float, longitude: float, api_key: str = None) -> str:
    """
    Generate HTML for embedded Google Maps (requires API key)
    
    Args:
        city_name: Name of the city
        latitude: City latitude
        longitude: City longitude
        api_key: Google Maps API key (optional)
    
    Returns:
        HTML string for Google Maps display
    """
    if not api_key:
        # Fallback to OpenStreetMap if no API key provided
        return get_openstreetmap_html(city_name, latitude, longitude)
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {{ margin: 0; padding: 0; }}
            #map {{ position: absolute; top: 0; bottom: 0; width: 100%; height: 100%; }}
        </style>
    </head>
    <body>
        <div id="map"></div>
        <script>
            function initMap() {{
                var location = {{ lat: {latitude}, lng: {longitude} }};
                var map = new google.maps.Map(document.getElementById('map'), {{
                    zoom: 12,
                    center: location,
                    mapTypeId: 'roadmap'
                }});
                
                var marker = new google.maps.Marker({{
                    position: location,
                    map: map,
                    title: '{city_name}'
                }});
                
                var infowindow = new google.maps.InfoWindow({{
                    content: '<div><b>{city_name}</b><br>Lat: {latitude:.4f}<br>Lon: {longitude:.4f}</div>'
                }});
                infowindow.open(map, marker);
            }}
        </script>
        <script async defer src="https://maps.googleapis.com/maps/api/js?key={api_key}&callback=initMap"></script>
    </body>
    </html>
    """
    return html_content


def get_map_coordinates_info(city_name: str, latitude: float, longitude: float) -> str:
    """
    Get formatted coordinates information
    
    Args:
        city_name: Name of the city
        latitude: City latitude
        longitude: City longitude
    
    Returns:
        Formatted string with location info
    """
    info = f"""
    Location Information for {city_name}
    {'='*40}
    Latitude:  {latitude:.6f}
    Longitude: {longitude:.6f}
    
    Decimal Format: ({latitude}, {longitude})
    
    Map Links:
    - Google Maps: https://maps.google.com/?q={latitude},{longitude}
    - OpenStreetMap: https://www.openstreetmap.org/?mlat={latitude}&mlon={longitude}&zoom=12
    """
    return info
