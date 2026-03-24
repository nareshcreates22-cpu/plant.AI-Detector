from PIL import Image
from django.shortcuts import render
import os
from django.conf import settings
import requests
import numpy as np


def home(request):
    return render(request, 'upload.html')


# 🦠 DISEASE DETECTION
def detect_disease(image_path, confidence):
    img = Image.open(image_path).resize((224, 224))
    img_array = np.array(img)

    gray = np.mean(img_array, axis=2)
    dark_pixels = np.sum(gray < 100)

    red = img_array[:, :, 0]
    green = img_array[:, :, 1]
    blue = img_array[:, :, 2]

    yellow_pixels = np.sum(((red > 150) & (green > 150) & (blue < 120)).astype(int))

    total_pixels = img_array.shape[0] * img_array.shape[1]

    dark_ratio = dark_pixels / total_pixels
    yellow_ratio = yellow_pixels / total_pixels

    if dark_ratio > 0.18 and confidence > 50:
        return "Leaf Spot Disease 🦠"
    elif yellow_ratio > 0.08:
        return "Nutrient Deficiency 🌿"
    else:
        return "Healthy Leaf ✅"


# 🧠 CONFIDENCE EXPLANATION
def explain_confidence(confidence):
    if confidence > 80:
        return "The system is very confident about this identification."
    elif confidence > 50:
        return "The prediction is fairly reliable, but there is some uncertainty."
    else:
        return "The confidence is low. The image may be unclear or not a typical leaf."


# 🦠 DISEASE EXPLANATION
def explain_disease(disease):
    if "Leaf Spot" in disease:
        return "Dark spots indicate possible fungal or bacterial infection affecting the leaf."
    elif "Nutrient" in disease:
        return "Yellowing suggests the plant may lack essential nutrients."
    elif "Healthy" in disease:
        return "The leaf appears healthy with no visible signs of damage or infection."
    else:
        return "No clear disease patterns detected."


# 🤖 AI HUMAN-LIKE MESSAGE
def generate_ai_message(plant, disease, confidence):
    if "Healthy" in disease:
        return f"This appears to be a {plant}. The leaf looks healthy with no visible signs of disease. The model is {confidence}% confident in this result."

    elif "Leaf Spot" in disease:
        return f"This appears to be a {plant}. The leaf shows symptoms of leaf spot disease, which is commonly caused by fungal or bacterial infections. The prediction confidence is {confidence}%, so this result is fairly reliable."

    elif "Nutrient" in disease:
        return f"This appears to be a {plant}. The leaf shows signs of nutrient deficiency, which may be due to lack of essential minerals. The confidence level is {confidence}%."

    else:
        return f"This appears to be a {plant}. The system detected some irregularities, but the condition is not clearly identified. Confidence level is {confidence}%."


# 📖 PLANT INFO
def plant_info(name):
    name = name.lower()

    if "neem" in name:
        return "Neem is a medicinal plant widely used for its antibacterial and healing properties."

    elif "pothos" in name or "money" in name:
        return "Money plant is a popular indoor plant known for air purification."

    elif "bramble" in name or "rubus" in name:
        return "Bramble plants produce berries like blackberry and grow in wild environments."

    elif "mango" in name:
        return "Mango plant is a tropical fruit tree known for its sweet fruits."

    elif "rose" in name:
        return "Rose is a flowering plant known for its beauty and fragrance."

    else:
        return f"{name.capitalize()} is a plant species commonly found in nature."


def upload(request):
    if request.method == 'POST':
        uploaded_image = request.FILES.get('image')

        if uploaded_image:
            img_path = os.path.join(settings.MEDIA_ROOT, uploaded_image.name)

            with open(img_path, 'wb+') as f:
                for chunk in uploaded_image.chunks():
                    f.write(chunk)

            # Convert to JPG
            img = Image.open(img_path)
            jpg_path = img_path + ".jpg"
            img.convert("RGB").save(jpg_path)

            # 🌿 API CALL
            url = "https://my-api.plantnet.org/v2/identify/all?api-key=2b10C92Sp78k1bI7KY27qrG3e"

            files = {
                'images': open(jpg_path, 'rb')
            }

            data = {
                'organs': ['leaf']
            }

            response = requests.post(url, files=files, data=data)
            result_api = response.json()

            print(result_api)

            # 🚫 NOT A PLANT
            if 'results' not in result_api or len(result_api['results']) == 0:
                return render(request, 'upload.html', {
                    'image_url': settings.MEDIA_URL + uploaded_image.name,
                    'plant': "Not a plant ❌",
                    'scientific': "-",
                    'confidence': 0,
                    'confidence_text': "Try uploading a plant leaf 🌿",
                    'confidence_explain': "-",
                    'disease': "-",
                    'disease_explain': "-",
                    'ai_message': "-",
                    'info': "-"
                })

            best = result_api['results'][0]

            # 🌿 Plant Name
            if best['species']['commonNames']:
                plant_name = best['species']['commonNames'][0]
            else:
                plant_name = best['species']['scientificNameWithoutAuthor']

            # 🧬 Scientific Name
            scientific_name = best['species']['scientificNameWithoutAuthor']

            # 📊 Confidence
            confidence = round(best['score'] * 100, 2)

            # 📊 Confidence Label
            if confidence > 80:
                confidence_text = "High confidence ✅"
            elif confidence > 50:
                confidence_text = "Medium confidence ⚠️"
            else:
                confidence_text = "Low confidence ❌"

            # 🧠 ALL LOGIC
            confidence_explain = explain_confidence(confidence)
            disease_status = detect_disease(jpg_path, confidence)
            disease_explain = explain_disease(disease_status)
            ai_message = generate_ai_message(plant_name, disease_status, confidence)

            info_text = plant_info(plant_name)

            return render(request, 'upload.html', {
                'image_url': settings.MEDIA_URL + uploaded_image.name,
                'plant': plant_name,
                'scientific': scientific_name,
                'confidence': confidence,
                'confidence_text': confidence_text,
                'confidence_explain': confidence_explain,
                'disease': disease_status,
                'disease_explain': disease_explain,
                'ai_message': ai_message,
                'info': info_text
            })

    return render(request, 'upload.html')