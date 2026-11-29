"""
app/coach.py - Production Fitness Coach Response Generator for Dream Fitness Anna Nagar.

Provides comprehensive, specific bilingual (English, Tamil, and Tanglish) coaching advice for:
- Today's workout / PPL split (dynamically routed by day of week)
- Specific body parts (Chest, Bicep, Tricep, Back, Shoulder, Abs/Core, Legs)
- Supplements & Diet (Creatine, Protein, Bulking, Fat Loss)
- Beginner routine & form
- Warm-up & Recovery
- Gym timings (5:30 AM to 10:30 PM)
- Anna Nagar 2nd Avenue location & Free Trial
- Membership pricing & plans
- Smart fallback responses

CRITICAL CONSTRAINTS:
1. Every response is strictly 1 single sentence of 10 to 14 words.
2. Zero mid-sentence periods so chunk_text() runs in exactly 1 single fast pass.
"""

from datetime import datetime
import re
from typing import Dict, Optional


# -----------------------------------------------------------------------------
# Static Bilingual Knowledge Base (Strictly 10-14 Words, 1 Single Sentence)
# -----------------------------------------------------------------------------

RESPONSES_EN: Dict[str, str] = {
    "push_day": (
        "Today is push day with bench press overhead press and tricep pushdowns!"
    ),
    "pull_day": (
        "Today is pull day with lat pulldowns barbell rows and bicep curls!"
    ),
    "leg_day": (
        "Today is leg day with barbell squats leg press and calf raises!"
    ),
    "rest_day": (
        "Sunday is active recovery with light mobility stretching and great hydration!"
    ),
    "chest": (
        "Build your chest with flat barbell bench press and incline dumbbell presses!"
    ),
    "bicep": (
        "Grow bigger biceps with strict barbell curls and incline dumbbell hammer curls!"
    ),
    "tricep": (
        "Target your triceps with rope cable pushdowns and heavy skull crushers!"
    ),
    "back": (
        "Build a wide back with wide lat pulldowns and bent over barbell rows!"
    ),
    "shoulder": (
        "Build broad shoulders with seated dumbbell overhead presses and lateral raises!"
    ),
    "abs": (
        "Carve your abs with hanging leg raises and weighted cable crunches!"
    ),
    "legs": (
        "Power your legs with heavy barbell back squats and Bulgarian split squats!"
    ),
    "diet_protein": (
        "Eat two grams of protein per kilo from eggs chicken and paneer!"
    ),
    "creatine": (
        "Take three to five grams of creatine monohydrate daily with plenty of water!"
    ),
    "bulking": (
        "Eat in a moderate calorie surplus with high protein and progressive heavy lifting!"
    ),
    "fat_loss": (
        "Maintain a clean calorie deficit with high protein and twenty minutes of cardio!"
    ),
    "beginner": (
        "Start with three full body workouts weekly mastering proper form and core breathing!"
    ),
    "warmup_recovery": (
        "Do five minutes of dynamic stretching before lifting and get eight hours sleep!"
    ),
    "timings": (
        "Dream Fitness Anna Nagar is open daily from five thirty morning to ten thirty!"
    ),
    "location": (
        "Dream Fitness Anna Nagar is located on second Avenue near Roundtana with free trial!"
    ),
    "membership": (
        "Starter plans begin at two thousand four hundred ninety-nine rupees monthly with personal guidance!"
    ),
    "fallback": (
        "Stay consistent with your daily workouts and reach out to our coaches anytime!"
    ),
}

RESPONSES_TA: Dict[str, str] = {
    "push_day": (
        "இன்று புஷ் டே பெஞ்ச் பிரஸ் மற்றும் ட்ரைசெப்ஸ் மூன்று செட்கள் செய்யுங்கள்!"
    ),
    "pull_day": (
        "இன்று புல் டே லேட் புல்டவுன் மற்றும் பைசெப் கர்ல்ஸ் மூன்று செட்கள் போடுங்கள்!"
    ),
    "leg_day": (
        "இன்று லெக் டே பார்பெல் ஸ்குவாட்ஸ் மற்றும் லெக் பிரஸ் தீவிரமாக செய்யுங்கள்!"
    ),
    "rest_day": (
        "ஞாயிறு முழு ஓய்வு நாள் மிதமான ஸ்ட்ரெட்சிங் செய்து உடலை நன்றாக ஆசுவாசப்படுத்துங்கள்!"
    ),
    "chest": (
        "மார்பு தசை வளர்ச்சிக்கு பிளாட் பெஞ்ச் பிரஸ் மற்றும் டம்பெல் பிரஸ் செய்யுங்கள்!"
    ),
    "bicep": (
        "பெரிய பைசெப்ஸ் வளர பார்பெல் கர்ல்ஸ் மற்றும் ஹேமர் கர்ல்ஸ் மூன்று செட்கள் செய்யுங்கள்!"
    ),
    "tricep": (
        "ட்ரைசெப்ஸ் தசைக்கு கேபிள் புஷ் டவுன் மற்றும் ஸ்கல் கிரஷர் தீவிரமாக செய்யுங்கள்!"
    ),
    "back": (
        "முதுகு தசை வளர்ச்சிக்கு லேட் புல்டவுன் மற்றும் பார்பெல் ரோஸ் மூன்று செட்கள் செய்யுங்கள்!"
    ),
    "shoulder": (
        "தோள்பட்டை தசை வலிமைக்கு டம்பெல் ஓவர்ஹெட் பிரஸ் மற்றும் லேட்டரல் ரைசஸ் செய்யுங்கள்!"
    ),
    "abs": (
        "வயிற்று தசை மற்றும் சிக்ஸ் பேக்கிற்கு லெக் ரைசஸ் மற்றும் பிளாங்க் செய்யுங்கள்!"
    ),
    "legs": (
        "கால் தசை வலிமைக்கு பார்பெல் ஸ்குவாட்ஸ் மற்றும் லெக் பிரஸ் தீவிரமாக செய்யுங்கள்!"
    ),
    "diet_protein": (
        "முட்டை சிக்கன் மற்றும் பன்னீர் மூலம் தேவையான தினசரி புரோட்டீன் உணவை எடுங்கள்!"
    ),
    "creatine": (
        "தினமும் ஐந்து கிராம் கிரியேட்டின் மோனோஹைட்ரேட் உணவோடு எடுத்து அதிக தண்ணீர் குடியுங்கள்!"
    ),
    "bulking": (
        "எடை அதிகரிக்க ஆரோக்கியமான கூடுதல் கலோரி உணவுகளோடு அதிக எடை தூக்கி பயிற்சி செய்யுங்கள்!"
    ),
    "fat_loss": (
        "உடல் கொழுப்பு குறைய கலோரி அளவை குறைத்து தினமும் இருபது நிமிடம் கார்டியோ செய்யுங்கள்!"
    ),
    "beginner": (
        "ஆரம்பத்தில் வாரம் மூன்று நாட்கள் அடிப்படை உடற்பயிற்சிகளை சரியான முறையில் செய்ய பழகுங்கள்!"
    ),
    "warmup_recovery": (
        "பயிற்சிக்கு முன் ஐந்து நிமிடம் ஸ்ட்ரெட்சிங் செய்து தினமும் எட்டு மணி நேரம் தூங்குங்கள்!"
    ),
    "timings": (
        "ட்ரீம் ஃபிட்னஸ் அண்ணா நகர் தினமும் காலை ஐந்து முப்பது முதல் இரவு பத்து முப்பது வரை செயல்படுகிறது!"
    ),
    "location": (
        "ட்ரீம் ஃபிட்னஸ் அண்ணா நகர் ரவுண்டானா அருகில் இரண்டாவது அவென்யூவில் இலவச ட்ரையலுடன் அமைந்துள்ளது!"
    ),
    "membership": (
        "தொடக்க உடற்பயிற்சி திட்டம் மாதம் இரண்டாயிரத்து நானூற்று தொண்ணூற்றொன்பது ரூபாய் மட்டுமே அண்ணா நகரில்!"
    ),
    "fallback": (
        "விடாமுயற்சியுடன் தொடர்ந்து உடற்பயிற்சி செய்யுங்கள் எங்கள் அண்ணா நகர் பயிற்சியாளர்களை எப்போது வேண்டுமானாலும் அணுகுங்கள்!"
    ),
}


def get_daily_ppl_intent(dt: Optional[datetime] = None) -> str:
    """
    Returns today's PPL split intent based on day of week:
    Monday (0), Thursday (3) -> Push Day
    Tuesday (1), Friday (4) -> Pull Day
    Wednesday (2), Saturday (5) -> Legs Day
    Sunday (6) -> Rest & Active Recovery Day
    """
    if dt is None:
        dt = datetime.now()
    weekday = dt.weekday()
    if weekday in (0, 3):
        return "push_day"
    elif weekday in (1, 4):
        return "pull_day"
    elif weekday in (2, 5):
        return "leg_day"
    else:
        return "rest_day"


def classify_fitness_intent(question: str) -> str:
    """
    Classifies user inquiry into fitness intent categories using multilingual pattern matching.
    Supports natural English, Tamil, and Tanglish queries.
    """
    q = question.lower().strip()

    # 1. Beginner Routine & Getting Started
    if any(k in q for k in [
        "beginner", "newbie", "new to gym", "start gym", "start panna",
        "first day", "புதுசு", "புதுசா", "புதிய", "ஆரம்பம்"
    ]):
        return "beginner"

    # 2. Fat Loss / Cardio / Belly Fat (check before specific anatomy)
    if any(k in q for k in [
        "fat loss", "weight loss", "lose weight", "belly fat", "burn fat", "cut", "cutting",
        "cardio", "hiit", "slim", "கொழுப்பு குறைய", "எடை குறைய", "koraiya", "kuraiya",
        "thoppai kuraiya", "weight loss-ku"
    ]):
        return "fat_loss"

    # 3. Specific Body Parts
    if any(k in q for k in ["chest", "bench", "pushup", "pec", "pecs", "மார்பு"]):
        return "chest"
    if any(k in q for k in ["bicep", "biceps", "curl", "curls", "பைசெப்"]):
        return "bicep"
    if any(k in q for k in ["tricep", "triceps", "pushdown", "skull crusher", "ட்ரைசெப்ஸ்"]):
        return "tricep"
    if any(k in q for k in ["back", "lat", "lats", "deadlift", "row", "rows", "முதுகு", "லேட்ஸ்"]):
        return "back"
    if any(k in q for k in ["shoulder", "shoulders", "delt", "delts", "overhead", "தோள்பட்டை"]):
        return "shoulder"
    if any(k in q for k in ["abs", "core", "six pack", "sixpack", "belly", "தொப்பை", "சிக்ஸ்"]):
        return "abs"
    if any(k in q for k in ["leg", "legs", "quad", "quads", "hamstring", "calf", "calves", "squat", "squats", "கால்"]):
        return "legs"

    # 4. Today's Workout / PPL Split
    if any(k in q for k in [
        "iniki enna", "iniku enna", "innaiku enna", "today workout", "what should i train",
        "what to train", "which workout", "workout split", "split", "routine today",
        "இன்று", "இன்றைய", "இன்னைக்கு"
    ]):
        return get_daily_ppl_intent()

    if "today" in q and any(k in q for k in ["workout", "train", "exercise", "gym", "do", "split", "routine", "plan"]):
        return get_daily_ppl_intent()

    if any(k in q for k in ["iniki", "iniku", "innaiku", "innaikku", "enna pannanum"]):
        if not any(k in q for k in ["weight", "fat", "loss", "diet", "protein"]):
            return get_daily_ppl_intent()

    # 5. Gym Timings & Operating Hours
    if any(k in q for k in [
        "timing", "timings", "open", "close", "hour", "hours", "opening", "closing",
        "நேரம்", "எப்போது", "opening time", "closing time", "eppo open", "eppo close"
    ]):
        return "timings"

    # 6. Location, Address & Free Trial
    if any(k in q for k in [
        "location", "address", "where", "2nd avenue", "roundtana", "trial", "free trial",
        "எங்கு", "அண்ணா நகர்", "முகவரி", "enga irukku", "enga", "trial irukka"
    ]):
        return "location"

    # 7. Membership, Fees & Pricing
    if any(k in q for k in [
        "price", "fee", "fees", "cost", "membership", "plan", "package", "join", "offer",
        "கட்டணம்", "விலை", "திட்டம்", "சேர", "kattanam", "evlo", "fees evlo"
    ]):
        return "membership"

    # 8. Supplements (Creatine, Whey, Protein)
    if any(k in q for k in ["creatine", "supplement", "கிரியேட்டின்", "கிரியாட்டின்"]):
        return "creatine"

    # 9. Diet & Nutrition (Word boundary check for English 'eat' to avoid false positives like 'weather')
    if re.search(r"\b(eat|eating|food|foods|diet|diets|protein|whey|egg|eggs|chicken|paneer|saapadu|saapdanum)\b", q) or any(k in q for k in ["புரோட்டீன்", "உணவு", "சாப்பாடு", "சாப்பிட"]):
        return "diet_protein"

    # 10. Bulking & Weight Gain
    if any(k in q for k in [
        "bulk", "bulking", "weight gain", "gain weight", "தசை பெருக்க", "எடை கூட",
        "size podanum", "weight podanum", "muscle valara"
    ]):
        return "bulking"

    # 11. Warm-up, Recovery, Pain & Sleep
    if any(k in q for k in [
        "warm", "stretch", "injury", "pain", "mobility", "sleep", "rest", "recover",
        "sore", "tired", "doms", "fatigue", "வார்ம்", "ஸ்ட்ரெட்ச்", "வலி", "காயம்",
        "தூக்கம்", "ஓய்வு", "vali"
    ]):
        return "warmup_recovery"

    # 12. Smart Fallback for general inquiries
    return "fallback"


def get_coach_response(question: str, voice_id: str, lang: str, coach_name: str) -> str:
    """
    Generates an authentic, high-energy coaching response matching the coach's language and persona.
    Guarantees strict 10-14 word single-sentence format for ultra-fast single-pass TTS synthesis.
    """
    intent = classify_fitness_intent(question)
    tanglish_cues = ["iniki", "iniku", "innaiku", "innaikku", "pannanum", "kuraiya", "koraiya", "thoppai", "kattanam", "enga irukku", "evlo"]
    has_tanglish = any(cue in question.lower() for cue in tanglish_cues)
    has_tamil_script = any("\u0B80" <= c <= "\u0BFF" for c in question)
    is_tamil = (
        lang.lower().startswith("ta")
        or "ta" in voice_id.lower()
        or has_tamil_script
        or has_tanglish
    )

    responses = RESPONSES_TA if is_tamil else RESPONSES_EN
    answer = responses.get(intent, responses["fallback"])

    # Strip any [Coach Name]: prefix header if present
    answer = re.sub(r"^\[.*?\]:\s*", "", answer).strip()
    return answer
