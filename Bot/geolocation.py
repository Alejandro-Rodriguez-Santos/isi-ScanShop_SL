from PIL import Image, ExifTags
from geopy.geocoders import Nominatim
from io import BytesIO
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="[GEO] %(message)s",
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

def get_exif_data(image_bytes):
    try:
        image = Image.open(BytesIO(image_bytes))
        exif = image.getexif()
        
        if not exif:
            logger.warning("No EXIF data found in image")
            return None
            
        exif_data = {}
        logger.info(f"Total EXIF tags: {len(exif)}")
        
        gps_tag_id = None
        for tag_id, tag_name in ExifTags.TAGS.items():
            if tag_name == "GPSInfo":
                gps_tag_id = tag_id
                break
        
        if not gps_tag_id:
            logger.warning("No GPSInfo tag found in EXIF")
            return None
            
        logger.info(f"GPS tag ID: {gps_tag_id}")
        
        for tag_id, value in exif.items():
            try:
                tag = ExifTags.TAGS.get(tag_id, tag_id)
                if tag_id == gps_tag_id:
                    gps_data = {}
                    try:
                        gps_ifd = exif.get_ifd(gps_tag_id)
                        logger.info(f"GPS IFD via get_ifd: {gps_ifd}")
                        if gps_ifd:
                            for gps_tag_id, gps_value in gps_ifd.items():
                                gps_tag = ExifTags.GPSTAGS.get(gps_tag_id, gps_tag_id)
                                gps_data[gps_tag] = gps_value
                                logger.info(f"  GPS: {gps_tag} = {gps_value}")
                    except Exception as gps_err:
                        logger.warning(f"Could not get GPS IFD: {gps_err}")
                    exif_data["GPSInfo"] = gps_data
                else:
                    exif_data[tag] = value
            except Exception as e:
                logger.debug(f"Skipping tag {tag_id}: {e}")
                continue
        
        if not exif_data.get("GPSInfo"):
            logger.warning("No GPS info in EXIF data")
            
        return exif_data
    except Exception as e:
        logger.error(f"Error reading EXIF: {e}")
        return None

def get_lat_lon(exif_data):
    if not exif_data or 'GPSInfo' not in exif_data:
        logger.warning("No GPSInfo in EXIF data")
        return None
        
    gps_info = exif_data['GPSInfo']
    logger.info(f"GPS keys found: {list(gps_info.keys())}")
    
    def convert_to_degrees(value):
        if isinstance(value, tuple) and len(value) == 3:
            d = float(value[0])
            m = float(value[1])
            s = float(value[2])
            return d + (m / 60.0) + (s / 3600.0)
        return None
        
    try:
        lat = convert_to_degrees(gps_info.get("GPSLatitude"))
        lon = convert_to_degrees(gps_info.get("GPSLongitude"))
        
        if lat is None or lon is None:
            logger.warning(f"Could not convert GPS coordinates: lat={lat}, lon={lon}")
            return None
            
        if gps_info.get("GPSLatitudeRef") == "S":
            lat = -lat
        if gps_info.get("GPSLongitudeRef") == "W":
            lon = -lon
            
        logger.info(f"Extracted coordinates: {lat}, {lon}")
        return lat, lon
    except Exception as e:
        logger.error(f"Error converting GPS coordinates: {e}")
        return None

def extract_city_country_from_photo(image_bytes):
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
            logger.error(f"Reverse geocoding failed: {e}")
            return None, None
            
    return None, None
