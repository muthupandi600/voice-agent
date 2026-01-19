import os
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from groq import Groq
from deepgram import DeepgramClient

# 1. Load environment variables
load_dotenv()

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Clients
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
deepgram = DeepgramClient(api_key=os.getenv("DEEPGRAM_API_KEY"))

SYSTEM_PROMPT = "You are a helpful, witty AI assistant. Keep your answers short and conversational (under 2 sentences)."

@app.post("/talk")
async def talk(file: UploadFile = File(...)):
    try:
        # --- STEP 1: READ AUDIO ---
        print("Step 1: Receiving Audio...")
        audio_data = await file.read()
        
        # --- STEP 2: TRANSCRIPTION (STT) ---
        print("Step 2: Sending to Deepgram (Listening)...")
        source = {"buffer": audio_data, "mimetype": "audio/webm"}
        options = {
            "smart_format": True, 
            "model": "nova-2", 
            "language": "en-US"
        }
        
        response = deepgram.listen.rest.v("1").transcribe_file(source, options)
        
        # --- FIX: USE DOT NOTATION INSTEAD OF BRACKETS [] ---
        # The new SDK returns an Object, not a Dictionary
        user_text = response.results.channels[0].alternatives[0].transcript

        if not user_text:
            return {"error": "I didn't hear anything macha!"}

        print(f"User said: {user_text}")

        # --- STEP 3: THINKING (LLM) ---
        print("Step 3: Sending to Groq (Thinking)...")
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_text}
            ],
            model="llama3-8b-8192",
        )
        ai_response_text = chat_completion.choices[0].message.content
        print(f"AI said: {ai_response_text}")

        # --- STEP 4: SPEAKING (TTS) ---
        print("Step 4: Sending to Deepgram (Speaking)...")
        filename = "output.wav"
        
        speak_options = {
            "text": ai_response_text,
        }
        
        # Note: We pass model settings in the options argument now
        deepgram.speak.v("1").save(filename, speak_options, options={"model": "aura-asteria-en", "encoding": "linear16", "container": "wav"})

        # --- STEP 5: STREAM BACK ---
        print("Step 5: Streaming back...")
        def iterfile():
            with open(filename, mode="rb") as file_like:
                yield from file_like
            os.remove(filename) 

        return StreamingResponse(iterfile(), media_type="audio/wav")

    except Exception as e:
        print(f"❌ ERROR TRACEBACK: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)