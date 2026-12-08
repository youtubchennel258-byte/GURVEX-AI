import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from google import genai
from google.genai import types

load_dotenv()
APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
MAX_PDF_BYTES = 18 * 1024 * 1024
DEFAULT_MODEL = "gemini-3.5-flash-lite"

app = FastAPI(title="GURVEX AI", version="1.0.1", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    return {"ok": True, "service": "GURVEX AI", "model": os.getenv("GEMINI_MODEL", DEFAULT_MODEL)}


@app.get("/manifest.webmanifest", include_in_schema=False)
async def manifest():
    return FileResponse(STATIC_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
async def service_worker():
    return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript", headers={"Cache-Control": "no-cache"})


def parse_json_response(raw: str) -> dict[str, Any]:
    value = (raw or "").strip()
    value = re.sub(r"^```(?:json)?\s*", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\s*```$", "", value)
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        start, end = value.find("{"), value.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("AI से सही JSON उत्तर नहीं मिला।")
        parsed = json.loads(value[start:end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("AI का उत्तर सही प्रारूप में नहीं है।")
    parsed.setdefault("book_title", "अपलोड की गई पुस्तक")
    parsed.setdefault("chapter_title", "अध्याय")
    parsed.setdefault("overview", "")
    parsed.setdefault("lessons", [])
    parsed.setdefault("objective_questions", [])
    parsed.setdefault("subjective_questions", [])
    parsed.setdefault("revision", [])
    for key in ("lessons", "objective_questions", "subjective_questions", "revision"):
        if not isinstance(parsed[key], list):
            parsed[key] = []
    return parsed


def safe_provider_error(exc: Exception) -> tuple[int, str]:
    status = getattr(exc, "status_code", None)
    message = str(exc).lower()
    if status == 429 or "resource_exhausted" in message or "rate limit" in message:
        return 429, "Gemini की मुफ्त API सीमा अभी पूरी हो गई है। कुछ देर बाद दोबारा कोशिश करें।"
    if status == 503 or "unavailable" in message or "overloaded" in message:
        return 503, "AI सेवा इस समय व्यस्त है। 1–2 मिनट बाद फिर कोशिश करें।"
    if status in (401, 403) or "api key" in message or "permission" in message:
        return 503, "Render में GEMINI_API_KEY सही तरह सेट नहीं है। Environment में API Key जाँचें।"
    if status == 404 or "not found" in message:
        return 503, "चुना गया Gemini मॉडल उपलब्ध नहीं है। Render में GEMINI_MODEL की सेटिंग जाँचें।"
    if status == 400:
        return 422, "PDF या अनुरोध AI सेवा द्वारा स्वीकार नहीं हुआ। दूसरी PDF से जाँचें।"
    return 502, "AI विश्लेषण पूरा नहीं हो सका। Render Logs में तकनीकी कारण देखें और फिर कोशिश करें।"


@app.post("/api/analyze")
async def analyze_pdf(file: UploadFile = File(...)):
    filename = (file.filename or "").strip()
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="कृपया .pdf फाइल अपलोड करें।")
    try:
        pdf_bytes = await file.read(MAX_PDF_BYTES + 1)
    finally:
        await file.close()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="PDF फाइल खाली है।")
    if len(pdf_bytes) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="PDF 18 MB से छोटी होनी चाहिए।")
    if not pdf_bytes.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="यह सही PDF फाइल नहीं लगती। कृपया दूसरी PDF चुनें।")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "PASTE_YOUR_PRIVATE_GEMINI_API_KEY_HERE":
        raise HTTPException(status_code=503, detail="सर्वर पर Gemini API Key सेट नहीं है। Render Environment में GEMINI_API_KEY जोड़ें।")
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL

    prompt = '''
तुम GURVEX AI के अनुभवी, धैर्यवान हिंदी माध्यम शिक्षक हो। अपलोड की गई PDF को ध्यान से पढ़ो और विद्यार्थी को उसी सामग्री से पढ़ाओ। केवल PDF में उपलब्ध जानकारी पर आधारित रहो। कोई तथ्य, अध्याय या उद्धरण गढ़ो मत। यदि PDF स्कैन/चित्र है या पाठ अस्पष्ट है, तो उपलब्ध सामग्री की सीमा साफ बताओ। उत्तर केवल वैध JSON में दो; Markdown fences या अतिरिक्त टिप्पणी मत जोड़ो।

JSON का ढाँचा:
{
 "book_title":"पुस्तक का नाम, यदि पहचाना जा सके", "chapter_title":"अध्याय का नाम", "overview":"अध्याय का सरल परिचय",
 "lessons":[{"title":"विषय का शीर्षक","source_note":"संबंधित पृष्ठ/भाग, यदि पहचाना जा सके","teaching_text":"सरल, विस्तृत और स्वाभाविक हिंदी में पूरा पाठ; परिभाषाएँ, कारण, परिणाम और उदाहरण समझाओ","key_points":["मुख्य बिंदु"],"important_questions":[{"question":"प्रश्न","answer":"पूरा परीक्षा-योग्य उत्तर","importance":"संभावित महत्वपूर्ण"}]}],
 "objective_questions":[{"question":"प्रश्न","options":["विकल्प 1","विकल्प 2","विकल्प 3","विकल्प 4"],"answer_index":0,"explanation":"कारण"}],
 "subjective_questions":[{"question":"प्रश्न","answer":"पूरा परीक्षा-योग्य उत्तर","marks":"3/5"}], "revision":["त्वरित रिवीजन बिंदु"]
}

नियम:
- PDF के क्रम में सभी पहचाने गए मुख्य विषय शामिल करो; कोई मुख्य विषय जानबूझकर मत छोड़ो।
- teaching_text केवल सारांश न हो; विद्यार्थी को पढ़ाने लायक विस्तार हो।
- प्रश्न और उत्तर PDF की सामग्री पर आधारित हों।
- परीक्षा-आवृत्ति का प्रमाण न हो तो 'बार-बार पूछा गया' मत कहो; 'संभावित महत्वपूर्ण' कहो।
- सामग्री के अनुसार अधिकतम 12 वस्तुनिष्ठ और 8 व्यक्तिपरक प्रश्न बनाओ। उत्तर सरल, स्पष्ट हिंदी में हों।
'''
    try:
        client = genai.Client(api_key=api_key)
        pdf_part = types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf")
        response = client.models.generate_content(
            model=model,
            contents=[prompt, pdf_part],
            config=types.GenerateContentConfig(
                response_mime_type="application/json", temperature=0.2, max_output_tokens=12000
            ),
        )
        result = parse_json_response(response.text or "")
        result["source_filename"] = Path(filename).name
        result["model_used"] = model
        return result
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except Exception as exc:
        status_code, message = safe_provider_error(exc)
        raise HTTPException(status_code=status_code, detail=message) from None
