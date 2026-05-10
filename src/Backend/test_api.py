import io
import pytest
from PIL import Image
from OCR import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_ocr_missing_file(client):
    response = client.post('/ocr')
    assert response.status_code == 400
    assert response.json["error"] == "No image file provided in 'image' form-data field."

def test_ocr_empty_file(client):
    data = {'image': (io.BytesIO(b""), '')}
    response = client.post('/ocr', data=data, content_type='multipart/form-data')
    assert response.status_code == 400
    assert response.json["error"] == "Empty file uploaded."

def test_ocr_valid_image_no_text(client):
    # Create a simple blank white image
    img = Image.new('RGB', (200, 200), color=(255, 255, 255))
    byte_io = io.BytesIO()
    img.save(byte_io, 'JPEG')
    byte_io.seek(0)
    
    data = {'image': (byte_io, 'test.jpg')}
    response = client.post('/ocr', data=data, content_type='multipart/form-data')
    
    assert response.status_code == 200
    assert response.json["text"] == ""
    assert response.json["error"] == "No text detected in the image."
    assert response.json["fields"] is None

