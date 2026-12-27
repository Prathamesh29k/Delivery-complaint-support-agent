"""Rule-based conversation agent. No LLM, so no customer data leaves the server."""
import re
from datetime import datetime, timedelta, timezone
from tms import TMSError

def today(): return datetime.now(timezone(timedelta(hours=5, minutes=30))).date()

def mask(t): return re.sub(r"\d{10,}", lambda m: "******" + m.group()[-4:], t)

def language(t):
    if re.search(r"[\u0B80-\u0BFF]", t): return "ta"
    if re.search(r"[\u0900-\u097F]", t): return "hi"
    if re.search(r"\b(hai|nahi|nahin|kal|aaj|mujhe|karo|kar|haan|ji|bhej|parso|subah|shaam|chahiye|mera|ko)\b", t.lower()): return "hinglish"
    return "en"

T = {
 "en": dict(hello="Hi, delivery of your order {awb} failed. Reply with a day and time (e.g. tomorrow evening), a new address with pincode, 'prepaid', or 'cancel'.", confirm="Please confirm: {x}. Reply YES or NO.", done="Done: {x}. Thank you.", again="Sorry, I did not get that. Tell me a day and time, a new address with pincode, or 'cancel'.", bad="We cannot deliver to that pincode. Please share another address.", bye="Understood. We will not push further. Thank you.", stop="You will not get more messages.", human="A team member will contact you.", remind="Reminder: order {awb} is waiting. When should we deliver?"),
 "hinglish": dict(hello="Namaste, aapke order {awb} ki delivery nahi ho payi. Din aur time batayein (jaise kal shaam), naya address pincode ke saath, 'prepaid', ya 'cancel'.", confirm="Confirm karein: {x}. YES ya NO likhein.", done="Ho gaya: {x}. Dhanyavaad.", again="Samajh nahi aaya. Din aur time, pincode ke saath naya address, ya 'cancel' likhein.", bad="Is pincode par delivery nahi hoti. Doosra address bhejein.", bye="Theek hai. Dhanyavaad.", stop="Ab aapko message nahi aayenge.", human="Hamari team aapse sampark karegi.", remind="Reminder: order {awb} ruka hua hai. Kab deliver karein?"),
 "hi": dict(hello="नमस्ते, आपके ऑर्डर {awb} की डिलीवरी नहीं हो पाई। दिन और समय बताएं, पिनकोड के साथ नया पता, 'prepaid' या 'cancel' लिखें।", confirm="कृपया पुष्टि करें: {x}. हाँ या नहीं लिखें।", done="हो गया: {x}. धन्यवाद।", again="समझ नहीं आया। दिन और समय, पिनकोड के साथ नया पता, या 'cancel' लिखें।", bad="इस पिनकोड पर डिलीवरी नहीं होती। दूसरा पता भेजें।", bye="ठीक है। धन्यवाद।", stop="अब आपको संदेश नहीं आएंगे।", human="हमारी टीम आपसे संपर्क करेगी।", remind="याद दिलाना: ऑर्डर {awb} रुका है। कब डिलीवर करें?"),
 "ta": dict(hello="வணக்கம், உங்கள் ஆர்டர் {awb} டெலிவரி ஆகவில்லை. நாள் மற்றும் நேரம், பின்கோடுடன் புதிய முகவரி, 'prepaid' அல்லது 'cancel' என அனுப்பவும்.", confirm="உறுதிசெய்யவும்: {x}. ஆம் அல்லது இல்லை.", done="முடிந்தது: {x}. நன்றி.", again="புரியவில்லை. நாள் மற்றும் நேரம், பின்கோடுடன் முகவரி, அல்லது 'cancel' அனுப்பவும்.", bad="இந்த பின்கோடுக்கு டெலிவரி இல்லை. வேறு முகவரி அனுப்பவும்.", bye="சரி. நன்றி.", stop="இனி செய்திகள் வராது.", human="எங்கள் குழு உங்களை தொடர்பு கொள்ளும்.", remind="நினைவூட்டல்: ஆர்டர் {awb} காத்திருக்கிறது. எப்போது டெலிவரி செய்ய?"),
}

DAYS = [(2, r"day after|parso|परसों|நாளை மறுநாள்"), (1, r"tomorrow|\bkal\b|कल|நாளை"), (0, r"today|\baaj\b|आज|இன்று")]
SLOTS = [("morning", r"morning|subah|सुबह|காலை"), ("afternoon", r"afternoon|dopahar|दोपहर|மதியம்"), ("evening", r"evening|shaam|sham\b|शाम|மாலை")]
STOP = r"^\s*(stop|unsubscribe)\b"
CANCEL = r"cancel|don'?t want|not ordered|did not order|order nahi|nahi chahiye|mat bhejo|नहीं चाहिए|वापस|வேண்டாம்"
ABUSE = r"idiot|stupid|fuck|bewakoof|chutiya|बेवकूफ"
YES = r"^\s*(yes|y|haan|han|ha|ok|okay|confirm|हाँ|हां|जी|ஆம்|சரி)\b|^\s*(हाँ|हां|ஆம்|சரி)"
NO = r"^\s*(no|nahi|नहीं|இல்லை)"
HUMAN = r"refund|complain|human|agent|manager|legal|fraud|शिकायत|புகார்"

def find(rules, t): return next((v for v, p in rules if re.search(p, t)), None)

def outcome(text):
    low = text.lower()
    if re.search(CANCEL, low): return ("rto", {"reason": "customer declined"}, "cancel order")
    pin = re.search(r"\b[1-9]\d{5}\b", low)
    if pin:
        parts = [p.strip() for p in text.replace(pin.group(), "").split(",") if p.strip()]
        if len(parts) >= 2:
            body = {"line1": ", ".join(parts[:-1]), "landmark": next((p for p in parts if re.search(r"(?i)\b(near|opp|behind|ke paas)\b", p)), ""), "city": parts[-1].strip(" -."), "pincode": pin.group()}
            return ("address", body, f"{body['line1']}, {body['city']} {pin.group()}")
    if re.search(r"prepaid|pay online|online pay", low): return ("payment-mode", {"mode": "prepaid"}, "switch to prepaid")
    day, slot = find(DAYS, low), find(SLOTS, low)
    if day is not None:
        d = today() + timedelta(days=day)
        if d.weekday() == 6: d += timedelta(days=1)  # no Sunday delivery
        slot = slot or "afternoon"
        return ("reattempt", {"date": d.isoformat(), "slot": slot, "note": "via chat"}, f"delivery on {d.isoformat()}, {slot}")

def reply(c, text, tms):
    """Takes one customer message, returns the replies. c is the conversation."""
    low = text.lower().strip()
    if len(low) > 3 and language(text) != "en": c["lang"] = language(text)
    L = T[c["lang"]]
    def say(key, **kw): return [L[key].format(awb=c["awb"], **kw)]
    try:
        if re.search(STOP, low):
            tms.write(c["awb"], "opt-out", {}); c["status"] = "opted_out"; return say("stop")
        if c["status"] in ("opted_out", "human"): return []
        if re.search(ABUSE, low): c["status"] = "closed"; return say("bye")
        if re.search(HUMAN, low): c["status"] = "human"; return say("human")
        if c["pending"] and re.search(YES, low):
            action, body, x = c["pending"]
            tms.write(c["awb"], action, body)
            c.update(pending=None, status="rto" if action == "rto" else "resolved")
            return say("done", x=x)
        if re.search(r"(no ?one|nobody) (came|called)|koi nahi aaya|koi aaya (hi )?nahi|कोई नहीं आया|யாரும் வரவில்லை", low):
            c["flag"] = "customer says no attempt was made"
        found = outcome(text)
        if found:
            if found[0] == "address" and not tms.call("GET", f"/v1/pincodes/{found[1]['pincode']}").get("serviceable", True):
                return say("bad")
            c["pending"] = found; return say("confirm", x=found[2])
        if c["pending"] and re.search(NO, low): c["pending"] = None
        return say("again")
    except TMSError:
        c["status"] = "human"; return say("human")  # never claim success on a failed write
