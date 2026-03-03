from flask import Flask, render_template, request, redirect, url_for, send_file
import os
import asyncio
import base64
from datetime import datetime
import subprocess
import ollama
import edge_tts
from app import image_to_base64, speak_description

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('audio', exist_ok=True)

MODEL_NAME = "llava"
SYSTEM_PROMPT = """You are a visual assistant for blind users. Describe only:
- Clearly visible objects and text
- Colors and basic shapes
- People's appearance (clothing, hair)
- Spatial relationships
No speculation, emotions, or metaphors. 2-3 phrases under 60 words."""

def image_to_base64(image_path):
    """Convert image to Base64 string"""
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode("utf-8")

async def speak_description(text, voice="en-US-GuyNeural", rate="+25%"):
    """Convert text to speech and save audio file"""
    try:
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        output_file = f"audio/description_{timestamp}.mp3"
        communicate = edge_tts.Communicate(text, voice, rate=rate)
        await communicate.save(output_file)
        return output_file
    except Exception as e:
        print(f"Error in TTS: {e}")
        return None

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'image' not in request.files:
            return redirect(request.url)
        file = request.files['image']
        if file.filename == '':
            return redirect(request.url)
        
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)
        
        image_base64 = image_to_base64(filepath)
        response = ollama.chat(
            model=MODEL_NAME,
            options={"temperature": 0.1},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "List objective observations about this image.", "images": [image_base64]}
            ]
        )
        description = response["message"]["content"].strip()
        
        audio_filename = asyncio.run(speak_description(description, rate="+25%"))
        
        return render_template('index.html', description=description, image=f'/{app.config["UPLOAD_FOLDER"]}/{file.filename}', audio=audio_filename)

    
    return render_template('index.html', description=None, image=None, audio=None)

@app.route('/download/<filename>')
def download(filename):
    return send_file(os.path.join('audio', filename), as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)
