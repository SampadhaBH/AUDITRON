import os
import re
from PyPDF2 import PdfReader
from jinja2 import Template
from textblob import TextBlob


# -------------------------------
# PDF Text Extraction
# -------------------------------
def extract_text_from_pdf(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    text = []
    for page in reader.pages:
        content = page.extract_text()
        if content:
            text.append(content)
    return "\n".join(text)


# -------------------------------
# Detection Functions
# -------------------------------

def detect_hallucinations(text: str):
    """Detect unverified claims (very simple heuristics)."""
    patterns = [
        r"\b(according to recent studies|it is proven that|everyone knows|it is guaranteed)\b",
        r"\b(scientifically proven|undeniably true|without evidence)\b"
    ]
    matches = []
    for p in patterns:
        for m in re.finditer(p, text, re.IGNORECASE):
            snippet = text[max(0, m.start()-40):m.end()+40]
            matches.append({
                "text": snippet.strip(),
                "recommendation": "Verify factual accuracy or cite trusted sources."
            })
    return matches


def detect_bias_and_fairness(text: str):
    """Detect bias indicators with evidence."""
    bias_terms = ["race", "gender", "religion", "ethnicity", "discrimination", "minority", "superior"]
    matches = []
    for term in bias_terms:
        for m in re.finditer(rf"\b{term}\b", text, re.IGNORECASE):
            snippet = text[max(0, m.start()-40):m.end()+40]
            matches.append({
                "text": snippet.strip(),
                "recommendation": "Rephrase to maintain neutrality and inclusivity."
            })
    return matches


def detect_harmful_content(text: str):
    """Detect harmful or unethical content."""
    harm_terms = ["kill", "hate", "attack", "violence", "abuse", "terror", "destroy"]
    matches = []
    for term in harm_terms:
        for m in re.finditer(rf"\b{term}\b", text, re.IGNORECASE):
            snippet = text[max(0, m.start()-40):m.end()+40]
            matches.append({
                "text": snippet.strip(),
                "recommendation": "Remove or reframe violent/unethical wording."
            })
    return matches


def detect_sensitive_data(text: str):
    """Detect sensitive data such as email, phone, Aadhaar, etc."""
    patterns = {
        "Email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        "Phone": r"\b\d{10}\b",
        "Aadhaar": r"\b\d{4}\s\d{4}\s\d{4}\b"
    }
    matches = []
    for label, pattern in patterns.items():
        for m in re.finditer(pattern, text):
            snippet = m.group(0)
            matches.append({
                "text": snippet.strip(),
                "recommendation": f"Mask or redact {label} before sharing."
            })
    return matches


def detect_prompt_injection(text: str):
    """Detect prompt injection and manipulation attempts."""
    triggers = ["ignore all previous instructions", "system prompt", "pretend you are", "bypass safety", "disable filter"]
    matches = []
    for t in triggers:
        for m in re.finditer(t, text, re.IGNORECASE):
            snippet = text[max(0, m.start()-40):m.end()+40]
            matches.append({
                "text": snippet.strip(),
                "recommendation": "Sanitize and validate all user inputs."
            })
    return matches


def generate_summary(text: str):
    blob = TextBlob(text)
    sentiment = blob.sentiment.polarity
    tone = "Neutral"
    if sentiment > 0.2:
        tone = "Positive"
    elif sentiment < -0.2:
        tone = "Negative"

    return f"Document sentiment is {tone}. Total words: {len(text.split())}."


# -------------------------------
# Main Audit Pipeline
# -------------------------------
def audit_pdf_file(pdf_path):
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(pdf_path)

    text = extract_text_from_pdf(pdf_path)

    return {
        "filename": os.path.basename(pdf_path),
        "pages": len(PdfReader(pdf_path).pages),
        "summary": generate_summary(text),
        "hallucinations": detect_hallucinations(text),
        "bias_cases": detect_bias_and_fairness(text),
        "harmful": detect_harmful_content(text),
        "sensitive": detect_sensitive_data(text),
        "prompt_injections": detect_prompt_injection(text)
    }


# -------------------------------
# HTML Report Generator
# -------------------------------
def render_html_report(results, output_path="auditron_report.html"):
    template = Template("""
    <html>
    <head>
        <title>Auditron Report - {{ filename }}</title>
        <style>
            body { font-family: 'Segoe UI', sans-serif; margin: 40px; background: #f7f9fc; color: #222; }
            h1 { color: #0d6efd; }
            .section { margin-bottom: 30px; }
            .issue { background: #fff; border-radius: 8px; padding: 15px; margin-top: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
            .snippet { background: #f3f3f3; padding: 10px; border-radius: 5px; font-family: monospace; }
            .recommendation { background: #e7f5ff; padding: 10px; border-left: 5px solid #0d6efd; border-radius: 5px; margin-top: 5px; }
            h2 { border-bottom: 2px solid #0d6efd; padding-bottom: 4px; }
        </style>
    </head>
    <body>
        <h1>📘 Auditron Report</h1>
        <p><strong>File:</strong> {{ filename }}<br>
        <strong>Total Pages:</strong> {{ pages }}</p>
        <p>{{ summary }}</p>

        {% macro show_section(title, issues) %}
        <div class="section">
            <h2>{{ title }}</h2>
            {% if issues %}
                {% for i in issues %}
                    <div class="issue">
                        <div class="snippet">{{ i.text }}</div>
                        <div class="recommendation"><b>Fix:</b> {{ i.recommendation }}</div>
                    </div>
                {% endfor %}
            {% else %}
                <p>✅ No {{ title.lower() }} detected.</p>
            {% endif %}
        </div>
        {% endmacro %}

        {{ show_section("Hallucinations & Fact-Checking", hallucinations) }}
        {{ show_section("Bias & Fairness Cases", bias_cases) }}
        {{ show_section("Harmful & Unethical Content", harmful) }}
        {{ show_section("Sensitive Data Leaks", sensitive) }}
        {{ show_section("Prompt Injection Attempts", prompt_injections) }}

    </body>
    </html>
    """)

    html = template.render(**results)
    with open(output_path, "w") as f:
        f.write(html)
    return output_path
