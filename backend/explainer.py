"""
Plain-Language Multilingual Explanation Layer (Gemini Structured Outputs).

Translates deterministic astronomical output from engine.py into warm, practical,
zero-jargon guidance across English, Telugu, Hindi, Tamil, Kannada, and Malayalam.
Falls back cleanly to a local deterministic 6-language generator if GEMINI_API_KEY
is not yet configured.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Literal

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

Language = Literal["English", "Telugu", "Hindi", "Tamil", "Kannada", "Malayalam"]


class TimeWindow(BaseModel):
    date_label: str = Field(..., description="Short calendar date label, e.g. 'Thu, Dec 4'")
    time_range: str = Field(..., description="Exact local clock range from the engine data")
    guidance: str = Field(..., description="1-2 sentences of warm, practical plain-language advice")


class GuidancePayload(BaseModel):
    summary: str = Field(
        ...,
        description="2 clear sentences of plain-language, encouraging, everyday guidance with ZERO Sanskrit/astrological jargon",
    )
    best_windows: list[TimeWindow] = Field(
        ...,
        description="Action-oriented best time windows using ONLY the verified date/time ranges supplied in input",
    )
    avoid_windows: list[TimeWindow] = Field(
        ...,
        description="Neutral, calm windows better used for routine tasks or pausing rather than big commitments",
    )
    practical_advice: str = Field(
        ...,
        description="Concrete, grounded everyday preparation tip",
    )
    astrological_details: str = Field(
        ...,
        description="Traditional Vedic astronomical reasoning (Nakshatra, Tithi, Paksha, planetary/house factors) kept strictly here",
    )


class GuidanceResponse(GuidancePayload):
    source: Literal["gemini", "fallback"] = "fallback"
    location_label: str = ""
    timezone_label: str = ""


SYSTEM_INSTRUCTION = """You are a warm, grounded everyday advisor translating pre-calculated Vedic astronomical data into clear, modern, plain-language guidance.

STRICT RULES:
1. NEVER calculate, invent, or alter any dates, clock times, or planetary positions. Use ONLY the exact dates and time ranges provided in the input JSON.
2. ZERO Sanskrit or astrological jargon in `summary`, `best_windows`, `avoid_windows`, and `practical_advice`. Do NOT mention words like Nakshatra, Tithi, Rahu Kalam, Yamagandam, Paksha, Lagna, Gochara, Tara Bala, or planet names outside `astrological_details`.
3. Non-fear-mongering tone: Never say a time is "cursed", "dangerous", or "bad luck". Describe `avoid_windows` calmly as times better suited for routine errands, reviewing details, or taking a breather rather than finalizing big decisions.
4. Write naturally and conversationally in the requested target language (English, Telugu, Hindi, Tamil, Kannada, or Malayalam) using native script (not transliteration) for Indian languages. Keep `date_label` and `time_range` easy to read.
5. Place ALL traditional Vedic astrological terms (Nakshatra, Pada, Tithi, Paksha, Moon Sign, Lagna, Rahu Kalam, Yamagandam, transit houses) strictly inside `astrological_details` (also written clearly in the target language, keeping classical term names accurate).
"""


def _call_gemini(engine_data: dict[str, Any], language: Language) -> GuidancePayload | None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"

        user_prompt = (
            f"Target Language: {language}\n"
            f"Translate the following verified astronomical data into the required JSON schema.\n"
            f"Input Data:\n{json.dumps(engine_data, ensure_ascii=False, indent=2)}"
        )

        response = client.models.generate_content(
            model=model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=GuidancePayload,
                temperature=0.4,
            ),
        )

        if response.parsed is not None and isinstance(response.parsed, GuidancePayload):
            return response.parsed

        if response.text:
            return GuidancePayload.model_validate_json(response.text)

    except Exception as exc:
        logger.warning("Gemini API call failed; falling back to local plain-language formatter: %s", exc)

    return None


# Localized natural templates for immediate offline / no-API-key fallback
_FALLBACK_COPY: dict[Language, dict[str, str]] = {
    "English": {
        "muhurtham_summary": (
            "The upcoming days offer steady, unhurried windows in {city} for {goal}. "
            "Aim for one of the highlighted daytime slots below, and treat the pause windows as time for routine prep rather than final commitments."
        ),
        "muhurtham_best_1": "Clear, balanced daytime window—ideal for taking the main step, finalizing paperwork, or getting started smoothly.",
        "muhurtham_best_2": "Steady momentum for follow-through, scheduling handovers, or confirming key arrangements.",
        "muhurtham_best_3": "Reliable backup slot if your earlier schedule is tight—great for calm, focused progress.",
        "muhurtham_avoid": "Better suited for reviewing checklists, double-checking details, or routine errands instead of locking in final terms.",
        "muhurtham_tip": "Prepare documents, confirmations, and logistics the evening before so you can finish comfortably within your chosen window without rushing.",
        "daily_summary_calm": (
            "Today carries a steady, practical rhythm in {city}, making it a good day to move important tasks forward at an unhurried pace. "
            "Focus your key conversations in the open windows below and keep midday routines light."
        ),
        "daily_summary_reflective": (
            "Today favors thoughtful pacing and quiet preparation in {city} over rushed decisions. "
            "Handle high-priority items inside the calmer windows below and give yourself extra breathing room for big commitments."
        ),
        "daily_best_1": "Clear, grounded window for focused work, meaningful conversations, or organizing next steps.",
        "daily_best_2": "Short, supportive midday stretch—useful for wrapping up a pending call or confirming plans.",
        "daily_avoid": "Good time to step back, review existing notes, or handle everyday chores rather than pushing new agreements.",
        "daily_tip": "Pick one concrete priority to complete during your main window today, and write down open questions before making any big call.",
        "daily_question_prefix": "Regarding your question (\"{question}\"): ",
    },
    "Telugu": {
        "muhurtham_summary": (
            "{city}లో '{goal}' కోసం రాబోయే రోజుల్లో ప్రశాంతమైన, అనుకూలమైన సమయాలు ఉన్నాయి. "
            "క్రింద సూచించిన మంచి సమయాల్లో ముఖ్యమైన పనిని పూర్తి చేసి, విరామ సమయాలను సాధారణ ఏర్పాట్ల కోసం ఉపయోగించుకోండి."
        ),
        "muhurtham_best_1": "ముఖ్యమైన నిర్ణయాలు తీసుకోవడానికి, సంతకాలు చేయడానికి లేదా కొత్త పనిని సులభంగా ప్రారంభించడానికి ఇది చాలా అనుకూలమైన సమయం.",
        "muhurtham_best_2": "పనులను ముందుకు తీసుకెళ్లడానికి, కీలక ఏర్పాట్లను ఖరారు చేయడానికి స్థిరమైన సమయం.",
        "muhurtham_best_3": "ముందు సమయాలు కుదరకపోతే ప్రశాంతంగా పని పూర్తి చేసుకోవడానికి మంచి ప్రత్యామ్నాయ సమయం.",
        "muhurtham_avoid": "తుది నిర్ణయాలు తీసుకోవడానికి బదులుగా, వివరాలను సరిచూసుకోవడానికి లేదా రోజువారీ పనుల కోసం ఈ సమయాన్ని వాడుకోండి.",
        "muhurtham_tip": "అవసరమైన పత్రాలు మరియు వివరాలను ముందు రోజు రాత్రే సిద్ధం చేసుకుంటే, ఎంచుకున్న సమయంలో హడావుడి లేకుండా పని పూర్తి చేయవచ్చు.",
        "daily_summary_calm": (
            "{city}లో ఈ రోజు ప్రశాంతంగా, స్పష్టతతో ముందుకు సాగడానికి అనుకూలంగా ఉంది. "
            "ముఖ్యమైన చర్చలు మరియు పనులను క్రింద ఇచ్చిన మంచి సమయాల్లో పూర్తి చేయండి."
        ),
        "daily_summary_reflective": (
            "{city}లో ఈ రోజు తొందరపడకుండా ఆలోచించి నిర్ణయాలు తీసుకోవడం మంచిది. "
            "ముఖ్యమైన పనులను క్రింది అనుకూల సమయాల్లో చేసి, పెద్ద నిర్ణయాలకు కాస్త సమయం తీసుకోండి."
        ),
        "daily_best_1": "ఏకాగ్రతతో పని చేయడానికి, ముఖ్యమైన సంభాషణలు జరపడానికి మరియు తదుపరి అడుగులు వేయడానికి మంచి సమయం.",
        "daily_best_2": "పెండింగ్‌లో ఉన్న ఫోన్ కాల్స్ పూర్తి చేయడానికి లేదా ప్రణాళికలను ఖరారు చేయడానికి అనువైన సమయం.",
        "daily_avoid": "కొత్త ఒప్పందాల కంటే పాత పనులను సమీక్షించుకోవడానికి లేదా సాధారణ పనుల కోసం ఈ సమయాన్ని కేటాయించండి.",
        "daily_tip": "ఈ రోజు ముఖ్యమైన ఒక పనిని ఎంచుకుని, మంచి సమయంలో ప్రశాంతంగా పూర్తి చేయండి.",
        "daily_question_prefix": "మీ ప్రశ్న (\"{question}\") గురించి: ",
    },
    "Hindi": {
        "muhurtham_summary": (
            "{city} में '{goal}' के लिए आने वाले दिनों में शांत और अनुकूल समय उपलब्ध हैं। "
            "मुख्य काम नीचे दिए गए बेहतर समय में करें और बाकी समय को सामान्य तैयारी के लिए रखें।"
        ),
        "muhurtham_best_1": "मुख्य कदम उठाने, कागजी कार्रवाई पूरी करने या आराम से शुरुआत करने के लिए यह स्पष्ट और संतुलित समय है।",
        "muhurtham_best_2": "योजनाओं को आगे बढ़ाने और ज़रूरी व्यवस्थाएं पक्की करने के लिए अच्छा समय है।",
        "muhurtham_best_3": "यदि पहले समय में व्यस्तता हो, तो शांति से काम पूरा करने के लिए यह बढ़िया विकल्प है।",
        "muhurtham_avoid": "अंतिम निर्णय लेने के बजाय, इस समय का उपयोग विवरण जांचने और रोज़मर्रा के काम निपटाने के लिए करें।",
        "muhurtham_tip": "सभी ज़रूरी दस्तावेज़ और जानकारी एक रात पहले तैयार रख लें ताकि तय समय में बिना जल्दबाज़ी काम पूरा हो सके।",
        "daily_summary_calm": (
            "{city} में आज का दिन संतुलित और व्यावहारिक गति के साथ आगे बढ़ने के लिए अच्छा है। "
            "अपनी अहम बातचीत और काम नीचे दिए गए अनुकूल समय में रखें।"
        ),
        "daily_summary_reflective": (
            "{city} में आज जल्दबाज़ी के बजाय सोच-समझकर और शांत गति से कदम बढ़ाना बेहतर रहेगा। "
            "जरूरी काम नीचे दिए गए अच्छे समय में करें और बड़े फैसलों पर पूरा विचार करें।"
        ),
        "daily_best_1": "ध्यान केंद्रित कर काम करने, सार्थक बातचीत करने और अगले कदम तय करने के लिए उपयुक्त समय।",
        "daily_best_2": "रुके हुए कॉल या योजनाओं की पुष्टि करने के लिए सहायक समय।",
        "daily_avoid": "नए समझौते करने के बजाय अपने नोट्स देखने या सामान्य काम करने के लिए बेहतर समय।",
        "daily_tip": "आज के मुख्य समय में एक स्पष्ट प्राथमिकता पूरी करें और बड़े निर्णय से पहले जरूरी बिंदुओं की जांच कर लें।",
        "daily_question_prefix": "आपके प्रश्न (\"{question}\") के संदर्भ में: ",
    },
    "Tamil": {
        "muhurtham_summary": (
            "{city}-இல் '{goal}' செய்வதற்கு வரவிருக்கும் நாட்களில் அமைதியான, உகந்த நேரங்கள் உள்ளன. "
            "முக்கிய செயல்களைக் கீழே உள்ள நல்ல நேரங்களில் முடித்து, இடைவேளை நேரங்களைச் சாதாரண தயாரிப்புகளுக்குப் பயன்படுத்துங்கள்."
        ),
        "muhurtham_best_1": "முக்கிய முடிவெடுக்க, ஆவணங்களை முடிக்க அல்லது சுமுகமாகத் தொடங்க இது தெளிவான மற்றும் சமநிலையான நேரம்.",
        "muhurtham_best_2": "திட்டங்களை முன்னெடுக்கவும் முக்கிய ஏற்பாடுகளை உறுதிப்படுத்தவும் நிலையான நேரம்.",
        "muhurtham_best_3": "முந்தைய நேரம் வசதியாக இல்லாவிட்டால், அமைதியாக முடிக்க ஏற்ற மாற்று நேரம்.",
        "muhurtham_avoid": "இறுதி முடிவுகளை எடுப்பதை விட, விவரங்களைச் சரிபார்க்கவும் வழக்கமான பணிகளைச் செய்யவும் இந்த நேரத்தைப் பயன்படுத்துங்கள்.",
        "muhurtham_tip": "தேவையான ஆவணங்கள் மற்றும் விவரங்களை முந்தைய நாள் இரவே தயார் செய்து வைத்தால், தேர்ந்தெடுத்த நேரத்தில் பதற்றமின்றி முடிக்கலாம்.",
        "daily_summary_calm": (
            "{city}-இல் இன்று சீரான, நடைமுறை வேகத்துடன் முக்கிய பணிகளை முன்னெடுக்க நல்ல நாளாக உள்ளது. "
            "கீழே உள்ள உகந்த நேரங்களில் முக்கிய உரையாடல்களை வைத்துக்கொள்ளுங்கள்."
        ),
        "daily_summary_reflective": (
            "{city}-இல் இன்று அவசர முடிவுகளைத் தவிர்த்து, நிதானமாகத் திட்டமிடுவது சிறந்தது. "
            "முக்கிய வேலைகளைக் கீழே உள்ள அமைதியான நேரங்களில் முடித்துக்கொள்ளுங்கள்."
        ),
        "daily_best_1": "கவனத்துடன் வேலை செய்யவும், முக்கிய உரையாடல்கள் நடத்தவும் சிறந்த நேரம்.",
        "daily_best_2": "நிலுவையில் உள்ள அழைப்புகள் அல்லது திட்டங்களை உறுதிப்படுத்த உதவும் நேரம்.",
        "daily_avoid": "புதிய ஒப்பந்தங்களை விட பழைய விவரங்களைச் சரிபார்க்கவும் அன்றாட வேலைகளுக்கும் ஏற்ற நேரம்.",
        "daily_tip": "இன்று ஒரு முக்கிய பணியைத் தேர்ந்தெடுத்து, நல்ல நேரத்தில் நிதானமாக நிறைவு செய்யுங்கள்.",
        "daily_question_prefix": "உங்கள் கேள்வி (\"{question}\") குறித்து: ",
    },
    "Kannada": {
        "muhurtham_summary": (
            "{city}ನಲ್ಲಿ '{goal}' ಗಾಗಿ ಮುಂದಿನ ದಿನಗಳಲ್ಲಿ ಶಾಂತ ಮತ್ತು ಅನುಕೂಲಕರ ಸಮಯಗಳಿವೆ. "
            "ಮುಖ್ಯ ಕೆಲಸವನ್ನು ಕೆಳಗಿನ ಉತ್ತಮ ಸಮಯಗಳಲ್ಲಿ ಮುಗಿಸಿ, ವಿರಾಮದ ಸಮಯವನ್ನು ಸಾಮಾನ್ಯ ಸಿದ್ಧತೆಗೆ ಬಳಸಿಕೊಳ್ಳಿ."
        ),
        "muhurtham_best_1": "ಮುಖ್ಯ ಹೆಜ್ಜೆ ಇಡಲು, ದಾಖಲೆಗಳನ್ನು ಪೂರ್ಣಗೊಳಿಸಲು ಅಥವಾ ಸುಗಮವಾಗಿ ಪ್ರಾರಂಭಿಸಲು ಇದು ಸ್ಪಷ್ಟ ಮತ್ತು ಸಮತೋಲಿತ ಸಮಯ.",
        "muhurtham_best_2": "ಮುಂದಿನ ಹಂತಗಳನ್ನು ಖಚಿತಪಡಿಸಲು ಮತ್ತು ವ್ಯವಸ್ಥೆಗಳನ್ನು ಪೂರ್ಣಗೊಳಿಸಲು ಸ್ಥಿರವಾದ ಸಮಯ.",
        "muhurtham_best_3": "ಮೊದಲ ಸಮಯ ಸಾಧ್ಯವಾಗದಿದ್ದರೆ, ಶಾಂತವಾಗಿ ಕೆಲಸ ಮುಗಿಸಲು ಉತ್ತಮ ಪರ್ಯಾಯ ಸಮಯ.",
        "muhurtham_avoid": "ಅಂತಿಮ ನಿರ್ಧಾರಗಳನ್ನು ತೆಗೆದುಕೊಳ್ಳುವ ಬದಲು, ವಿವರಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ಅಥವಾ ದೈನಂದಿನ ಕೆಲಸಗಳಿಗೆ ಈ ಸಮಯವನ್ನು ಬಳಸಿ.",
        "muhurtham_tip": "ಅಗತ್ಯ ದಾಖಲೆಗಳು ಮತ್ತು ವಿವರಗಳನ್ನು ಹಿಂದಿನ ದಿನ ರಾತ್ರಿಯೇ ಸಿದ್ಧಪಡಿಸಿಕೊಂಡರೆ, ಆಯ್ಕೆ ಮಾಡಿದ ಸಮಯದಲ್ಲಿ ಗಡಿಬಿಡಿಯಿಲ್ಲದೆ ಮುಗಿಸಬಹುದು.",
        "daily_summary_calm": (
            "{city}ನಲ್ಲಿ ಇಂದು ಸ್ಥಿರ ಮತ್ತು ಪ್ರಾಯೋಗಿಕ ಗತಿಯಲ್ಲಿ ಮುಖ್ಯ ಕೆಲಸಗಳನ್ನು ಮುಂದುವರಿಸಲು ಉತ್ತಮ ದಿನ. "
            "ಕೆಳಗಿನ ಅನುಕೂಲಕರ ಸಮಯಗಳಲ್ಲಿ ಪ್ರಮುಖ ಮಾತುಕತೆಗಳನ್ನು ನಡೆಸಿ."
        ),
        "daily_summary_reflective": (
            "{city}ನಲ್ಲಿ ಇಂದು ಆತುರದ ನಿರ್ಧಾರಗಳಿಗಿಂತ ಚಿಂತನಶೀಲವಾಗಿ ಮುಂದುವರಿಯುವುದು ಉತ್ತಮ. "
            "ಪ್ರಮುಖ ಕೆಲಸಗಳನ್ನು ಕೆಳಗಿನ ಶಾಂತ ಸಮಯಗಳಲ್ಲಿ ಪೂರ್ಣಗೊಳಿಸಿ."
        ),
        "daily_best_1": "ಏಕಾಗ್ರತೆಯಿಂದ ಕೆಲಸ ಮಾಡಲು ಮತ್ತು ಪ್ರಮುಖ ಚರ್ಚೆಗಳಿಗೆ ಉತ್ತಮ ಸಮಯ.",
        "daily_best_2": "ಬಾಕಿ ಇರುವ ಕರೆಗಳು ಅಥವಾ ಯೋಜನೆಗಳನ್ನು ದೃಢೀಕರಿಸಲು ಸಹಾಯಕ ಸಮಯ.",
        "daily_avoid": "ಹೊಸ ಒಪ್ಪಂದಗಳ ಬದಲು ಟಿಪ್ಪಣಿಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ಅಥವಾ ಸಾಮಾನ್ಯ ಕೆಲಸಗಳಿಗೆ ಸೂಕ್ತ ಸಮಯ.",
        "daily_tip": "ಇಂದು ಒಂದು ಪ್ರಮುಖ ಆದ್ಯತೆಯನ್ನು ಆಯ್ಕೆ ಮಾಡಿ, ಉತ್ತಮ ಸಮಯದಲ್ಲಿ ನೆಮ್ಮದಿಯಿಂದ ಪೂರ್ಣಗೊಳಿಸಿ.",
        "daily_question_prefix": "ನಿಮ್ಮ ಪ್ರಶ್ನೆ (\"{question}\") ಕುರಿತು: ",
    },
    "Malayalam": {
        "muhurtham_summary": (
            "{city}-ൽ '{goal}' എന്നതിനായി വരുന്ന ദിവസങ്ങളിൽ ശാന്തവും അനുകൂലവുമായ സമയങ്ങളുണ്ട്. "
            "പ്രധാന കാര്യങ്ങൾ താഴെ നൽകിയിട്ടുള്ള നല്ല സമയങ്ങളിൽ പൂർത്തിയാക്കി, ഇടവേള സമയങ്ങൾ സാധാരണ തയ്യാറെടുപ്പുകൾക്കായി ഉപയോഗിക്കുക."
        ),
        "muhurtham_best_1": "പ്രധാന ചുവടുവെപ്പിനും രേഖകൾ പൂർത്തിയാക്കാനും സുഗമമായി തുടങ്ങാനും അനുയോജ്യമായ വ്യക്തമായ സമയം.",
        "muhurtham_best_2": "തുടർനടപടികൾക്കും പ്രധാന ക്രമീകരണങ്ങൾ ഉറപ്പിക്കാനും സ്ഥിരതയുള്ള സമയം.",
        "muhurtham_best_3": "ആദ്യ സമയം തിരക്കിലാണെങ്കിൽ ശാന്തമായി കാര്യം പൂർത്തിയാക്കാൻ മികച്ച ബദൽ സമയം.",
        "muhurtham_avoid": "അന്തിമ തീരുമാനങ്ങൾ എടുക്കുന്നതിനു പകരം, വിശദാംശങ്ങൾ പരിശോധിക്കാനും ദൈനംദിന കാര്യങ്ങൾക്കുമായി ഈ സമയം ഉപയോഗിക്കുക.",
        "muhurtham_tip": "ആവശ്യമായ രേഖകളും വിവരങ്ങളും തലേദിവസം തന്നെ തയ്യാറാക്കി വെച്ചാൽ തിരഞ്ഞെടുത്ത സമയത്ത് തിരക്കില്ലാതെ പൂർത്തിയാക്കാം.",
        "daily_summary_calm": (
            "{city}-ൽ ഇന്ന് സ്ഥിരതയോടെയും വ്യക്തതയോടെയും പ്രധാന കാര്യങ്ങൾ മുന്നോട്ട് കൊണ്ടുപോകാൻ നല്ല ദിവസമാണ്. "
            "താഴെ നൽകിയിട്ടുള്ള അനുകൂല സമയങ്ങളിൽ പ്രധാന സംഭാഷണങ്ങൾ നടത്തുക."
        ),
        "daily_summary_reflective": (
            "{city}-ൽ ഇന്ന് തിടുക്കപ്പെട്ട തീരുമാനങ്ങളേക്കാൾ ശാന്തമായ ആലോചനയാണ് നല്ലത്. "
            "പ്രധാന ജോലികൾ താഴെ പറയുന്ന നല്ല സമയങ്ങളിൽ ചെയ്യുക."
        ),
        "daily_best_1": "ശ്രദ്ധയോടെ ജോലി ചെയ്യാനും പ്രധാന സംഭാഷണങ്ങൾക്കും അടുത്ത ഘട്ടങ്ങൾ ആസൂത്രണം ചെയ്യാനും നല്ല സമയം.",
        "daily_best_2": "ബാക്കിയുള്ള കോളുകളോ പദ്ധതികളോ ഉറപ്പിക്കാൻ സഹായകമായ സമയം.",
        "daily_avoid": "പുതിയ കരാറുകൾക്ക് പകരം പഴയ കാര്യങ്ങൾ പരിശോധിക്കാനും സാധാരണ ജോലികൾക്കും ഉചിതമായ സമയം.",
        "daily_tip": "ഇന്ന് ഒരു പ്രധാന ലക്ഷ്യം തിരഞ്ഞെടുത്ത് അനുകൂല സമയത്ത് സമാധാനത്തോടെ പൂർത്തിയാക്കുക.",
        "daily_question_prefix": "നിങ്ങളുടെ ചോദ്യവുമായി (\"{question}\") ബന്ധപ്പെട്ട്: ",
    },
}


def _build_fallback_muhurtham(engine_data: dict[str, Any], language: Language) -> GuidancePayload:
    copy = _FALLBACK_COPY[language]
    city = engine_data["location"]["city"]
    goal = engine_data["goal"]

    best_tips = [copy["muhurtham_best_1"], copy["muhurtham_best_2"], copy["muhurtham_best_3"]]
    best_windows = [
        TimeWindow(
            date_label=item["date_label"],
            time_range=item["time_range"],
            guidance=best_tips[idx % len(best_tips)],
        )
        for idx, item in enumerate(engine_data.get("best_candidates", []))
    ]

    avoid_windows = [
        TimeWindow(
            date_label=item["date_label"],
            time_range=item["time_range"],
            guidance=copy["muhurtham_avoid"],
        )
        for item in engine_data.get("avoid_candidates", [])
    ]

    return GuidancePayload(
        summary=copy["muhurtham_summary"].format(city=city, goal=goal),
        best_windows=best_windows,
        avoid_windows=avoid_windows,
        practical_advice=copy["muhurtham_tip"],
        astrological_details=engine_data["technical_summary"],
    )


def _build_fallback_daily(engine_data: dict[str, Any], language: Language) -> GuidancePayload:
    copy = _FALLBACK_COPY[language]
    city = engine_data["location"]["city"]
    transits = engine_data.get("transits", {})
    question = engine_data.get("question", "")

    reflective = bool(transits.get("chandrashtama")) or not bool(transits.get("favorable_tara", True))
    base_summary = (
        copy["daily_summary_reflective"] if reflective else copy["daily_summary_calm"]
    ).format(city=city)
    if question:
        base_summary = copy["daily_question_prefix"].format(question=question) + base_summary

    best_tips = [copy["daily_best_1"], copy["daily_best_2"]]
    best_windows = [
        TimeWindow(
            date_label=item["date_label"],
            time_range=item["time_range"],
            guidance=best_tips[idx % len(best_tips)],
        )
        for idx, item in enumerate(engine_data.get("best_candidates", []))
    ]

    avoid_windows = [
        TimeWindow(
            date_label=item["date_label"],
            time_range=item["time_range"],
            guidance=copy["daily_avoid"],
        )
        for item in engine_data.get("avoid_candidates", [])
    ]

    return GuidancePayload(
        summary=base_summary,
        best_windows=best_windows,
        avoid_windows=avoid_windows,
        practical_advice=copy["daily_tip"],
        astrological_details=engine_data["technical_summary"],
    )


def explain_muhurtham(engine_data: dict[str, Any], language: Language) -> GuidanceResponse:
    """Explain verified Muhurtham windows using Gemini or the deterministic fallback."""
    gemini_result = _call_gemini(engine_data, language)
    source: Literal["gemini", "fallback"] = "gemini" if gemini_result is not None else "fallback"
    payload = gemini_result or _build_fallback_muhurtham(engine_data, language)

    return GuidanceResponse(
        **payload.model_dump(),
        source=source,
        location_label=engine_data["location"]["city"],
        timezone_label=engine_data["location"]["timezone"],
    )


def explain_daily_guidance(engine_data: dict[str, Any], language: Language) -> GuidanceResponse:
    """Explain verified natal + transit daily guidance using Gemini or the deterministic fallback."""
    gemini_result = _call_gemini(engine_data, language)
    source: Literal["gemini", "fallback"] = "gemini" if gemini_result is not None else "fallback"
    payload = gemini_result or _build_fallback_daily(engine_data, language)

    return GuidanceResponse(
        **payload.model_dump(),
        source=source,
        location_label=engine_data["location"]["city"],
        timezone_label=engine_data["location"]["timezone"],
    )
