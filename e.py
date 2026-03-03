import base64
import ollama
import edge_tts
import asyncio
import os
from datetime import datetime
import subprocess

def image_to_base64(image_path):
    """Convert image to Base64 string"""
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode("utf-8")

async def speak_description(text, voice="en-US-GuyNeural", rate="+25%"):
    """Convert text to speech, play it aloud, and speed up the audio"""
    try:
        # Create audio directory if not exists
        os.makedirs("audio", exist_ok=True)
        
        # Generate timestamped filename
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        output_file = f"audio/description_{timestamp}.mp3"
        
        # Generate and save audio with rate adjustment using edge_tts
        communicate = edge_tts.Communicate(text, voice, rate=rate)
        await communicate.save(output_file)
        
        # Log and check if file is saved correctly
        if os.path.exists(output_file):
            print(f"Audio successfully saved to: {output_file}")
        else:
            print(f"Failed to save audio to: {output_file}")
            return
        
        # Play the audio using subprocess to ensure it opens
        if os.name == 'nt':  # Windows
            subprocess.run(["start", output_file], shell=True)
        else:  # Mac/Linux
            player = 'mpv' if os.path.exists('/usr/bin/mpv') else 'aplay'
            process = await asyncio.create_subprocess_exec(
                player,
                output_file
            )
            await process.communicate()
            
    except Exception as e:
        print(f"Error in TTS: {e}")
        # Fallback to different voice
        try:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            output_file = f"audio/description_{timestamp}_fallback.mp3"
            
            communicate = edge_tts.Communicate(text, "en-US-JennyNeural", rate=rate)
            await communicate.save(output_file)
            
            if os.path.exists(output_file):
                print(f"Fallback audio saved to: {output_file}")
            else:
                print(f"Failed to save fallback audio to: {output_file}")
                return
            
            if os.name == 'nt':
                subprocess.run(["start", output_file], shell=True)
            else:
                player = 'mpv' if os.path.exists('/usr/bin/mpv') else 'aplay'
                process = await asyncio.create_subprocess_exec(
                    player,
                    output_file
                )
                await process.communicate()
            
        except Exception as e:
            print(f"Fallback TTS failed: {e}")

async def main():
    # Configuration
    IMAGE_PATH = "gojosigma.jpg"
    MODEL_NAME = "llava"
    
    # Convert image
    image_base64 = image_to_base64(IMAGE_PATH)

    # System prompt
    SYSTEM_PROMPT = """You are a visual assistant for blind users. Describe only:
    - Clearly visible objects and text
    - Colors and basic shapes
    - People's appearance (clothing, hair)
    - Spatial relationships
    No speculation, emotions, or metaphors. 2-3 phrases under 60 words."""
    
    try:
        # Generate description
        response = ollama.chat(
            model=MODEL_NAME,
            options={"temperature": 0.1},
            messages=[ 
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", 
                 "content": "List objective observations about this image.",
                 "images": [image_base64]}
            ]
        )
        
        # Process response
        description = response["message"]["content"].strip()
        if description:
            print(f"Description: {description}")
            await speak_description(description, rate="+25%")  # Speed up the speech
        else:
            print("No description returned from model.")
    
    except Exception as e:
        print(f"Error in generating description: {e}")

if __name__ == "__main__":
    asyncio.run(main())
