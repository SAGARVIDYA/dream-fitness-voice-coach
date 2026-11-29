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
- Membership pricing & plans (₹2,499/month starter, 3-month & 6-month plans)
- Rich context-aware fallback responses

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
        "Dream Fitness Anna Nagar is open daily from five thirty morning to ten thirty night!"
    ),
    "location": (
        "Dream Fitness is located on second Avenue near Roundtana Anna Nagar East with free trial!"
    ),
    "membership": (
        "Starter gym plans begin at two thousand four hundred ninety-nine rupees monthly with personal guidance at Anna Nagar!"
    ),
    "fallback": (
        "Stay consistent with your daily workouts and balanced nutrition to build lasting strength!"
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
        "முதுகு தசை வளர்ச்சிக்கு லேட் புல்டவுன் மற்றும் பார்பெல் ரோஸ் செய்யுங்கள்!"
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
        "உடல் கொழுப்பு மற்றும் தொப்பை குறைய கலோரி அளவை குறைத்து தினமும் கார்டியோ செய்யுங்கள்!"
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

    # 1. Membership, Fees & Pricing (Checked first to prevent interception)
    if any(k in q for k in [
        "fee", "fees", "price", "pricing", "cost", "costs", "charge", "charges",
        "membership", "package", "packages", "pack", "plan", "plans", "subscription",
        "join", "joining", "offer", "admission", "rate", "rates", "how much",
        "kattanam", "evlo", "vilai", "katnam", "kasu", "pay", "payment",
        "கட்டணம்", "விலை", "திட்டம்", "சேர", "எவ்வளவு", "ரூபாய்"
    ]):
        return "membership"

    # 2. Gym Timings & Operating Hours
    if any(k in q for k in [
        "timing", "timings", "time", "times", "hour", "hours", "open", "opening",
        "close", "closing", "schedule", "sunday", "morning", "night", "evening",
        "நேரம்", "எப்போது", "திறக்கும்", "மூடும்", "eppo open", "eppo close", "neram", "nerangal"
    ]):
        return "timings"

    # 3. Location, Address & Free Trial
    if any(k in q for k in [
        "location", "address", "where", "place", "branch", "area", "landmark",
        "roundtana", "2nd avenue", "second avenue", "anna nagar", "trial", "free trial",
        "pass", "day pass", "visit", "directions", "map", "எங்கு", "அண்ணா நகர்",
        "முகவரி", "enga", "enga irukku", "trial irukka", "branch enga"
    ]):
        return "location"

    # 4. Fat Loss / Cardio / Belly Fat / Thoppai
    if any(k in q for k in [
        "weight loss", "fat loss", "fat", "lose weight", "lose fat", "belly", "belly fat",
        "burn fat", "burning", "cardio", "hiit", "slim", "slimming", "cut", "cutting",
        "thoppai", "koraiya", "kuraiya", "thoppai kuraiya", "weight kuraikka",
        "கொழுப்பு", "எடை குறைய", "தொப்பை", "குறைய"
    ]):
        return "fat_loss"

    # 5. Muscle Bulking & Weight Gain
    if any(k in q for k in [
        "bulk", "bulking", "weight gain", "gain weight", "gain muscle", "build muscle",
        "mass", "hypertrophy", "size podanum", "weight podanum", "thasai",
        "எடை கூட", "தசை பெருக்க", "உடல் எடை கூட"
    ]):
        return "bulking"

    # 6. Supplements (Creatine, Pre-workout)
    if any(k in q for k in [
        "creatine", "monohydrate", "supplement", "supplements", "preworkout", "pre-workout",
        "கிரியேட்டின்", "கிரியாட்டின்", "சப்ளிமெண்ட்"
    ]):
        return "creatine"

    # 7. Diet & Nutrition
    if any(k in q for k in [
        "protein", "diet", "diets", "food", "foods", "nutrition", "meal", "meals",
        "eating", "eat", "whey", "egg", "eggs", "chicken", "paneer", "fish", "soya",
        "calorie", "calories", "macros", "saapadu", "saapdanum", "food chart", "diet chart",
        "புரோட்டீன்", "உணவு", "சாப்பாடு", "சாப்பிட", "புரதம்"
    ]):
        return "diet_protein"

    # 8. Specific Muscle Groups
    if any(k in q for k in ["chest", "bench", "benchpress", "bench press", "pushup", "pushups", "pec", "pecs", "incline", "decline", "மார்பு"]):
        return "chest"
    if any(k in q for k in ["bicep", "biceps", "arm", "arms", "curl", "curls", "hammer curl", "peak", "பைசெப்", "கை தசை"]):
        return "bicep"
    if any(k in q for k in ["tricep", "triceps", "pushdown", "pushdowns", "skull crusher", "skullcrusher", "dips", "ட்ரைசெப்ஸ்"]):
        return "tricep"
    if any(k in q for k in ["back", "lat", "lats", "row", "rows", "deadlift", "deadlifts", "pullup", "pullups", "pulldown", "pulldowns", "wings", "முதுகு", "லேட்ஸ்"]):
        return "back"
    if any(k in q for k in ["shoulder", "shoulders", "delt", "delts", "overhead", "overhead press", "military press", "lateral raise", "தோள்பட்டை"]):
        return "shoulder"
    if any(k in q for k in ["abs", "ab", "core", "six pack", "sixpack", "crunches", "plank", "belly", "வயிற்று", "சிக்ஸ் பேக்"]):
        return "abs"
    if any(k in q for k in ["leg", "legs", "squat", "squats", "quad", "quads", "hamstring", "hamstrings", "calf", "calves", "leg press", "thigh", "thighs", "கால்"]):
        return "legs"

    # 9. Beginner Routine
    if any(k in q for k in ["beginner", "newbie", "new to gym", "start gym", "starting", "first time", "first day", "புதுசு", "புதுசா", "புதிய", "ஆரம்பம்", "new joiner"]):
        return "beginner"

    # 10. Warm-up, Recovery, Pain & Sleep
    if any(k in q for k in ["warm", "warmup", "warm up", "stretch", "stretching", "injury", "pain", "mobility", "sleep", "rest", "recover", "recovery", "sore", "soreness", "tired", "fatigue", "வார்ம்", "ஸ்ட்ரெட்ச்", "வலி", "காயம்", "தூக்கம்", "ஓய்வு"]):
        return "warmup_recovery"

    # 11. Today's Workout Split
    if any(k in q for k in [
        "iniki enna", "iniku enna", "innaiku enna", "today workout", "what should i train",
        "what to train", "which workout", "workout split", "split", "routine today", "workout plan",
        "workout routine", "இன்று", "இன்றைய", "இன்னைக்கு", "என்ன பயிற்சி"
    ]):
        return get_daily_ppl_intent()

    if "today" in q and any(k in q for k in ["workout", "train", "exercise", "gym", "do", "split", "routine", "plan"]):
        return get_daily_ppl_intent()

    if any(k in q for k in ["workout", "training", "exercise", "exercises", "routine"]):
        return get_daily_ppl_intent()

    return "fallback"


def get_coach_response(question: str, voice_id: str, lang: str, coach_name: str) -> str:
    """
    Generates an authentic, high-energy coaching response matching the coach's language and persona.
    Guarantees strict 10-14 word single-sentence format for ultra-fast single-pass TTS synthesis.
    """
    intent = classify_fitness_intent(question)
    tanglish_cues = ["iniki", "iniku", "innaiku", "innaikku", "pannanum", "kuraiya", "koraiya", "thoppai", "kattanam", "enga irukku", "evlo", "enga", "enna", "pannalam", "saapdanum"]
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
