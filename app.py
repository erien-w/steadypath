from flask import Flask, request, jsonify, send_from_directory
import os
import random
import re
import openai
from dotenv import load_dotenv
from flask_cors import CORS

load_dotenv()

app = Flask(__name__, static_folder='.')
CORS(app)

# Enhanced empathetic responses for mental health (ChatGPT-like)
MENTAL_HEALTH_RESPONSES = [
    "I hear how much you're carrying right now, and I want you to know that your feelings are completely valid. It's okay to not be okay, and taking a moment to talk about it is a brave first step. 💙",
    "It sounds like things have been really heavy lately. Please be gentle with yourself today—you've been doing your best in a difficult situation, and that matters. What's one small thing we could focus on together? 🌿",
    "Thank you for sharing that with me. It takes a lot of strength to be open about your mental health. I'm here to listen without judgment and support you in finding some calm in the middle of everything. 💙",
    "I'm really sorry you're going through this, but I'm glad you reached out. You don't have to navigate these feelings alone. Let's take things one breath at a time. How can I best support you in this moment?",
    "It makes total sense that you're feeling this way given everything you're dealing with. Remember that your well-being is a priority, and it's okay to take the space you need to heal and rest. 💙",
    "I can really feel the weight of what you're describing. It's so tough when it feels like you're putting in all this effort and not seeing the results yet. Just know that I'm here to walk through this with you, step by step. 🌿",
    "It’s completely understandable to feel overwhelmed, especially when you're comparing your journey to others. Your path is unique, and while it might feel slow right now, you are still moving forward. I'm proud of you for showing up today. 💙"
]

SOCIAL_RESPONSES = [
    "I hear you—loneliness can be such a heavy feeling, especially when life feels like a solo climb. Making new friends as an adult is a challenge, but you're not alone in wanting that connection. 💙",
    "It takes a lot of courage to admit you're looking for more connection. I'd love to help you explore some ways to meet like-minded people, whether through hobbies, local groups, or even our community section here. 🌿",
    "Building a support system is so important. Since you're interested in making friends, maybe we could look at some groups or events that match your interests? You deserve a community that cheers you on. ✨"
]

SUPPORT_EMAIL_MESSAGE = "I sorry im just a chatbot, please email meeeerunnnn@gmail.com for support or i could assist you to a real life trusted coucelor"

def is_spam(text):
    """Detects if the input is likely spam or gibberish."""
    if re.search(r'(.)\1{4,}', text): return True
    words = text.split()
    for word in words:
        if len(word) > 15 and not any(v in word.lower() for v in 'aeiouy'): return True
    if len(words) > 5 and len(set(words)) / len(words) < 0.3: return True
    return False

def local_resume_analysis(metadata, intent='resume'):
    """Provides a basic local fallback for resume/career/wellbeing analysis if OpenAI fails."""
    industry = metadata.get('industry_label', 'your industry')
    skills = metadata.get('extracted_skills', '')
    
    if intent == 'social':
        return random.choice(SOCIAL_RESPONSES)
        
    if intent == 'wellbeing':
        return random.choice(MENTAL_HEALTH_RESPONSES)

    if intent == 'resume':
        industry_tips = {
            'Technology': ["Include links to your GitHub or portfolio.", "List your technical stack clearly.", "Focus on Impact (e.g., 'Reduced load time by 40%')."],
            'Healthcare': ["Ensure certifications are listed.", "Mention specific EMR systems.", "Highlight patient care ratios."],
            'Hospitality & Culinary': ["Mention food safety certifications.", "Highlight POS systems.", "Quantify volume (e.g., 100+ covers)."],
            'Business & Finance': ["Focus on revenue growth/savings.", "Mention CRM tools.", "Highlight leadership."]
        }
        selected_tips = industry_tips.get(industry, ["Use a clean layout.", "Quantify achievements.", "Add a summary."])
        analysis = f"Based on your {industry} background, here is my feedback: 📄\n\n"
        analysis += "**What's good:**\n" + (f"- Great skills in: {skills}.\n" if skills else "") + "- Clear career path and professional structure.\n\n"
        analysis += "**Tips to improve:**\n" + "\n".join([f"- {tip}" for tip in selected_tips])
        return analysis + "\n\nI'm here to talk more about this! 💙"
            
    elif intent == 'interview':
        return "I'm sorry about the rejections—interviews are tough! 💙 Try the STAR method (Situation, Task, Action, Result) to make your stories stick, and always ask for feedback. You've got this! 🌿"
        
    else:
        return f"Thinking about your next steps in {industry}, I suggest networking in tech communities and picking a specific niche to build a small project. Every step forward counts! 🚀"

# Serve the main page
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# Serve static assets
@app.route('/assets/<path:path>')
def send_assets(path):
    return send_from_directory('assets', path)

# Serve pages
@app.route('/pages/<path:path>')
def send_pages(path):
    return send_from_directory('pages', path)

# Rasa-compatible webhook endpoint
@app.route('/webhooks/rest/webhook', methods=['POST'])
def rasa_webhook():
    data = request.json
    user_message = data.get('message', '')
    sender_id = data.get('sender', 'user')
    metadata = data.get('metadata', {})
    
    print(f"Received message from {sender_id}: {user_message}")
    
    # 1. Check for Spam
    if is_spam(user_message):
        return jsonify([{"recipient_id": sender_id, "text": SUPPORT_EMAIL_MESSAGE}])
    
    # 2. Handle "help me"
    if user_message.lower().strip() == "help me":
        return jsonify([{"recipient_id": sender_id, "text": "I'm right here. 💙 What's on your mind—career goals, stress, or maybe a resume review?"}])
    
    # 3. Intent Detection
    msg_l = user_message.lower()
    is_social_request = any(w in msg_l for w in ['want', 'need', 'make']) and 'friend' in msg_l
    is_social_request = is_social_request or any(w in msg_l for w in ['lonely', 'community', 'connection'])
    
    is_wellbeing = any(w in msg_l for w in ['support', 'help', 'wellbeing', 'sad', 'unhappy', 'stressed', 'overwhelmed', 'anxious', 'depressed', 'struggling', 'ignored', 'rejected', 'failure'])
    is_wellbeing = is_wellbeing or 'friends have' in msg_l or 'friends landed' in msg_l
    
    is_resume = any(w in msg_l for w in ['resume', 'cv', 'review'])
    is_interview = any(w in msg_l for w in ['interview', 'hired', 'job offer'])
    is_career = any(w in msg_l for w in ['tip', 'career', 'focus', 'next', 'step', 'path', 'goal', 'advice', 'job', 'application'])

    primary_intent = 'career'
    # Priority: Social > Wellbeing > Interview > Resume > Career
    if is_social_request: primary_intent = 'social'
    elif is_wellbeing: primary_intent = 'wellbeing'
    elif is_interview: primary_intent = 'interview'
    elif is_resume: primary_intent = 'resume'

    # 4. Try OpenAI
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            client = openai.OpenAI(api_key=api_key)
            system_prompt = (
                "You are SteadyPath, a deeply empathetic mentor and counselor. Tone: conversational like ChatGPT, warm, and human. "
                "CRITICAL: Address the user's specific request directly. If they want friends, talk about connection. "
                "Do NOT give career advice unless they ask for it. If they are stressed, BE A HUMAN FIRST. "
                "Validate their specific feelings (e.g., comparison with friends, feeling ignored). Keep it to 2-4 natural sentences. 💙"
            )
            
            ctx = f"[USER BACKGROUND: {metadata.get('industry_label', 'General')} industry]"
            if metadata.get('resume_text'): ctx += f"\n[RESUME: {metadata.get('extracted_skills', '')}]"
            
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"{ctx}\n\nUser Message: {user_message}"}
                ],
                temperature=0.8,
                max_tokens=400
            )
            return jsonify([{"recipient_id": sender_id, "text": response.choices[0].message.content}])
        except Exception as e:
            print(f"OpenAI Error: {e}")
    
    # 5. Fallback Local Logic
    return jsonify([{"recipient_id": sender_id, "text": local_resume_analysis(metadata, intent=primary_intent)}])

@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json.get('message', '')
    if is_spam(user_message): return jsonify({"response": SUPPORT_EMAIL_MESSAGE})
    return jsonify({"response": random.choice(MENTAL_HEALTH_RESPONSES)})

if __name__ == '__main__':
    app.run(port=5005, debug=True)
