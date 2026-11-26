from django.contrib.messages import api
import os
import json
import re
from html import unescape
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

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

    try:
        response = client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=400,
        )

        content = response.choices[0].message.content.strip()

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

            if isinstance(raw_name,str) and isinstance(raw_category, str):
                name = raw_name.strip()
                category = raw_category.strip()
                if len(name) > 1 and len(category) > 1:
                    valid_skills.append(
                        {
                            "name": name,
                            "category": category.title()
                        }
                    )
                
        return valid_skills
        
    except Exception as e:
        print(f"Error in extract_skills_with_ai: {e}")
        return []

