from PIL import Image, ImageDraw

# Create an image that mimics a basic receipt
img = Image.new('RGB', (400, 300), color=(255, 255, 255))
d = ImageDraw.Draw(img)

# Simple lines the OCR might detect if they are thick enough. 
# Better to use a font. Since default font is small, let's just draw some text 
# with the default font but scale the image later if needed, or see if easyocr catches it.
text = "MERCADONA S.A.\nFecha: 10-03-2024\nLeche: 1,20 EUR\nIMPORTE: 23,45\nGRACIAS"
# We'll just draw the default font. EasyOCR usually handles 10-20px text okay.
d.text((20, 20), text, fill=(0, 0, 0))

# Upscale to make the default font bigger and easier for the OCR
img = img.resize((1200, 900), Image.NEAREST)

img.save('test_receipt.jpg', quality=95)
print("test_receipt.jpg generated!")
