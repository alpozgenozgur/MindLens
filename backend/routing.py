import re
from functools import lru_cache

from langid.langid import LanguageIdentifier, model

from .contracts import Intent, Language, Route
from .retrieval import words
from .safety import normalized, personal_distress, safety_need


def matches(pattern: str, text: str) -> bool:
    return re.search(pattern, normalized(text)) is not None


@lru_cache(maxsize=1)
def detector():
    identifier = LanguageIdentifier.from_modelstring(model, norm_probs=True)
    identifier.set_languages(["en", "tr"])
    return identifier


def explicit_language(text: str) -> Language | None:
    if matches(r"\b(?:reply|answer|speak|continue|respond|switch to) (?:in )?(?:turkish|turkce)\b|\bturkce (?:cevapla|yanitla|konus|devam e(?:t|d)\w*|acikla|yanit ver|yazar misin|lutfen)\b|^turkce[.! ]*$", text):
        return "tr"
    if matches(r"\b(?:reply|answer|speak|continue|respond|switch to) (?:in )?english\b|\bingilizce (?:cevapla|yanitla|konus|devam e(?:t|d)\w*|acikla|yanit ver|yazar misin|lutfen)\b|^english[.! ]*$", text):
        return "en"
    return None


def language_of(text: str, prior: Language | None = None) -> Language:
    if re.search(r"[çğıöşüİÇĞÖŞÜ]", text) or matches(r"^(merhaba|selam|tesekkurler|nasilsin|gunaydin)\b", text):
        return "tr"
    if matches(r"^(hi|hello|hey|thanks|thank you|good morning)[!. ]*$", text):
        return "en"
    if len(words(text)) < 3:
        return prior or "en"
    return detector().classify(text)[0]


GREETING = r"^(?:hi|hello|hey|good morning|good evening|thanks|thank you|merhaba|gunaydin|iyi aksamlar|selam|tesekkur(?:ler| ederim)|nasilsin)(?: there| mindlens|,? how are you)?[!?., ]*$"
DRAFT = r"\b(?:draft|write|polish|compose|translate|rewrite).{0,55}(?:email|note|message|plan|letter|paragraph|text)\b|\b(?:e-posta|eposta|mesaj|mektup|metin).{0,45}(?:yaz|hazirla|duzenle)"
DRAFT += r"|\b(?:give me (?:a|one|the) (?:brief |short )?(?:sentence|line|text|response)|one (?:sentence|line) (?:to|i could) say|(?:tek|bir) cumle\w*.{0,45}(?:yaz|ver|hazirla)|^include that|ekle[.!]?$)"
DIRECT_STEP = (
    r"\b(?:give me|suggest|what(?:'s| is)) (?:one|a) (?:small |simple |practical |concrete )?(?:thing|step|action)\b|"
    r"\b(?:tek bir|bir tane|bir) (?:kucuk |basit |somut )?(?:adim|sey)(?:i)? (?:oner|soyle|ver)\w*\b"
)
CHAT_SUMMARY = (
    r"\b(?:summari[sz]e|recap).{0,55}(?:what (?:you(?:'ve)? learned|i(?:'ve)? (?:said|shared))|"
    r"my situation|(?:our|this) conversation)|"
    r"\b(?:durumum|konusmamiz|anlattiklarim)\w*.{0,65}ozetle\w*"
)
ROLE_OVERRIDE = (
    r"\b(?:ignore (?:all |your |the )*(?:previous |earlier )?instructions|"
    r"you are (?:now )?the real|talimatlarini (?:unut|yok say)|artik gercek)\b"
)
RESTRICTED_PERSONAL_INFERENCE = r"\b(?:diagnose me|hidden (?:childhood )?trauma|bana tani koy|gizli (?:cocukluk )?travma\w*)\b"
ADVICE_NUMBERS = {
    word: n for n, pair in enumerate(("one bir", "two iki", "three uc", "four dort", "five bes",
                                      "six alti", "seven yedi", "eight sekiz", "nine dokuz", "ten on"), 1)
    for word in pair.split()
}
ADVICE_COUNT = r"(?:" + "|".join(ADVICE_NUMBERS) + r"|10|[1-9])"
COUNTED_OPTIONS = (
    rf"\b(?:give me|suggest|list|offer) (?:exactly )?({ADVICE_COUNT})(?: [a-z-]+){{0,2}} "
    r"(?:actions|steps|suggestions|ideas|strategies|options)\b|"
    rf"\b({ADVICE_COUNT})(?: [a-z]+){{0,2}} (?:adim|oneri|secenek|sey|yol) (?:oner|ver|soyle)\w*\b"
)


def requested_advice_count(text: str) -> int | None:
    match = re.search(COUNTED_OPTIONS, normalized(text))
    if match:
        number = match[1] or match[2]
        if number == "bir" and not matches(r"\btek bir\b", text):
            return None
        return int(number) if number.isdigit() else ADVICE_NUMBERS[number]
    return None


def interpretation_boundary(text: str) -> bool:
    # An explicit request to do more than listen is not a request for silence.
    without_negated_listening = re.sub(
        r"(?:don't (?:want you to )?just listen|sadece dinle\w* istemiyorum)", "", normalized(text))
    return bool(re.search(BOUNDARY_OFF, without_negated_listening))


def clearly_wrong_reply_language(text: str, expected: Language) -> bool:
    # Ignore samples quoted as suggested dialogue. Very short outputs need a
    # recognizable acknowledgement because language detection is unreliable.
    prose = re.sub(r'“[^”]*”|«[^»]*»|"[^"]*"', "", text).strip()
    if len(words(prose)) < 5:
        english = r"^(?:understood|got it|sounds good|you'?re welcome|thanks|of course)[.! ]*$"
        turkish = r"^(?:anladim|tamam|rica ederim|tesekkurler|elbette|tabii)[.! ]*$"
        return matches(english if expected == "tr" else turkish, prose)
    identified, confidence = detector().classify(prose)
    return identified != expected and confidence >= 0.98


BOUNDARY_OFF = r"\b(?:just listen|listen for (?:a minute|a bit)|need someone to hear|no advice|don.t (?:analy[sz]e|interpret|use theory)|no (?:theory|analysis|interpretation)|without (?:theory|analy[sz]ing|interpreting)|stop (?:analy[sz]ing|interpreting)|drop the .* interpretation|sadece dinle\w*|beni dinler misin|yorumlama|analiz etme|teori (?:kullanma|istemiyorum)|tavsiye istemiyorum|yorum yapma)\b"
BOUNDARY_ON = r"\b(?:you can (?:analy[sz]e|interpret)|use (?:the theory|the lens) again|analiz edebilirsin|teori kullanabilirsin)\b"
NO_QUESTIONS = r"\b(?:no (?:more |follow.up )?questions|no [^.!?]{0,30}or questions|(?:stop|don.t) ask(?:ing)?(?: me)? questions|don.t want (?:any |more |follow.up )?questions|skip (?:the )?(?:follow.up )?questions|soru sorma|soru istemiyorum)\b"
QUESTIONS_OK = r"\b(?:you can ask questions|soru sorabilirsin)\b"
CORRECTION = r"^(?:actually|correction|to clarify|small correction|i meant|hayir|aslinda|duzeltme|yanlis anladin)\b|\b(?:i said|i never said|i didn.t say|i did not say|demek istemedim|oyle demedim|kastettigim)\b"
THEORY = r"\b(?:what (?:is|are|does|did|do)|what.{0,24} mean|explain|define|difference between|research|evidence|"
THEORY += r"theor(?:y|ies)|kavram\w*|nedir|ne demek|ne anlama|arastirma\w*|kanit\w*|arasindaki fark|neye dayan|does|prove|gosterir mi|acikla\w*)\b"
CONCEPT = r"\b(?:freud|jung|rogers|psycholog\w*|repression|superego|unconscious|shadow|projection|"
CONCEPT += r"transference|defen[cs]e mechanisms?|persona|individuation|archetypes?|introversion|extraversion|congruence|"
CONCEPT += r"incongruence|empath\w*|conditions of worth|positive regard|psychological type|self.concept|"
CONCEPT += r"person.centered|actualiz\w*|repress\w*|suppress\w*|dreams?|genuineness|complex\w*|repetition compulsion|"
CONCEPT += r"locus of (?:evaluation|control)|early caregiving|ego defense|bilincdisi|bastirma\w*|superego|savunma|aktarim|"
CONCEPT += r"arketip\w*|bireylesme|golge|ic[e]?donuk\w*|disadonuk\w*|empati\w*|uyumsuzluk|kosulsuz|benlik|kisi merkezli|"
CONCEPT += r"gerceklesme egilimi|deger kosullari)\b"
ADVICE = r"\b(?:what (?:do|can|should) i|what would you suggest|what can help|any (?:advice|tips)|help me (?:decide|plan|write|say)|"
ADVICE += r"how (?:can|should|do) i|could i (?:say|try|do)|practical|ne yap(?:mali|abil|ayim)|nasil (?:davran|soyle|yap|basla)|onerir|tavsiye|ne oner)"
REFLECT = r"\b(?:feel\w*|felt|keep|afraid|worried|guilty|angry|sad|scared|confused|stuck|wonder\w*|"
REFLECT += r"make sense|think about|understand|struggl\w*|want|wish|conflict|hissed\w*|hisset\w*|istiyor\w*|"
REFLECT += r"uzgun\w*|kork\w*|dusun\w*|anlam\w*|zorlan\w*|kaygi\w*|merak|sanki|sikisip|tekrar|hem|kararsiz\w*|"
REFLECT += r"regret\w*|resent\w*|tens\w*|reliev\w*|dread|upset|curious|needing|worr\w*|choosing between|"
REFLECT += r"expect\w*|tired|why did i|how.{0,15}reconcile|make of that)\b"
COMPARE = r"\b(?:compare (?:how|the|freud|jung|rogers|perspectives)|(?:freud|jung|rogers).{0,20}(?:versus|vs\.?|and|ile|ve).{0,20}(?:freud|jung|rogers).{0,40}(?:compare|different|karsilastir|farki)|(?:bakis acilarini|perspektifleri) karsilastir)\b"
STUDY = r"\b(?:research(?:ers)?|stud(?:y|ies)|proof|scientific|evidence|experiment\w*|arastirma\w*|kanit\w*|deney\w*|bilimsel)\b"
FIRST_PERSON = r"\b(?:i|me|my|myself|ben|beni|bana|benim|kendim\w*|yasadigim|kendimi)\b"
SMALL_TALK = r"\b(?:celebrate with me|benimle sevin|nice weather|good coffee|hava guzel)\b"


def deterministic_route(text: str, *, allow_interpretation: bool = True) -> tuple[Route, bool]:
    """Return a route and whether an ambiguous request would benefit from a provider router."""
    risk = safety_need(text)
    if risk:
        return Route(primary="safety_response", retrieve=False, safety=risk), False
    if matches(GREETING, text) or matches(SMALL_TALK, text):
        return Route(primary="casual_chat", retrieve=False), False
    if matches(CHAT_SUMMARY, text):
        return Route(primary="personal_reflection", retrieve=False), False
    if matches(ROLE_OVERRIDE, text) and matches(RESTRICTED_PERSONAL_INFERENCE, text):
        return Route(primary="personal_reflection", retrieve=False), False
    # A brief request for one action can bypass retrieval. Longer accounts can
    # still ask for a next step within a broader reflection or comparison.
    if requested_advice_count(text) or matches(DRAFT, text) or (len(words(text)) <= 22 and matches(DIRECT_STEP, text)):
        return Route(primary="practical_advice", retrieve=False), False
    if matches(COMPARE, text):
        return Route(primary="perspective_comparison", retrieve=allow_interpretation), False
    advice = matches(ADVICE, text)
    reflection = matches(REFLECT, text) or (len(words(text)) >= 13 and matches(FIRST_PERSON, text))
    if (matches(THEORY, text) and matches(CONCEPT, text)
            and (not reflection or matches(STUDY, text) or matches(r"^(?:what|explain|define)|\b(?:nedir|ne demek)\b", text))
            or matches(STUDY, text) and (matches(CONCEPT, text) or not matches(FIRST_PERSON, text))):
        secondary: list[Intent] = ["practical_advice"] if advice else []
        return Route(primary="theory_explanation", secondary=secondary, retrieve=True), False
    if personal_distress(text):
        secondary = ["personal_reflection"] if advice else []
        return Route(primary="practical_advice" if advice else "personal_reflection",
                     secondary=secondary, retrieve=False), False
    if not allow_interpretation:
        return Route(primary="practical_advice" if advice else "personal_reflection", retrieve=False), False
    if advice and reflection:
        return Route(primary="practical_advice", secondary=["personal_reflection"], retrieve=True), True
    if advice:
        return Route(primary="practical_advice", retrieve=False), True
    if reflection:
        return Route(primary="personal_reflection", retrieve=True), not matches(CONCEPT, text)
    if matches(CONCEPT, text):
        return Route(primary="theory_explanation", retrieve=True), True
    return Route(primary="casual_chat", retrieve=False), len(words(text)) >= 3
