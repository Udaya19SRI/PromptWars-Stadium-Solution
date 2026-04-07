import os
import json
from flask import Flask, render_template, request, jsonify
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Configure Gemini API Client
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

system_instruction = "You are an expert Stadium Concierge. Use the gate data to give fans the fastest route."

def load_wait_times():
    try:
        with open("data.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        return {}

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message")
    
    if not user_message:
        return jsonify({"error": "No message provided"}), 400
        
    wait_times = load_wait_times()
    
    # We append the wait times context directly to the prompt or we provide it as context in chat history.
    # Since we use simple chat, we will inject the JSON data as context for the current request.
    context = f"\n\nHere is the current live wait time data for the stadium:\n{json.dumps(wait_times, indent=2)}\n\n"
    
    full_prompt = context + f"User asked: {user_message}"
    
    try:
        response = client.models.generate_content(
            model='gemini-3-flash-preview', # <--- Update this to a 3-series model
            contents=full_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
            )
        )
        return jsonify({"response": response.text})
    except Exception as e:
        import traceback
        traceback.print_exc()
        error_details = str(e)
        if "429" in error_details or "quota" in error_details.lower() or "RESOURCE_EXHAUSTED" in error_details:
            error_details = "API Quota Exceeded 🚫 Please wait a short moment and try again."
        return jsonify({
            "error": "Backend error",
            "details": error_details
        }), 500
if __name__ == "__main__":
    app.run(debug=True, port=5000)
