/**
 * frontend/src/services/localCoach.js
 * 
 * Instant Client-Side Knowledge Base & Smart Intent Classifier for Dream Fitness Anna Nagar.
 * Covers English, Tamil Unicode (தமிழ்), and Tanglish phonetic spellings across all workout splits,
 * body parts, nutrition, supplements, gym timings, pricing, and locations.
 */

export const RESPONSES_EN = {
  push_day: "Today is push day! Warm up your shoulders, then hit bench press, incline dumbbell press, overhead press, and tricep rope pushdowns.",
  pull_day: "Today is pull day! Focus on lat pulldowns, chest-supported dumbbell rows, face pulls, and strict bicep curls.",
  leg_day: "Today is leg day! Build explosive power with barbell back squats, leg press, Romanian deadlifts, and seated calf raises.",
  rest_day: "Sunday is active recovery! Focus on gentle mobility stretching, 20 minutes light walking, and optimal hydration.",
  chest: "For chest thickness, do 4 sets of flat barbell bench press followed by incline dumbbell presses and cable chest flyes.",
  bicep: "For peaked biceps, perform strict standing barbell curls, incline dumbbell curls with supination, and heavy hammer curls.",
  tricep: "Target the triceps horseshoe with overhead rope extensions, cable pushdowns, and close-grip bench presses.",
  back: "Build a wide V-taper with wide-grip lat pulldowns, barbell bent-over rows, and heavy seated cable rows.",
  shoulder: "For broad 3D shoulders, execute seated overhead dumbbell presses, cable lateral raises, and rear delt reverse flyes.",
  abs: "Sculpt your core with hanging leg raises, weighted cable woodchoppers, and 60-second forearm planks.",
  legs: "Strengthen your lower body with deep barbell squats, Bulgarian split squats, and lying hamstring curls.",
  diet_protein: "Aim for 1.8 to 2.2 grams of protein per kilogram of body weight from eggs, chicken breast, paneer, and whey protein.",
  creatine: "Take 3 to 5 grams of creatine monohydrate daily with water or juice. Consistency matters more than timing.",
  bulking: "For clean bulking, maintain a 300 to 500 calorie surplus, lift progressively heavier weights, and prioritize 8 hours of sleep.",
  fat_loss: "For rapid fat loss, maintain a clean 400-calorie deficit, keep daily protein high, and add 20 minutes of post-workout HIIT cardio.",
  beginner: "Welcome to Dream Fitness! Start with 3 full-body sessions weekly mastering squats, presses, and rows before lifting heavy.",
  warmup_recovery: "Perform 5 minutes of dynamic stretching before lifting, foam roll tight muscles, and ensure 8 hours of quality sleep.",
  timings: "Dream Fitness Anna Nagar is open daily Monday to Saturday from 5:30 AM to 10:30 PM, and Sunday from 6:00 AM to 1:00 PM.",
  location: "Dream Fitness is located on 2nd Avenue, Anna Nagar East, near Roundtana, Chennai. Walk in anytime for a Free Trial pass!",
  membership: "Starter gym memberships begin at ₹2,499/month, with special 3-month, 6-month, and annual packages including trainer guidance.",
  fallback: "Stay consistent with your daily workouts and balanced nutrition! Ask any of our 10 Anna Nagar coaches for guidance.",
};

export const RESPONSES_TA = {
  push_day: "இன்று புஷ் டே! பெஞ்ச் பிரஸ், இன்க்லைன் டம்பெல் பிரஸ் மற்றும் ட்ரைசெப்ஸ் மூன்று செட்கள் செய்யுங்கள்!",
  pull_day: "இன்று புல் டே! லேட் புல்டவுன், பார்பெல் ரோஸ் மற்றும் பைசெப் கர்ல்ஸ் மூன்று செட்கள் தீவிரமாக போடுங்கள்!",
  leg_day: "இன்று லெக் டே! பார்பெல் ஸ்குவாட்ஸ், லெக் பிரஸ் மற்றும் காஃப் ரைசஸ் செய்து கால் தசைகளை வலுப்படுத்துங்கள்!",
  rest_day: "ஞாயிறு முழு ஓய்வு நாள்! உடலை நன்றாக ஆசுவாசப்படுத்தி மிதமான ஸ்ட்ரெட்சிங் மற்றும் அதிக தண்ணீர் குடியுங்கள்!",
  chest: "மார்பு தசை வளர்ச்சிக்கு பிளாட் பெஞ்ச் பிரஸ், இன்க்லைன் டம்பெல் பிரஸ் மற்றும் கேபிள் ஃபிளைஸ் செய்யுங்கள்!",
  bicep: "பெரிய பைசெப்ஸ் உருவாவதற்கு பார்பெல் கர்ல்ஸ் மற்றும் இன்க்லைன் ஹேமர் கர்ல்ஸ் மூன்று செட்கள் செய்யுங்கள்!",
  tricep: "ட்ரைசெப்ஸ் தசைக்கு ரோப் புஷ் டவுன் மற்றும் ஸ்கல் கிரஷர் பயிற்சிகளை சீரான வேகத்தில் செய்யுங்கள்!",
  back: "முதுகு தசை அகலமாக வளர லேட் புல்டவுன் மற்றும் பார்பெல் பெண்ட்-ஓவர் ரோஸ் மூன்று செட்கள் செய்யுங்கள்!",
  shoulder: "தோள்பட்டை தசைக்கு டம்பெல் ஓவர்ஹெட் பிரஸ் மற்றும் லேட்டரல் ரைசஸ் சிறந்த பலனை தரும்!",
  abs: "வயிற்று தசை மற்றும் சிக்ஸ் பேக்கிற்கு லெக் ரைசஸ் மற்றும் ஒரு நிமிடம் பிளாங்க் பயிற்சி செய்யுங்கள்!",
  legs: "கால் தசை வலிமைக்கு பார்பெல் ஸ்குவாட்ஸ் மற்றும் பல்கேரியன் ஸ்பிளிட் ஸ்குவாட்ஸ் செய்யுங்கள்!",
  diet_protein: "முட்டை, சிக்கன், பன்னீர் மற்றும் வே புரோட்டீன் மூலம் உடல் எடைக்கு ஏற்ப தேவையான புரதச்சத்தை எடுங்கள்!",
  creatine: "தினமும் ஐந்து கிராம் கிரியேட்டின் மோனோஹைட்ரேட் போதுமான தண்ணீருடன் தவறாமல் எடுத்துக்கொள்ளுங்கள்!",
  bulking: "எடை மற்றும் தசை அதிகரிக்க ஆரோக்கியமான கூடுதல் கலோரி உணவுகளோடு அதிக எடை தூக்கி பயிற்சி செய்யுங்கள்!",
  fat_loss: "கொழுப்பு குறைய கலோரி அளவை குறைத்து, புரதத்தை அதிகப்படுத்தி தினமும் இருபது நிமிடம் கார்டியோ செய்யுங்கள்!",
  beginner: "ட்ரீம் ஃபிட்னஸுக்கு வரவேற்கிறோம்! வாரம் மூன்று நாட்கள் எளிய பயிற்சிகளோடு சரியான ஃபார்மில் உடற்பயிற்சியை தொடங்குங்கள்!",
  warmup_recovery: "பயிற்சிக்கு முன் ஐந்து நிமிடம் வார்ம்-அப் செய்து, தினமும் எட்டு மணி நேரம் நல்ல தூக்கம் உறுதி செய்யுங்கள்!",
  timings: "ட்ரீம் ஃபிட்னஸ் அண்ணா நகர் தினமும் காலை 5:30 முதல் இரவு 10:30 வரை செயல்படுகிறது!",
  location: "ட்ரீம் ஃபிட்னஸ் அண்ணா நகர் ரவுண்டானா அருகில் இரண்டாவது அவென்யூவில் இலவச ட்ரையலுடன் அமைந்துள்ளது!",
  membership: "தொடக்க உடற்பயிற்சி கட்டணம் மாதம் ₹2,499 மட்டுமே! மூன்று மற்றும் ஆறு மாத சிறப்பு சலுகைகள் அண்ணா நகரில் உள்ளன!",
  fallback: "விடாமுயற்சியுடன் தொடர்ந்து உடற்பயிற்சி செய்யுங்கள்! எங்கள் அண்ணா நகர் பயிற்சியாளர்களை எப்போது வேண்டுமானாலும் அணுகுங்கள்!",
};

export function getDailyPPLIntent(date = new Date()) {
  const day = date.getDay(); // 0 is Sunday, 1 is Monday ...
  if (day === 1 || day === 4) return 'push_day'; // Mon, Thu
  if (day === 2 || day === 5) return 'pull_day'; // Tue, Fri
  if (day === 3 || day === 6) return 'leg_day';  // Wed, Sat
  return 'rest_day';                             // Sunday
}

export function classifyIntent(question) {
  const q = String(question || '').toLowerCase().trim();

  // 1. Membership / Fees / Cost / Plans (Checked first to avoid generic intercepts)
  if (/fee|fees|price|pricing|cost|costs|charge|charges|membership|pack|package|packages|plan|plans|subscription|join|joining|offer|admission|rate|rates|how much|kattanam|evlo|vilai|katnam|kasu|pay|payment|ரூபாய்|கட்டணம்|விலை|திட்டம்|சேர|எவ்வளவு/.test(q)) {
    return 'membership';
  }

  // 2. Gym Timings / Hours / Open / Close
  if (/timing|timings|time|times|hour|hours|open|opening|close|closing|schedule|sunday|morning|night|evening|நேரம்|எப்போது|திறக்கும்|மூடும்|eppo open|eppo close|neram|nerangal/.test(q)) {
    return 'timings';
  }

  // 3. Location / Address / Anna Nagar / Trial
  if (/location|address|where|place|branch|area|landmark|roundtana|2nd avenue|second avenue|anna nagar|trial|free trial|pass|day pass|visit|directions|map|எங்கு|அண்ணா நகர்|முகவரி|enga|enga irukku|trial irukka|branch enga/.test(q)) {
    return 'location';
  }

  // 4. Weight loss / Fat loss / Belly fat / Thoppai
  if (/weight loss|fat loss|fat|lose weight|lose fat|belly|belly fat|burn fat|burning|cardio|hiit|slim|slimming|cut|cutting|thoppai|koraiya|kuraiya|thoppai kuraiya|weight kuraikka|கொழுப்பு|எடை குறைய|தொப்பை|குறைய/.test(q)) {
    return 'fat_loss';
  }

  // 5. Weight Gain / Bulking / Muscle Building
  if (/bulk|bulking|weight gain|gain weight|gain muscle|build muscle|mass|hypertrophy|size podanum|weight podanum|thasai|எடை கூட|தசை பெருக்க|உடல் எடை கூட/.test(q)) {
    return 'bulking';
  }

  // 6. Creatine / Supplements
  if (/creatine|monohydrate|supplement|supplements|preworkout|pre-workout|கிரியேட்டின்|கிரியாட்டின்|சப்ளிமெண்ட்/.test(q)) {
    return 'creatine';
  }

  // 7. Diet / Protein / Nutrition / Food
  if (/protein|diet|diets|food|foods|nutrition|meal|meals|nutrition plan|eating|eat|whey|egg|eggs|chicken|paneer|fish|soya|calorie|calories|macros|saapadu|saapdanum|food chart|diet chart|புரோட்டீன்|உணவு|சாப்பாடு|சாப்பிட|புரதம்/.test(q)) {
    return 'diet_protein';
  }

  // 8. Specific Muscle Groups & Workouts
  if (/chest|bench|benchpress|bench press|pushup|pushups|pec|pecs|incline|decline|மார்பு/.test(q)) {
    return 'chest';
  }
  if (/bicep|biceps|arm|arms|curl|curls|hammer curl|peak|பைசெப்|கை தசை/.test(q)) {
    return 'bicep';
  }
  if (/tricep|triceps|pushdown|pushdowns|skull crusher|skullcrusher|dips|ட்ரைசெப்ஸ்/.test(q)) {
    return 'tricep';
  }
  if (/back|lat|lats|row|rows|deadlift|deadlifts|pullup|pullups|pulldown|pulldowns|wings|முதுகு|லேட்ஸ்/.test(q)) {
    return 'back';
  }
  if (/shoulder|shoulders|delt|delts|overhead|overhead press|military press|lateral raise|தோள்பட்டை/.test(q)) {
    return 'shoulder';
  }
  if (/abs|ab|core|six pack|sixpack|crunches|plank|belly|வயிற்று|சிக்ஸ் பேக்/.test(q)) {
    return 'abs';
  }
  if (/leg|legs|squat|squats|quad|quads|hamstring|hamstrings|calf|calves|leg press|thigh|thighs|கால்/.test(q)) {
    return 'legs';
  }

  // 9. Beginner Advice
  if (/beginner|newbie|new to gym|start gym|starting|first time|first day|புதுசு|புதுசா|புதிய|ஆரம்பம்|new joiner/.test(q)) {
    return 'beginner';
  }

  // 10. Warm-up, Pain, Recovery
  if (/warm|warmup|warm up|stretch|stretching|injury|pain|mobility|sleep|rest|recover|recovery|sore|soreness|tired|fatigue|வார்ம்|ஸ்ட்ரெட்ச்|வலி|காயம்|தூக்கம்|ஓய்வு/.test(q)) {
    return 'warmup_recovery';
  }

  // 11. Daily Workout Split
  if (/iniki enna|iniku enna|innaiku enna|today workout|what to train|what should i train|workout split|split|routine today|workout plan|workout routine|இன்று|இன்றைய|இன்னைக்கு|என்ன பயிற்சி/.test(q)) {
    return getDailyPPLIntent();
  }
  if (q.includes('today') && /workout|train|exercise|gym|do|split|routine|plan/.test(q)) {
    return getDailyPPLIntent();
  }
  if (/workout|training|exercise|exercises|routine/.test(q)) {
    return getDailyPPLIntent();
  }

  return 'fallback';
}

export function getLocalCoachReply(question, coach) {
  const intent = classifyIntent(question);
  const qLower = String(question || '').toLowerCase();
  
  const tanglishCues = ['iniki', 'iniku', 'innaiku', 'pannanum', 'kuraiya', 'koraiya', 'thoppai', 'kattanam', 'evlo', 'enga', 'enna', 'pannalam', 'kudikanum', 'saapdanum'];
  const hasTanglish = tanglishCues.some(c => qLower.includes(c));
  const hasTamilScript = /[\u0B80-\u0BFF]/.test(question);
  const isTamil = coach.lang === 'ta' || hasTamilScript || hasTanglish;

  const dictionary = isTamil ? RESPONSES_TA : RESPONSES_EN;
  const reply = dictionary[intent] || dictionary.fallback;

  return {
    intent,
    isTamil,
    text: reply,
    coachName: coach.name,
    role: coach.role,
  };
}
