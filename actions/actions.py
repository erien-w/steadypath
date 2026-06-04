from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
import os
import openai
from dotenv import load_dotenv

# Load API key from .env file (SECURE!)
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

# Industry detection (keep your existing logic)
INDUSTRY_SIGNALS = {
    "technology": ["developer", "engineer", "javascript", "python", "react", "software"],
    "business": ["marketing", "sales", "finance", "excel"],
    "healthcare": ["nurse", "patient", "clinical", "hospital"],
    "education": ["teacher", "classroom", "curriculum"],
    "creative": ["design", "photoshop", "video"],
    "hospitality": ["hotel", "restaurant", "chef"],
    "trades": ["electrician", "plumber", "hvac"]
}

class ActionChatGPTReply(Action):
    def name(self) -> Text:
        return "action_chatgpt_reply"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        user_message = tracker.latest_message.get("text", "")
        intent = tracker.latest_message.get("intent", {}).get("name", "general_chat")
        
        # Get conversation history for context
        conversation_history = []
        for event in tracker.events:
            if event.get("event") == "user":
                conversation_history.append(f"User: {event.get('text')}")
            elif event.get("event") == "bot":
                conversation_history.append(f"Assistant: {event.get('text')}")
        
        # Get last 10 messages for context
        context = "\n".join(conversation_history[-10:])
        
        # Get resume context if available
        metadata = tracker.latest_message.get("metadata", {}) or {}
        resume_context = ""
        if metadata.get("industry_label") or metadata.get("extracted_skills"):
            resume_context = f"""
User's resume context:
- Industry: {metadata.get('industry_label', 'Not specified')}
- Skills: {metadata.get('extracted_skills', 'Not specified')}
- Job focus: {metadata.get('job_title', 'Not specified')}
"""

        prompt = f"""You are SteadyPath, a warm, supportive AI career and wellbeing assistant.

BEHAVIOR:
- Be conversational and natural (like ChatGPT)
- Keep responses helpful but concise (2-4 sentences usually)
- Show empathy and practical advice
- Remember conversation context
- NEVER say "I am a bot" or be robotic

INTENT DETECTED: {intent}

CONVERSATION HISTORY:
{context}

{resume_context}

CURRENT USER MESSAGE: {user_message}

YOUR RESPONSE:"""

        try:
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",  # or "gpt-3.5-turbo" for cheaper/faster
                messages=[
                    {"role": "system", "content": "You are SteadyPath, a supportive career coach and wellbeing assistant. Be warm, natural, and helpful like ChatGPT. Keep responses concise (2-4 sentences)."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=300
            )
            
            reply = response["choices"][0]["message"]["content"]
            dispatcher.utter_message(text=reply)
            
        except Exception as e:
            print(f"Error: {e}")  # For debugging
            dispatcher.utter_message(
                text="I'm here and listening. Could you say that again? ✨"
            )

        return []

# Keep your existing classes unchanged
class ActionSupportContext(Action):
    def name(self) -> Text:
        return "action_support_context"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        # Also make this use ChatGPT for consistency
        # Or keep your original logic
        dispatcher.utter_message(text="I'm here to support you. What's on your mind?")
        return []

class ActionResumeSummary(Action):
    def name(self) -> Text:
        return "action_resume_summary"

    def detect_industry(self, text):
        text = text.lower()
        best = "general"
        score = 0
        for industry, keywords in INDUSTRY_SIGNALS.items():
            s = sum(1 for k in keywords if k in text)
            if s > score:
                score = s
                best = industry
        return best

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        metadata = tracker.latest_message.get("metadata", {}) or {}
        resume = metadata.get("resume_text", "")

        if not resume:
            dispatcher.utter_message("Please share your resume details (skills, experience, job title) so I can help better.")
            return []

        industry = self.detect_industry(resume)
        
        # Use ChatGPT to give better resume analysis
        dispatcher.utter_message(f"Thanks for sharing! I see you're in {industry}. Let me analyze this...")
        
        return []