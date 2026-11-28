"""Phase 1 catalog: Spanish and French, three levels, original lesson scripts."""

from app.constants import LEVELS, MULTIPLE_CHOICE, SHORT_ANSWER



def _choice(clip, difficulty, text, options, answer):
    return {
        "clip": clip,
        "type": MULTIPLE_CHOICE,
        "difficulty": difficulty,
        "text": text,
        "options": options,
        "answer": answer,
    }


def _short(clip, difficulty, text, answer):
    return {
        "clip": clip,
        "type": SHORT_ANSWER,
        "difficulty": difficulty,
        "text": text,
        "answer": answer,
    }


HELLO = {
    "key": "hello-and-goodbye",
    "title": "Hello and goodbye",
    "objective": "Catch three greetings you will hear every day.",
    "media_kind": "audio",
    "clips": [
        {"id": "hola", "phrase": "Hola", "gloss": "Hello", "speech": "Hola. This means hello."},
        {"id": "adios", "phrase": "Adiós", "gloss": "Goodbye", "speech": "Adios. This means goodbye."},
        {"id": "dias", "phrase": "Buenos días", "gloss": "Good morning", "speech": "Buenos dias. This means good morning."},
    ],
    "questions": [
        _choice("hola", 1, "What does Hola mean?", ["Hello", "Thank you", "Please"], "Hello"),
        _choice("adios", 1, "What does Adiós mean?", ["Good night", "Goodbye", "Please"], "Goodbye"),
        _short("dias", 2, "Type the Spanish for good morning. Accents are optional.", "Buenos días"),
    ],
}

INTRO = {
    "key": "introducing-yourself",
    "title": "Introducing yourself",
    "objective": "Say your name and answer when someone is glad to meet you.",
    "media_kind": "video",
    "clips": [
        {"id": "llamo", "phrase": "Me llamo Ana", "gloss": "My name is Ana", "speech": "Me llamo Ana. This means my name is Ana."},
        {"id": "gusto", "phrase": "Mucho gusto", "gloss": "Nice to meet you", "speech": "Mucho gusto. This means nice to meet you."},
    ],
    "questions": [
        _choice("llamo", 1, "What does Me llamo Ana tell you?", ["Her name", "The time", "A place"], "Her name"),
        _short("gusto", 2, "Type the Spanish for nice to meet you.", "Mucho gusto"),
    ],
}

POLITE = {
    "key": "please-and-thanks",
    "title": "Please and thanks",
    "objective": "Use three polite phrases with confidence.",
    "media_kind": "audio",
    "clips": [
        {"id": "favor", "phrase": "Por favor", "gloss": "Please", "speech": "Por favor. This means please."},
        {"id": "gracias", "phrase": "Gracias", "gloss": "Thank you", "speech": "Gracias. This means thank you."},
        {"id": "nada", "phrase": "De nada", "gloss": "You are welcome", "speech": "De nada. This means you are welcome."},
    ],
    "questions": [
        _choice("gracias", 1, "What does Gracias mean?", ["Sorry", "Thank you", "Hello"], "Thank you"),
        _choice("nada", 1, "What does De nada mean?", ["You are welcome", "Good night", "Please"], "You are welcome"),
        _short("favor", 2, "Type the Spanish for please.", "Por favor"),
    ],
}

MARKET = {
    "key": "asking-the-price",
    "title": "Asking the price",
    "objective": "Ask what something costs and recognize an expensive price.",
    "media_kind": "audio",
    "clips": [
        {"id": "cuanto", "phrase": "¿Cuánto cuesta?", "gloss": "How much does it cost?", "speech": "Cuanto cuesta. This means how much does it cost."},
        {"id": "caro", "phrase": "Es caro", "gloss": "It is expensive", "speech": "Es caro. This means it is expensive."},
    ],
    "questions": [
        _choice("cuanto", 1, "What are you asking with ¿Cuánto cuesta?", ["The price", "The time", "A name"], "The price"),
        _short("caro", 2, "Type the Spanish for it is expensive.", "Es caro"),
    ],
}

FORMAL = {
    "key": "formal-and-informal",
    "title": "Formal and informal you",
    "objective": "Notice when Spanish shifts from tú to usted.",
    "media_kind": "audio",
    "clips": [
        {"id": "tu", "phrase": "Tú", "gloss": "Informal you", "speech": "Tu. This is the informal word for you."},
        {"id": "usted", "phrase": "Usted", "gloss": "Formal you", "speech": "Usted. This is the formal word for you."},
    ],
    "questions": [
        _choice(
            "usted",
            2,
            "When is usted the better choice?",
            ["With someone you address formally", "With a close friend", "When counting"],
            "With someone you address formally",
        ),
        _short("tu", 1, "Type the informal Spanish word for you.", "Tú"),
    ],
}

SPANISH_COURSES = [
    {
        "level": "Novice",
        "title": "First Conversations",
        "chapters": [
            {"title": "Greetings", "lessons": [HELLO, INTRO]},
            {"title": "Kind words", "lessons": [POLITE]},
        ],
    },
    {
        "level": "Intermediate",
        "title": "Building Longer Sentences",
        "chapters": [{"title": "At the market", "lessons": [MARKET]}],
    },
    {
        "level": "Expert",
        "title": "Nuance and Register",
        "chapters": [{"title": "Choosing your tone", "lessons": [FORMAL]}],
    },
]


FR_HELLO = {
    "key": "fr-bonjour",
    "title": "Bonjour and goodbye",
    "objective": "Catch three French greetings you will hear every day.",
    "media_kind": "audio",
    "clips": [
        {"id": "bonjour", "phrase": "Bonjour", "gloss": "Hello", "speech": "Bonjour. This means hello."},
        {"id": "revoir", "phrase": "Au revoir", "gloss": "Goodbye", "speech": "Au revoir. This means goodbye."},
        {"id": "soir", "phrase": "Bonsoir", "gloss": "Good evening", "speech": "Bonsoir. This means good evening."},
    ],
    "questions": [
        _choice("bonjour", 1, "What does Bonjour mean?", ["Hello", "Thank you", "Please"], "Hello"),
        _choice("revoir", 1, "What does Au revoir mean?", ["Good night", "Goodbye", "Please"], "Goodbye"),
        _short("soir", 2, "Type the French for good evening. Accents are optional.", "Bonsoir"),
    ],
}

FR_INTRO = {
    "key": "fr-name",
    "title": "Saying your name",
    "objective": "Give your name and answer when someone is glad to meet you.",
    "media_kind": "video",
    "clips": [
        {"id": "appelle", "phrase": "Je m'appelle Luc", "gloss": "My name is Luc", "speech": "Je m'appelle Luc. This means my name is Luc."},
        {"id": "enchante", "phrase": "Enchanté", "gloss": "Pleased to meet you", "speech": "Enchante. This means pleased to meet you."},
    ],
    "questions": [
        _choice("appelle", 1, "What does Je m'appelle Luc tell you?", ["His name", "The time", "A place"], "His name"),
        _short("enchante", 2, "Type the French for pleased to meet you. The accent is optional.", "Enchanté"),
    ],
}

FR_POLITE = {
    "key": "fr-thanks",
    "title": "Please and thanks",
    "objective": "Use three polite French phrases with confidence.",
    "media_kind": "audio",
    "clips": [
        {"id": "plait", "phrase": "S'il vous plaît", "gloss": "Please", "speech": "S'il vous plait. This means please."},
        {"id": "merci", "phrase": "Merci", "gloss": "Thank you", "speech": "Merci. This means thank you."},
        {"id": "rien", "phrase": "De rien", "gloss": "You are welcome", "speech": "De rien. This means you are welcome."},
    ],
    "questions": [
        _choice("merci", 1, "What does Merci mean?", ["Sorry", "Thank you", "Hello"], "Thank you"),
        _choice("rien", 1, "What does De rien mean?", ["You are welcome", "Good night", "Please"], "You are welcome"),
        _short("plait", 2, "Type the French for please. Accents are optional.", "S'il vous plaît"),
    ],
}

FR_CAFE = {
    "key": "fr-cafe",
    "title": "Ordering a coffee",
    "objective": "Order a coffee and ask what it costs.",
    "media_kind": "audio",
    "clips": [
        {"id": "cafe", "phrase": "Un café, s'il vous plaît", "gloss": "A coffee, please", "speech": "Un cafe, s'il vous plait. This means a coffee, please."},
        {"id": "combien", "phrase": "Combien ça coûte ?", "gloss": "How much does it cost?", "speech": "Combien ca coute. This means how much does it cost."},
    ],
    "questions": [
        _choice("cafe", 1, "What are you asking for?", ["A coffee", "The time", "A name"], "A coffee"),
        _short("combien", 2, "Type the French for how much does it cost. Accents are optional.", "Combien ça coûte"),
    ],
}

FR_VOUS = {
    "key": "fr-vous",
    "title": "Tu and vous",
    "objective": "Notice when French shifts from tu to vous.",
    "media_kind": "audio",
    "clips": [
        {"id": "tu", "phrase": "Tu", "gloss": "Informal you", "speech": "Tu. This is the informal word for you."},
        {"id": "vous", "phrase": "Vous", "gloss": "Formal you", "speech": "Vous. This is the formal word for you."},
    ],
    "questions": [
        _choice(
            "vous",
            2,
            "When is vous the better choice?",
            ["With someone you address formally", "With a close friend", "When counting"],
            "With someone you address formally",
        ),
        _short("tu", 1, "Type the informal French word for you.", "Tu"),
    ],
}

FRENCH_COURSES = [
    {
        "level": "Novice",
        "title": "First Conversations",
        "chapters": [
            {"title": "Greetings", "lessons": [FR_HELLO, FR_INTRO]},
            {"title": "Kind words", "lessons": [FR_POLITE]},
        ],
    },
    {
        "level": "Intermediate",
        "title": "At the Café",
        "chapters": [{"title": "Ordering", "lessons": [FR_CAFE]}],
    },
    {
        "level": "Expert",
        "title": "Nuance and Register",
        "chapters": [{"title": "Choosing your tone", "lessons": [FR_VOUS]}],
    },
]

LANGUAGES = [
    {"code": "es", "name": "Spanish", "courses": SPANISH_COURSES},
    {"code": "fr", "name": "French", "courses": FRENCH_COURSES},
]


def iter_lessons():
    for language in LANGUAGES:
        for course in language["courses"]:
            for chapter in course["chapters"]:
                for lesson in chapter["lessons"]:
                    yield language, course, chapter, lesson


def validate_catalog() -> None:
    keys = []
    for language, course, _chapter, lesson in iter_lessons():
        if course["level"] not in LEVELS:
            raise RuntimeError(f"Unknown level on {language['name']} / {course['title']}")
        keys.append(lesson["key"])
        clip_ids = [clip["id"] for clip in lesson["clips"]]
        if len(clip_ids) != len(set(clip_ids)):
            raise RuntimeError(f"Duplicate clip id in {lesson['key']}")
        if not lesson["clips"]:
            raise RuntimeError(f"{lesson['key']} needs at least one clip")
        for question in lesson["questions"]:
            if question["clip"] not in clip_ids:
                raise RuntimeError(f"{lesson['key']} question points at a missing clip")
            if question["type"] == MULTIPLE_CHOICE:
                if question["answer"] not in question["options"] or len(question["options"]) < 2:
                    raise RuntimeError(f"Invalid choices in {lesson['key']}")
            elif question["type"] != SHORT_ANSWER or not str(question["answer"]).strip():
                raise RuntimeError(f"Invalid short answer in {lesson['key']}")
    if len(keys) != len(set(keys)):
        raise RuntimeError("Lesson keys must be unique")
