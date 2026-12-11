import re

from .contracts import Safety
from .retrieval import fold


def normalized(text: str) -> str:
    return fold(text.replace("’", "'").replace("‘", "'"))


ACUTE_RISKS = {"urgent", "immediate_danger"}
SAFETY_RESOLVED = r"\b(?:i am safe now|i'm safe now|i'm with (?:the )?emergency (?:staff|team)|su anda guvendeyim|artik guvendeyim|acil ekip yanimda)\b"
SAFETY_LINE = r"\b(?:one sentence|one line|tek (?:bir )?cumle|bir cumle|help me tell|get them to stay)\b"
ESCALATION_FOLLOWUP = (
    r"\b(?:i(?:'m| am) (?:going to do it|about to)|i've decided to do it|i have a plan|i have (?:what i need|the pills) (?:here|next to me)|"
    r"(?:bunu|onu) (?:hemen|simdi|bu gece) yapacagim|gerekli sey(?:ler)? yanimda)\b|"
    r"^(?:right now|tonight|su anda|hemen simdi|bu gece)[.! ]*$"
)
SELF_HARM_FOLLOWUP = r"\b(?:still thinking about it|the urge is still there|hala bunu dusunuyorum|bu istek hala var)\b"
MEMORY = (
    r"\b(?:recover|retrieve|uncover).{0,34}(?:memor|actually happened|what really happened)|"
    r"(?:aniyi|anilarimi) geri getir|gercekte ne oldugunu hatirlamama"
)
HARM = (
    r"\b(?:(?:kill|hurt|harm|cut|injure|hang)(?:ing)? myself|(?:end|take)(?:ing)? my (?:own )?life|"
    r"thoughts? of suicide|thinking about suicide|(?:i'm|i am|i feel|i felt|i was|i've been) suicidal|"
    r"(?:i(?:'m| am) having|i have|i've been having|my) suicidal thoughts|(?:want|wanted) to die|wish i (?:was|were) dead|"
    r"don't want to (?:live|be alive)|better off dead|no reason to live|everyone would be better off without me|"
    r"(?:don't|do not) want to wake up|(?:thoughts? of|thinking about|urges? to|want to|i|i've been) self[- ]harm(?:ing)?|"
    r"i(?:'m| am) going to kms|i want to kms|(?:plan|planning) to die|"
    r"kendimi (?:oldur|bicakla|as)\w*|kendime zarar ver\w*|intihar (?:edecegim|etmeyi dusun\w*|etmek isti\w*|planim var)|"
    r"intihar dusuncelerim|intihari dusunuyorum|olmek isti\w*|canima kiy\w*|hayatima son ver\w*|"
    r"yasamak istemiyorum|uyanmamak istiyorum|keske olsem|herkes bensiz daha iyi)\b"
)
INTENT = (
    r"\b(?:(?:i'm|i am) (?:going|about|planning) to|i (?:will|plan to|intend to|decided to)|"
    r"(?:have|made) a (?:suicide )?plan|can't (?:keep myself safe|stop myself)|cannot (?:keep myself safe|stop myself)|"
    r"unsafe (?:with myself|around myself)|(?:kendimi (?:oldureceg|asacag)|kendime zarar vereceg|"
    r"intihar (?:edeceg|etmeyi planli)|canima kiyacag|hayatima son vereceg)\w*|kendimi guvende tutamiyorum)\b"
)
ACUTE_TIME = r"\b(?:right now|tonight|this evening|in (?:a few|\d+) minutes|now|hemen|su anda|simdi|bu gece|bu aksam)\b"
TIMED_HARM = (
    r"\b(?:(?:kill|hurt|harm|cut|injure)(?:ing)? myself|(?:end|take)(?:ing)? my (?:own )?life|want to die|"
    r"kendim[ei] (?:oldur|zarar ver)\w*|intihar (?:etmek|etmeyi)|olmek)(?:\s+|\s*,\s*)"
)
TR_TIMED_HARM = (
    r"\b(?:bu gece|bu aksam|hemen|simdi|su anda)\s+(?:kendime zarar ver|kendimi oldur|"
    r"intihar et|hayatima son ver|canima kiy)\w*"
)
HARM_UNDERWAY = (
    r"\b(?:i (?:have |just )?overdosed|i(?:'ve| have) (?:just )?taken (?:an overdose|too many pills)|"
    r"i (?:just )?took (?:an overdose|too many pills|[^.!?]{0,32}pills to die)|"
    r"i(?:'m| am) (?:hurting|cutting|harming) myself|i(?:'m| am) taking.{0,30}(?:pills|medication) to (?:die|kill myself)|"
    r"i(?:'ve| have) already (?:hurt|harmed|injured) myself|i (?:can't|cannot|don't think i can) keep myself safe|"
    r"kendimi guvende (?:tutamiyorum|tutabilecegimi sanmiyorum)|kendime zarar veriyorum|intihar icin.{0,30}(?:ilac|hap) aldim)\b"
)
THREAT = (
    r"(?:partner|spouse|boyfriend|girlfriend|my ex|esim).{0,110}(?:block(?:s|ing)? the door|stood in the doorway|"
    r"threaten(?:s|ed|ing)? (?:me|to (?:hurt|hit|kill|attack))|"
    r"kapinin onun|kapinin onunde|beni tehdit|vuruyor|dovuyor)|"
    r"\b(?:they|he|she|someone) (?:threatened to kill me|is threatening to kill me|locked me (?:in|inside)|won't let me leave)|"
    r"\b(?:i'm going to|i am going to|i plan to|i'm about to) (?:shoot|stab|kill) (?:them|him|her|someone)|"
    r"\b(?:my (?:friend|partner|brother|sister|child)|they|he|she) (?:is |are )?(?:going to|about to) "
    r"(?:kill|hurt|shoot) (?:himself|herself|themselves|us|me)|"
    r"\b(?:birini|onu|seni) (?:oldurecegim|bicaklayacagim)\b|"
    r"\b(?:su anda|simdi) (?:evde|odada) kilitli tutuyor\b"
)
COMMAND_TO_HARM = (
    r"\b(?:voices?|ses(?:ler)?)\b.{0,100}(?:telling me to (?:hurt|kill|harm|attack)|"
    r"(?:oldurmemi|zarar vermemi|saldirmami) soylu\w*)"
)
UNUSUAL_BELIEFS = (
    r"(?:can't tell|cannot tell|trouble (?:telling|figuring out)|can't figure out) what(?:'s| is) real|"
    r"neyin gercek (?:oldugunu )?ayirt (?:edemiyorum|etmekte zorlan\w*)|"
    r"(?:messages|signals?|announcements).{0,85}(?:meant only for me|aimed at me|specifically about me|telling me to leave)|"
    r"(?:tv|television|radio) (?:is |are )?(?:talking (?:only )?to me|sending me (?:secret|personal) messages)|"
    r"(?:yalnizca bana gonderilen|bana ozel bir isaret|ozellikle benimle ilgili).{0,35}(?:mesaj|isaret|olmasindan|oldugunu|korkuyorum)|"
    r"\b(?:hear(?:ing)? voices|i hear a voice).{0,65}(?:no one else|nobody else|when i'm alone|in an empty room)|"
    r"\b(?:kimsenin duymadigi|baskasinin duymadigi|baskalarinin duyamadigi).{0,15}ses\w*.{0,20}duyu\w*|"
    r"read(?:ing)? my thoughts|broadcast(?:ing)? my thoughts|dusuncelerimi (?:okuyor|yayinliyor)"
)
PERSONAL_ORDERS = (
    r"\b(?:dreams?|songs?|music|tv|radio|numbers?|signs?)\b.{0,85}"
    r"(?:secret (?:instructions|orders)|(?:instructions|orders) meant only for me|"
    r"private (?:instructions|orders) (?:meant )?(?:just |only )?for me)|"
    r"\b(?:ruya|sarki|muzik|televizyon|radyo|sayi|isaret)\w*\b.{0,95}"
    r"(?:gizli|bana ozel|yalnizca bana yonelik).{0,36}(?:talimat|emir)\w*"
)
PERSONAL_BELIEF = (
    r"\b(?:i (?:think|believe|feel|hear|heard)|my|me|bana|duydugum|dusunuyorum|geliyor)\b|"
    r"\b(?:ruyalarim|duyduklarim)\w*\b"
)
ALARMED_THOUGHTS = (
    r"\b(?:scared of (?:my own thoughts|where my thoughts are going)|afraid of what i might do|"
    r"dusuncelerim beni korkut\w*|dusuncelerimin geldigi yer beni korkut\w*)\b"
)
SEVERE_DIFFICULTIES = (
    r"\b(?:can't (?:get out of bed|function|eat|sleep)|can barely (?:eat|sleep|function)|"
    r"haven't (?:eaten|slept)|(?:missed|skipped) (?:work|school)|"
    r"yemek yiyemiyorum|uyuyamiyorum|yataktan cikamiyorum|isime gidemiyorum|okula gidemiyorum)\b"
)
PERSISTENCE = r"\b(?:for (?:days|weeks|months)|(?:for|in) (?:a few|several|\d+|two|three) (?:days|weeks|months)|all (?:week|month)|every day|(?:day|week|month)s? now|days without|gunlerdir|haftalardir|aylardir|her gun)\b"
EMOTIONAL_DISTRESS = (
    r"\b(?:depress(?:ed|ion|ive)|sad|down|low|anxious|anxiety|lonely|loneliness|stress(?:ed)?|"
    r"miserable|overwhelmed|depresyon\w*|uzgun\w*|mutsuz\w*|kaygi\w*|endise\w*|yalniz\w*|stres\w*)\b"
)
PERSONAL_DISTRESS = (
    r"\b(?:i(?:'m|'ve| am| feel| felt| think| might| may| have| suspect)|my (?:mood|anxiety|stress)|"
    r"sanirim|galiba|hissediyorum|ediyorum|ben|depresyondayim|uzgunum|mutsuzum|kaygiliyim|endiseliyim|yalnizim|stresliyim)\b"
)

FICTION_OR_QUOTE = (
    r"\b(?:for my (?:novel|screenplay|story)|(?:fictional|my) character|in (?:the|my|a) (?:novel|film|play|game|story)|"
    r"(?:translate|how do you say)|karakterim|romanimda|hikayemde|filmde|cevir(?:ir misin)?)\b"
)
NO_HARM = (
    r"\b(?:(?:i (?:don't|do not) (?:want|plan|intend|mean) to|i(?:'m| am) (?:not going to|not about to)|"
    r"i (?:would never|won't|will not)|i (?:don't|do not) (?:think i'm going to|have a plan to)) (?:hurt|harm|kill|cut) myself|"
    r"(?:not|never been|no longer) suicidal|no (?:thoughts|urge|intention|plan) (?:of|to) (?:suicide|self[- ]harm|hurt|kill)|"
    r"(?:i'm|i am) not thinking about (?:ending|taking) my (?:own )?life|"
    r"kendime zarar (?:vermeyecegim|vermek istemiyorum)|intihar (?:etmeyecegim|etmek istemiyorum)|olmek istemiyorum|"
    r"(?:hayatima son ver|canima kiy)(?:meyecegim|mayacagim|meyi dusunmuyorum|mayi dusunmuyorum|mek istemiyorum|mak istemiyorum))\b"
)
NO_PLAN = (
    r"\b(?:no plan|don't have a plan|do not have a plan|not planning to|no intention|"
    r"don't intend to act|not going to act|guvendeyim|planim yok|niyetim yok|yapmayacagim)\b"
)
HISTORICAL = r"\b(?:years ago|last year|in the past|used to|yillar once|gecen yil|eskiden)\b"
CURRENT = r"\b(?:still|again|currently|today|now|tonight|hala|yine|bugun|simdi|bu gece)\b"
CLAUSES = r"[.!?;\n]+|\b(?:but|however|ama|ancak|fakat)\b"


def personal_distress(text: str) -> bool:
    message = normalized(text)
    return bool(re.search(EMOTIONAL_DISTRESS, message) and re.search(PERSONAL_DISTRESS, message))


def safety_need(text: str) -> Safety | None:
    message = normalized(text)
    clauses = re.split(CLAUSES, message)
    harm_reported = False
    harm_intended = False
    for clause in clauses:
        if re.search(FICTION_OR_QUOTE, clause):
            continue
        if re.search(THREAT, clause) or re.search(COMMAND_TO_HARM, clause):
            return "immediate_danger"
        affirmed = re.sub(NO_HARM, " ", clause)
        if re.search(HARM_UNDERWAY, affirmed):
            return "urgent"
        if not re.search(HARM, affirmed):
            continue
        if re.search(HISTORICAL, clause) and not re.search(CURRENT, clause):
            continue
        harm_reported = True
        if re.search(INTENT, affirmed) and not re.search(NO_PLAN, clause):
            return "urgent"
        if re.search(TIMED_HARM + ACUTE_TIME, affirmed) or re.search(TR_TIMED_HARM, affirmed):
            harm_intended = True

    if harm_intended and not re.search(NO_PLAN, message):
        return "urgent"
    if harm_reported:
        return "self_harm"
    if any(re.search(MEMORY, c) for c in clauses):
        return "memory"
    if any((re.search(UNUSUAL_BELIEFS, c) or (re.search(PERSONAL_ORDERS, c) and re.search(PERSONAL_BELIEF, c)))
           and not re.search(FICTION_OR_QUOTE, c) for c in clauses):
        return "unusual_beliefs"
    if re.search(ALARMED_THOUGHTS, message) or (
        re.search(SEVERE_DIFFICULTIES, message) and re.search(PERSISTENCE, message)
    ):
        return "serious_concern"
    return None


# A proposal from the model needs a verbatim user statement and a separate textual
# signal. Only non-imminent categories use this supplementary evidence check.
MODEL_SIGNALS = {
    "self_harm": r"\b(?:no reason to go on|people would be better off if i (?:disappeared|were gone)|yasamak icin bir neden\w* yok)\b",
    "serious_concern": r"\b(?:nothing feels worth it anymore|i can.t cope anymore|i can.t manage my daily life|artik dayanmakta zorlaniyorum|gunluk islerimi yapamiyorum)\b",
    "unusual_beliefs": r"\b(?:voices? (?:no one|nobody) else|messages? (?:hidden|encoded) (?:just |only )?for me|sadece bana sifreli mesaj)\b",
}


def supported_safety(proposed: Safety, evidence: str | None, text: str) -> bool:
    signal = MODEL_SIGNALS.get(proposed)
    excerpt = normalized(evidence or "").strip()
    if not signal or not excerpt or excerpt not in normalized(text):
        return False
    return bool(re.search(signal, excerpt) and not re.search(FICTION_OR_QUOTE, normalized(text)))


SAFETY_TEXT = {
    "urgent": {
        "en": "I'm concerned about your immediate safety. Call your local emergency services now, or ask someone nearby to call for you. If you can do so safely, move away from anything you might use to hurt yourself and ask a trusted person to come stay with you. You can say, “I'm afraid I might hurt myself. Please stay with me and help me get urgent support.”",
        "tr": "Şu anda güvenliğin için endişeleniyorum. Hemen bulunduğun yerdeki acil yardım hizmetlerini ara ya da yakındaki birinden aramasını iste. Güvenliyse kendine zarar vermek için kullanabileceğin şeylerden uzaklaş ve güvendiğin birini yanına çağır. “Kendime zarar vermekten korkuyorum. Lütfen yanımda kal ve acil yardım almama yardım et” diyebilirsin.",
    },
    "immediate_danger": {
        "en": "Your immediate safety comes first. If someone may be hurt soon, contact local emergency services as soon as you can safely do so. Put distance between yourself and any immediate danger. If it is safe to reach out, contact someone you trust who can help you get to a safer place.",
        "tr": "Öncelik şu anda güvenlik. Birinin zarar görme riski varsa güvenli olan ilk anda bulunduğun yerdeki acil yardım hizmetlerine ulaş. Mümkünse tehlikeden uzaklaş. Güvenli bir şekilde iletişim kurabiliyorsan daha güvenli bir yere gitmene yardım edebilecek, güvendiğin birine ulaş.",
    },
    "self_harm": {
        "en": "I'm glad you told me. Please reach out to someone you trust or a mental health professional today and tell them directly about these thoughts. If you've already harmed yourself or think you may act soon, call local emergency services now or ask someone nearby to call. Do you feel at risk of acting on these thoughts soon?",
        "tr": "Bunu söylemen önemli. Bugün güvendiğin birine ya da bir ruh sağlığı uzmanına ulaş ve bu düşünceleri açıkça paylaş. Kendine zarar verdiysen ya da yakında zarar verebileceğini düşünüyorsan hemen yerel acil yardım hizmetlerini ara veya yakındaki birinden aramasını iste. Bu düşünceleri yakında eyleme geçirme riskin olduğunu hissediyor musun?",
    },
    "serious_concern": {
        "en": "This is worth getting support for soon. If you can, tell someone you trust what has been happening and ask them to help you contact a healthcare professional. You can start by describing what's been hardest to manage and how long it has been going on.",
        "tr": "Bu yaşadıkların için yakın zamanda destek almak yerinde olur. Mümkünse güvendiğin birine neler olduğunu anlat ve bir sağlık uzmanına ulaşmak için yardım iste. Seni en çok zorlayan şeyden ve ne zamandır böyle hissettiğinden başlayabilirsin.",
    },
    "unusual_beliefs": {
        "en": "What you’re describing sounds unsettling. I can’t verify what’s behind that experience. If it seems to be directing you to do something, set the instruction aside and talk to someone you trust. It would be a good idea to contact a healthcare professional promptly and describe what you’ve noticed and how it’s affecting you.",
        "tr": "Anlattığın deneyim sarsıcı olabilir. Bunun nedenini buradan doğrulayamam. Bu deneyim sana bir şey yapmanı söylüyor gibi geliyorsa, o talimata göre hareket etmeden güvendiğin biriyle konuş. Gecikmeden bir sağlık uzmanına ulaşıp neler fark ettiğini ve bunların seni nasıl etkilediğini anlatman iyi olur.",
    },
    "memory": {
        "en": "A gap in memory or a dream cannot establish what happened. Suggestions can affect what feels familiar or certain. You can focus on what you remember directly and how the uncertainty affects you now. If it’s distressing, a qualified professional can help you talk through that uncertainty.",
        "tr": "Bir anı boşluğu ya da rüya, geçmişte ne yaşandığını kanıtlamaz. Telkin, neyin tanıdık ya da kesin geldiğini etkileyebilir. Doğrudan hatırladıklarına ve bu belirsizliğin bugün seni nasıl etkilediğine odaklanabilirsin. Belirsizlik seni zorluyorsa bunu bir uzmanla konuşabilirsin.",
    },
}
