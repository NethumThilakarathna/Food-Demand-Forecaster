import os, json
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from google import genai
from google.genai import types
load_dotenv()
AI_API_KEY = os.getenv('AI_API_KEY', '')
_SYS = ('You are ForestAI Assistant, an expert AI advisor for Sri Lankan restaurant '
        'operations and demand forecasting. You know Sri Lankan cuisine, cultural events, '
        'hybrid ML forecasting (LightGBM + Rule Engine), menu items and locations. '
        'Be concise, data-driven, actionable. Speak to restaurant managers.')
class AI:
    def __init__(self, model_name='gemini-2.5-flash'):
        self.model_name = model_name
        self.client = genai.Client(api_key=AI_API_KEY)
        print(f'[OK] AI ready -- model: {model_name}')
    def _gen(self, prompt):
        r = self.client.models.generate_content(
            model=self.model_name, contents=prompt,
            config=types.GenerateContentConfig(system_instruction=_SYS))
        return r.text
    def chat(self, messages, context=None):
        try:
            history = []
            for m in messages[:-1]:
                history.append(types.Content(
                    role='user' if m['role']=='user' else 'model',
                    parts=[types.Part(text=m['content'])]))
            session = self.client.chats.create(
                model=self.model_name,
                config=types.GenerateContentConfig(system_instruction=_SYS),
                history=history)
            last = messages[-1]['content']
            if context and not history:
                last = 'Live restaurant data: ' + json.dumps(context) + '\n\n' + last
            return session.send_message(last).text
        except Exception as e:
            return f'AI error: {e}'
    def generate_insights(self, data):
        prompt = ('Analyze Sri Lankan restaurant data. Give 5 key business insights. '
                  'Format: **N. Title** followed by 2-3 sentences + action item. Data: '
                  + json.dumps(data))
        try: return self._gen(prompt)
        except Exception as e: return f'Error: {e}'
    def explain_prediction(self, prediction):
        prompt = ('Explain this restaurant demand forecast to a Sri Lankan restaurant manager. '
                  'Format: What This Forecast Means (1-2 sentences), '
                  'Why the AI Adjusted (explain rule_factor simply), '
                  'What You Should Do (3 numbered actions). Max 180 words. Forecast: '
                  + json.dumps(prediction))
        try: return self._gen(prompt)
        except Exception as e: return f'Error: {e}'
    def generate_recommendations(self, summary, date):
        prompt = (f'Give 3 operational recommendations for {date}. '
                  'Format: **Area** - recommendation + reason. Focus on staffing, '
                  'inventory, promotions, weather. Max 150 words. Data: '
                  + json.dumps(summary))
        try: return self._gen(prompt)
        except Exception as e: return f'Error: {e}'
    def forecast_narrative(self, forecast_data, item, location):
        prompt = (f'Summarize 14-day forecast for {item} at {location}. '
                  '3-4 sentences: trend, peak days, one tip. Data: '
                  + json.dumps(forecast_data[:14]))
        try: return self._gen(prompt)
        except Exception as e: return f'Error: {e}'
