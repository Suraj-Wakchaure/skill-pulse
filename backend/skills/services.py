import os
import json
import re
from html import unescape
from dotenv import load_dotenv
from google import genai
from groq import Groq

load_dotenv()

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
gemini_client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None

GROQ_KEY = os.getenv("GROQ_API_KEY")
groq_client = Groq(api_key=GROQ_KEY) if GROQ_KEY else None

DEFAULT_CATEGORIES = [
    "Frontend", "Backend", "Database", "Cloud", 
    "DevOps", "AI/ML", "Mobile", "Cybersecurity", "QA/Testing"
]

def clean_html(text):
    "clean the text"
    if not text:
        return ""
    clean = re.sub(r'<[^>]+>', ' ', text)
    clean = unescape(clean)

    return re.sub(r'\s+', ' ', clean).strip()


def extract_skills_with_ai(description, existing_categories=None):
    clean_text = clean_html(description)[:3000]

    if len(clean_text) < 30:
        return []
    
    merged_categories = set(DEFAULT_CATEGORIES + (existing_categories or []))
    categories_str = ", ".join(sorted(merged_categories))
    
    prompt = f"""
You are an expert technical recruiter and taxonomist.
Extract all hard technical skills from this job description.
Job Description:
{clean_text}
Rules:
1. Return ONLY a valid JSON array of objects with "name" and "category".
   Example format:
   [
     {{"name": "React", "category": "Frontend"}},
     {{"name": "PostgreSQL", "category": "Database"}}
   ]
2. Use canonical names (e.g. use "React" instead of "React.js", "Kubernetes" instead of "k8s").
3. Assign each skill to its natural domain from this list:
   [{categories_str}]
   (e.g., React/Tailwind/TypeScript -> Frontend; Python/Django -> Backend; PostgreSQL/Redis -> Database; Docker/Kubernetes/AWS -> DevOps or Cloud).
   Only create a new category if it belongs to a completely different field (like Blockchain).
4. Do NOT include soft skills (e.g. teamwork, communication, agile).
5. Return [] if no technical skills are mentioned.
JSON Output:"""

    content = ""

    # 1. Primary Engine: Groq LPU (Sub-second, ultra-fast JSON extraction)
    if groq_client:
        try:
            response = groq_client.chat.completions.create(
                model="qwen/qwen3.8-27b",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=600,
            )
            content = response.choices[0].message.content.strip()
        except Exception as e:
            print(f"⚠️ Groq extraction failed, falling back to Gemini: {e}")

    # 2. Fallback Engine: Google Gemini (if Groq fails or is unavailable)
    if not content and gemini_client:
        try:
            response = gemini_client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )
            if response and response.text:
                content = response.text.strip()
        except Exception as e:
            print(f"⚠️ Gemini extraction fallback failed: {e}")

    if not content:
        return []

    try:
        match = re.search(r'\[.*\]', content, re.DOTALL)
        if not match:
            return []
        
        extracted_items = json.loads(match.group(0))
        valid_skills = []

        for item in extracted_items:
            if not isinstance(item, dict):
                continue

            raw_name = item.get("name")
            raw_category = item.get("category")

            if isinstance(raw_name, str) and isinstance(raw_category, str):
                name = raw_name.strip()
                category = raw_category.strip()
                if len(name) > 1 and len(category) > 1:
                    valid_skills.append({
                        "name": name,
                        "category": category.title()
                    })
                
        return valid_skills
        
    except Exception as e:
        print(f"Error parsing extracted skills JSON: {e}")
        return []

