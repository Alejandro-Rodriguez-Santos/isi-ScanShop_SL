from PIL import Image, ExifTags
from geopy.geocoders import Nominatim
from io import BytesIO

def get_exif_data(image_bytes):
    try:
        image = Image.open(BytesIO(image_bytes))
        exif = image.getexif()  # Safe standard call
        
        # If no standard exif, try private tags 
        if not exif and hasattr(image, '_getexif'):
            exif = image._getexif()

        if not exif:
            return None
            
        exif_data = {}
        for tag_id, value in exif.items():
            tag = ExifTags.TAGS.get(tag_id, tag_id)
            if tag == "GPSInfo":
                gps_data = {}
                for t in value:
                    sub_tag = ExifTags.GPSTAGS.get(t, t)
                    gps_data[sub_tag] = value[t]
                exif_data[tag] = gps_data
        return exif_data
    except Exception as e:
        return None

def get_lat_lon(exif_data):
    """Extract standard Latitude and Longitude tuples."""
    if not exif_data or 'GPSInfo' not in exif_data:
        return None
        
    gps_info = exif_data['GPSInfo']
    
    def convert_to_degrees(value):
        d = float(value[0])
        m = float(value[1])
        s = float(value[2])
        return d + (m / 60.0) + (s / 3600.0)
        
    if "GPSLatitude" in gps_info and "GPSLongitude" in gps_info:
        lat = convert_to_degrees(gps_info["GPSLatitude"])
        lon = convert_to_degrees(gps_info["GPSLongitude"])
        if gps_info.get("GPSLatitudeRef") != "N":
            lat = -lat
        if gps_info.get("GPSLongitudeRef") != "E":
            lon = -lon
        return lat, lon
    return None

def extract_city_country_from_photo(image_bytes):
    """
    Attempts to reverse geocode a photo bytes array via Pillow EXIF.
    Returns (city, country). Will return (None, None) if scrubbed (Telegram Standard compression).
    """
    exif_data = get_exif_data(image_bytes)
    lat_lon = get_lat_lon(exif_data)
    
    if lat_lon:
        lat, lon = lat_lon
        try:
            geolocator = Nominatim(user_agent="scanshop_telegram_bot_service", timeout=5)
            location = geolocator.reverse((lat, lon), exactly_one=True)
            if location and location.raw.get('address'):
                address = location.raw['address']
                city = address.get('city', address.get('town', address.get('village', '')))
                country = address.get('country', '')
                return city, country
        except Exception as e:
            return None, None
            
    return None, None
