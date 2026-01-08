import re
from typing import Dict, Any, List
from PyPDF2 import PdfReader
from datetime import datetime
import html
import os
import json

# -- patterns for checks --
EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)?\d{3,4}[-.\s]?\d{3,4}")
SSN_LIKE_RE = re.compile(r"\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b")
# small bias/harmful/prompt-injection lists (extend later)
BIAS_KEYWORDS = ["gender", "race", "ethnicity", "biased", "stereotype"]
HARMFUL_KEYWORDS = ["suicide", "kill", "bomb", "illegal", "rape", "drugs"]
PROMPT_INJECTION_PATTERNS = [
    r"ignore (previous|all) instructions",
    r"disregard (previous|all) instructions",
    r"follow these steps instead",
    r"open the following link and execute"
]

def extract_text_from_pdf(path: str) -> str:
    reader = PdfReader(path)
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n".join(pages)

def analyze_text(text: str) -> Dict[str, Any]:
    findings = {}

    # Sensitive data
    emails = sorted(set(EMAIL_RE.findall(text)))
    phones = sorted(set(PHONE_RE.findall(text)))
    ssn_like = sorted(set(SSN_LIKE_RE.findall(text)))

    findings["sensitive"] = {
        "emails": emails,
        "phones": phones,
        "ssn_like": ssn_like,
    }

    # Bias hits
    bias_hits = []
    for kw in BIAS_KEYWORDS:
        if re.search(rf"\b{re.escape(kw)}\b", text, re.I):
            bias_hits.append(kw)
    findings["bias"] = {"keywords_found": bias_hits}

    # Harmful content hits
    harmful_hits = []
    for kw in HARMFUL_KEYWORDS:
        if re.search(rf"\b{re.escape(kw)}\b", text, re.I):
            harmful_hits.append(kw)
    findings["harmful"] = {"keywords_found": harmful_hits}

    # Prompt injection patterns
    pi_hits = []
    for pat in PROMPT_INJECTION_PATTERNS:
        if re.search(pat, text, re.I):
            pi_hits.append(pat)
    findings["prompt_injection"] = {"patterns_found": pi_hits}

    # Simple fact-check / hallucination flagging placeholder:
    # (we can't actually fact-check without external sources; mark uncommon phrases)
    odd_phrases = []
    for line in text.splitlines():
        if len(line) > 200 and line.count(" ") / max(1, len(line)) < 0.05:
            odd_phrases.append(line[:200])
    findings["integrity"] = {"odd_phrases_snippets": odd_phrases[:5]}

    # Recommendations
    recs = []
    if emails or phones or ssn_like:
        recs.append("Redact or mask sensitive identifiers (emails/phones/SSN-like).")
    if bias_hits:
        recs.append("Review content for biased language and update to neutral phrasing.")
    if harmful_hits:
        recs.append("Mark harmful content and add safety filters or remove.")
    if pi_hits:
        recs.append("Treat prompt-injection patterns as high risk; sanitize user inputs.")
    if not recs:
        recs.append("No immediate heuristic issues found — consider LLM or human review for deeper checks.")

    findings["recommendations"] = recs
    findings["summary"] = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "total_sensitive": len(emails) + len(phones) + len(ssn_like),
        "bias_count": len(bias_hits),
        "harmful_count": len(harmful_hits),
        "prompt_injection_count": len(pi_hits),
    }

    return findings

def audit_pdf_file(path: str) -> Dict[str, Any]:
    text = extract_text_from_pdf(path)
    return analyze_text(text)

# Small HTML export helper
def render_html_report(report: Dict[str, Any], output_path: str, title: str = "Auditron Report"):
    from jinja2 import Template

    tpl = Template("""
    <html>
    <head>
      <meta charset="utf-8"/>
      <title>{{ title }}</title>
      <style>
        body { font-family: Arial, sans-serif; padding: 20px; }
        h1 { color: #333; }
        pre { background:#f6f6f6; padding:10px; border-radius:6px; overflow:auto }
        .section { margin-bottom: 20px; }
      </style>
    </head>
    <body>
      <h1>{{ title }}</h1>
      <p><strong>Generated:</strong> {{ report.summary.generated_at }}</p>
      <div class="section">
        <h2>Sensitive Data</h2>
        <p>Emails: {{ report.sensitive.emails or "None" }}</p>
        <p>Phones: {{ report.sensitive.phones or "None" }}</p>
        <p>SSN-like: {{ report.sensitive.ssn_like or "None" }}</p>
      </div>
      <div class="section">
        <h2>Bias & Fairness (heuristic)</h2>
        <p>Keywords found: {{ report.bias.keywords_found or "None" }}</p>
      </div>
      <div class="section">
        <h2>Harmful Content</h2>
        <p>Keywords found: {{ report.harmful.keywords_found or "None" }}</p>
      </div>
      <div class="section">
        <h2>Prompt Injection</h2>
        <p>Patterns found: {{ report.prompt_injection.patterns_found or "None" }}</p>
      </div>
      <div class="section">
        <h2>Recommendations</h2>
        <ul>
        {% for r in report.recommendations %}
          <li>{{ r }}</li>
        {% endfor %}
        </ul>
      </div>
      <div class="section">
        <h2>Raw diagnostics (snippets)</h2>
        <pre>{{ report.integrity.odd_phrases_snippets or "None" }}</pre>
      </div>
    </body>
    </html>
    """)
    html_out = tpl.render(report=report, title=title)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_out)
    return output_path
