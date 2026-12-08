GURVEX AI — WEBSITE PACKAGE (GitHub + Render)

यह वेबसाइट प्रोजेक्ट है, APK नहीं। वेबसाइट का मौजूदा डिजाइन जस का तस रखा गया है; static/index.html में कोई बदलाव नहीं किया गया। GitHub कोड रखने के लिए और Render वेबसाइट + Python API चलाने के लिए है। इस प्रोजेक्ट के लिए GitHub Pages इस्तेमाल न करें, क्योंकि Pages Python API नहीं चलाता।

GITHUB (फोन से)
1. ZIP को Extract करें।
2. github.com पर साइन इन करके gurvex-ai-website नाम की नई repository बनाएं।
3. Repository में Add file > Upload files चुनें।
4. ZIP नहीं, Extract किए फोल्डर के अंदर की सभी फाइलें अपलोड करें।
5. जाँचें कि main.py, requirements.txt, render.yaml और static फोल्डर सीधे repository के मुख्य पेज पर दिखें। फिर Commit changes करें।

RENDER
1. render.com पर GitHub से साइन इन करें।
2. New + > Blueprint चुनें और gurvex-ai-website repository कनेक्ट करें।
3. Render को render.yaml पढ़ने दें। अगर Web Service manually बनाते हैं तो:
   Build: pip install -r requirements.txt
   Start: uvicorn main:app --host 0.0.0.0 --port $PORT
   Health path: /api/health
   Instance: Free

GEMINI API KEY
1. https://aistudio.google.com/app/apikey पर Gemini API key बनाएं।
2. Render > अपनी service > Environment में GEMINI_API_KEY नाम का variable जोड़ें और key को Value में रखें।
3. GEMINI_MODEL नाम का variable और gemini-3.5-flash-lite value रखें। Save/redeploy करें।
4. असली API key GitHub, HTML, ZIP या किसी सार्वजनिक चैट में कभी न डालें।

जाँच
1. https://YOUR-SERVICE.onrender.com/api/health खोलें। JSON में "ok": true आना चाहिए।
2. फिर https://YOUR-SERVICE.onrender.com खोलें और छोटी PDF से परीक्षण करें।
3. वेबसाइट उसी सर्वर पर /api/analyze को कॉल करती है; index.html में API URL बदलने की जरूरत नहीं है।

ERROR HELP
- Build fail: जाँचें main.py और requirements.txt repository root पर हैं।
- Start fail: Start command ऊपर जैसा ही हो।
- 503 / API key missing: Render Environment में GEMINI_API_KEY जोड़ें, फिर redeploy करें।
- 429: Gemini free-tier quota/rate limit पूरी हो सकती है; बाद में कोशिश करें।
- Provider 503: AI सेवा व्यस्त हो सकती है; थोड़ी देर बाद कोशिश करें।
- Model not found: GEMINI_MODEL = gemini-3.5-flash-lite जाँचें।
- PDF error: वैध PDF, 18 MB से छोटी होनी चाहिए। Render Logs देखें।

ध्यान दें: Render Free service निष्क्रिय रहने पर सो सकती है और अगली बार खुलने में समय ले सकती है। Gemini Free Tier की सीमाएँ बदल सकती हैं। ब्राउज़र/फोन की Hindi Text-to-Speech आवाज इस्तेमाल होती है; आवाज Android/Chrome पर निर्भर है। AI के उत्तर मूल पुस्तक से जाँचें।
