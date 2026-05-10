import os
import io
import configparser
from flask import Flask, request, jsonify
import easyocr
from ocr_parser import parse_ocr_text

config = configparser.ConfigParser()
config.read(os.path.join(os.path.dirname(__file__), "..", "config.ini"))

app = Flask(__name__)

# Initialization of EasyOCR global reader (Spanish language)
# gpu=False assumes CPU environments
print("Initializing EasyOCR reader. This might take a moment...")
# reader = easyocr.Reader(['es'], gpu=False)
reader = easyocr.Reader(["es"], gpu=True)
print("EasyOCR reader ready!")


@app.route("/ocr", methods=["POST"])
def process_ocr():
    if "image" not in request.files:
        return jsonify(
            {
                "text": None,
                "lines": [],
                "language": None,
                "fields": None,
                "confidence": None,
                "error": "No image file provided in 'image' form-data field.",
            }
        ), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "Empty file uploaded."}), 400

    try:
        # Read image bytes and perform OCR
        img_bytes = file.read()

        # EasyOCR readtext accepts bytes indirectly, or we can use BytesIO
        # Note: Reader.readtext also accepts file-like or byte array directly
        # based on cv2/pil implementation inside easyocr.
        results = reader.readtext(img_bytes, detail=0)

        # results is a list of strings
        if not results:
            return jsonify(
                {
                    "text": "",
                    "lines": [],
                    "language": "es",
                    "fields": None,
                    "confidence": None,
                    "error": "No text detected in the image.",
                }
            ), 200

        # Parse the text into structured components
        parsed_data = parse_ocr_text(results)

        return jsonify(parsed_data), 200

    except Exception as e:
        return jsonify(
            {
                "text": None,
                "lines": [],
                "language": None,
                "fields": None,
                "confidence": None,
                "error": str(e),
            }
        ), 500


if __name__ == "__main__":
    host = config.get("backend", "host", fallback="0.0.0.0")
    port = config.getint("backend", "port", fallback=5000)
    app.run(host=host, port=port, debug=False)
