/**
 * frontend/src/services/localCoach.js
 * 
 * Instant Client-Side Knowledge Base & Intent Classifier for Dream Fitness Anna Nagar.
 * Used for zero-latency instant replies and seamless fallback when Space is waking up.
 */

export const RESPONSES_EN = {
  push_day: "Today is push day with bench press overhead press and tricep pushdowns!",
  pull_day: "Today is pull day with lat pulldowns barbell rows and bicep curls!",
  leg_day: "Today is leg day with barbell squats leg press and calf raises!",
  rest_day: "Sunday is active recovery with light mobility stretching and great hydration!",
  chest: "Build your chest with flat barbell bench press and incline dumbbell presses!",
  bicep: "Grow bigger biceps with strict barbell curls and incline dumbbell hammer curls!",
  tricep: "Target your triceps with rope cable pushdowns and heavy skull crushers!",
  back: "Build a wide back with wide lat pulldowns and bent over barbell rows!",
  shoulder: "Build broad shoulders with seated dumbbell overhead presses and lateral raises!",
  abs: "Carve your abs with hanging leg raises and weighted cable crunches!",
  legs: "Power your legs with heavy barbell back squats and Bulgarian split squats!",
  diet_protein: "Eat two grams of protein per kilo from eggs chicken and paneer!",
  creatine: "Take three to five grams of creatine monohydrate daily with plenty of water!",
  bulking: "Eat in a moderate calorie surplus with high protein and progressive heavy lifting!",
  fat_loss: "Maintain a clean calorie deficit with high protein and twenty minutes of cardio!",
  beginner: "Start with three full body workouts weekly mastering proper form and core breathing!",
  warmup_recovery: "Do five minutes of dynamic stretching before lifting and get eight hours sleep!",
  timings: "Dream Fitness Anna Nagar is open daily from five thirty morning to ten thirty night!",
  location: "Dream Fitness Anna Nagar is located on second Avenue near Roundtana with free trial!",
  membership: "Starter plans begin at two thousand four hundred ninety-nine rupees monthly with personal guidance!",
  fallback: "Stay consistent with your daily workouts and reach out to our Anna Nagar coaches anytime!",
};

export const RESPONSES_TA = {
  push_day: "இன்று புஷ் டே பெஞ்ச் பிரஸ் மற்றும் ட்ரைசெப்ஸ் மூன்று செட்கள் செய்யுங்கள்!",
  pull_day: "இன்று புல் டே லேட் புல்டவுன் மற்றும் பைசெப் கர்ல்ஸ் மூன்று செட்கள் போடுங்கள்!",
  leg_day: "இன்று லெக் டே பார்பெல் ஸ்குவாட்ஸ் மற்றும் லெக் பிரஸ் தீவிரமாக செய்யுங்கள்!",
  rest_day: "ஞாயிறு முழு ஓய்வு நாள் மிதமான ஸ்ட்ரெட்சிங் செய்து உடலை நன்றாக ஆசுவாசப்படுத்துங்கள்!",
  chest: "மார்பு தசை வளர்ச்சிக்கு பிளாட் பெஞ்ச் பிரஸ் மற்றும் டம்பெல் பிரஸ் செய்யுங்கள்!",
  bicep: "பெரிய பைசெப்ஸ் வளர பார்பெல் கர்ல்ஸ் மற்றும் ஹேமர் கர்ல்ஸ் மூன்று செட்கள் செய்யுங்கள்!",
  tricep: "ட்ரைசெப்ஸ் தசைக்கு கேபிள் புஷ் டவுன் மற்றும் ஸ்கல் கிரஷர் தீவிரமாக செய்யுங்கள்!",
  back: "முதுகு தசை வளர்ச்சிக்கு லேட் புல்டவுன் மற்றும் பார்பெல் ரோஸ் மூன்று செட்கள் செய்யுங்கள்!",
  shoulder: "தோள்பட்டை தசை வலிமைக்கு டம்பெல் ஓவர்ஹெட் பிரஸ் மற்றும் லேட்டரல் ரைசஸ் செய்யுங்கள்!",
  abs: "வயிற்று தசை மற்றும் சிக்ஸ் பேக்கிற்கு லெக் ரைசஸ் மற்றும் பிளாங்க் செய்யுங்கள்!",
  legs: "கால் தசை வலிமைக்கு பார்பெல் ஸ்குவாட்ஸ் மற்றும் லெக் பிரஸ் தீவிரமாக செய்யுங்கள்!",
  diet_protein: "முட்டை சிக்கன் மற்றும் பன்னீர் மூலம் தேவையான தினசரி புரோட்டீன் உணவை எடுங்கள்!",
  creatine: "தினமும் ஐந்து கிராம் கிரியேட்டின் மோனோஹைட்ரேட் உணவோடு எடுத்து அதிக தண்ணீர் குடியுங்கள்!",
  bulking: "எடை அதிகரிக்க ஆரோக்கியமான கூடுதல் கலோரி உணவுகளோடு அதிக எடை தூக்கி பயிற்சி செய்யுங்கள்!",
  fat_loss: "உடல் கொழுப்பு குறைய கலோரி அளவை குறைத்து தினமும் இருபது நிமிடம் கார்டியோ செய்யுங்கள்!",
  beginner: "ஆரம்பத்தில் வாரம் மூன்று நாட்கள் அடிப்படை உடற்பயிற்சிகளை சரியான முறையில் செய்ய பழகுங்கள்!",
  warmup_recovery: "பயிற்சிக்கு முன் ஐந்து நிமிடம் ஸ்ட்ரெட்சிங் செய்து தினமும் எட்டு மணி நேரம் தூங்குங்கள்!",
  timings: "ட்ரீம் ஃபிட்னஸ் அண்ணா நகர் தினமும் காலை ஐந்து முப்பது முதல் இரவு பத்து முப்பது வரை செயல்படுகிறது!",
  location: "ட்ரீம் ஃபிட்னஸ் அண்ணா நகர் ரவுண்டானா அருகில் இரண்டாவது அவென்யூவில் இலவச ட்ரையலுடன் அமைந்துள்ளது!",
  membership: "தொடக்க உடற்பயிற்சி திட்டம் மாதம் இரண்டாயிரத்து நானூற்று தொண்ணூற்றொன்பது ரூபாய் மட்டுமே அண்ணா நகரில்!",
  fallback: "விடாமுயற்சியுடன் தொடர்ந்து உடற்பயிற்சி செய்யுங்கள் எங்கள் அண்ணா நகர் பயிற்சியாளர்களை எப்போது வேண்டுமானாலும் அணுகுங்கள்!",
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

  // 1. Beginner Routine
  if (/beginner|newbie|new to gym|start gym|start panna|first day|புதுசு|புதுசா|புதிய|ஆரம்பம்/.test(q)) {
    return 'beginner';
  }

  // 2. Fat loss / cardio / belly fat
  if (/fat loss|weight loss|lose weight|belly fat|burn fat|cut|cutting|cardio|hiit|slim|கொழுப்பு குறைய|எடை குறைய|koraiya|kuraiya|thoppai/.test(q)) {
    return 'fat_loss';
  }

  // 3. Body parts
  if (/chest|bench|pushup|pec|pecs|மார்பு/.test(q)) return 'chest';
  if (/bicep|biceps|curl|curls|பைசெப்/.test(q)) return 'bicep';
  if (/tricep|triceps|pushdown|skull crusher|ட்ரைசெப்ஸ்/.test(q)) return 'tricep';
  if (/back|lat|lats|deadlift|row|rows|முதுகு|லேட்ஸ்/.test(q)) return 'back';
  if (/shoulder|shoulders|delt|delts|overhead|தோள்பட்டை/.test(q)) return 'shoulder';
  if (/abs|core|six pack|sixpack|belly|தொப்பை|சிக்ஸ்/.test(q)) return 'abs';
  if (/leg|legs|quad|quads|hamstring|calf|calves|squat|squats|கால்/.test(q)) return 'legs';

  // 4. Daily workout split
  if (/iniki enna|iniku enna|innaiku enna|today workout|what to train|what should i train|workout split|split|routine today|இன்று|இன்றைய|இன்னைக்கு/.test(q)) {
    return getDailyPPLIntent();
  }
  if (q.includes('today') && /workout|train|exercise|gym|do|split|routine|plan/.test(q)) {
    return getDailyPPLIntent();
  }

  // 5. Timings
  if (/timing|timings|open|close|hour|hours|opening|closing|நேரம்|எப்போது|opening time|closing time|eppo open|eppo close/.test(q)) {
    return 'timings';
  }

  // 6. Location
  if (/location|address|where|2nd avenue|roundtana|trial|free trial|எங்கு|அண்ணா நகர்|முகவரி|enga irukku|enga|trial irukka/.test(q)) {
    return 'location';
  }

  // 7. Membership / Fees
  if (/price|fee|fees|cost|membership|plan|package|join|offer|கட்டணம்|விலை|திட்டம்|சேர|kattanam|evlo/.test(q)) {
    return 'membership';
  }

  // 8. Creatine
  if (/creatine|supplement|கிரியேட்டின்|கிரியாட்டின்/.test(q)) return 'creatine';

  // 9. Diet / Protein
  if (/\b(eat|eating|food|foods|diet|diets|protein|whey|egg|eggs|chicken|paneer|saapadu|saapdanum)\b/.test(q) || /புரோட்டீன்|உணவு|சாப்பாடு|சாப்பிட/.test(q)) {
    return 'diet_protein';
  }

  // 10. Bulking
  if (/bulk|bulking|weight gain|gain weight|தசை பெருக்க|எடை கூட|size podanum|weight podanum/.test(q)) {
    return 'bulking';
  }

  // 11. Warm-up & Recovery
  if (/warm|stretch|injury|pain|mobility|sleep|rest|recover|sore|tired|fatigue|வார்ம்|ஸ்ட்ரெட்ச்|வலி|காயம்|தூக்கம்|ஓய்வு/.test(q)) {
    return 'warmup_recovery';
  }

  return 'fallback';
}

export function getLocalCoachReply(question, coach) {
  const intent = classifyIntent(question);
  const qLower = String(question || '').toLowerCase();
  
  const tanglishCues = ['iniki', 'iniku', 'innaiku', 'pannanum', 'kuraiya', 'koraiya', 'thoppai', 'kattanam', 'evlo'];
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
