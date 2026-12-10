"""Provider-agnostic AI quest generation.

Supports:
- ``mock``: deterministic offline French content (default in dev/tests).
- ``qwen``: Alibaba Cloud DashScope (OpenAI-compatible) text generation.
"""

import json

from django.conf import settings

MATH_TEMPLATES = [
    {
        "display_text": "8 + 5 = ?",
        "spoken_text": "Huit plus cinq, ça fait combien ?",
        "expected_answer": "13",
        "topic": "addition",
        "hint_text": "Compte à partir de 8, cinq de plus !",
    },
    {
        "display_text": "14 - 6 = ?",
        "spoken_text": "Quatorze moins six, ça fait combien ?",
        "expected_answer": "8",
        "topic": "soustraction",
        "hint_text": "Pars de 14 et recule de 6.",
    },
    {
        "display_text": "7 + 7 = ?",
        "spoken_text": "Sept plus sept, ça fait combien ?",
        "expected_answer": "14",
        "topic": "addition",
        "hint_text": "Deux fois sept, c'est pareil !",
    },
    {
        "display_text": "20 - 9 = ?",
        "spoken_text": "Vingt moins neuf, ça fait combien ?",
        "expected_answer": "11",
        "topic": "soustraction",
        "hint_text": "Recule de 9 à partir de 20.",
    },
]

READING_TEMPLATES = [
    {
        "display_text": "Léo a pris son parapluie et ses bottes avant de sortir. Quel temps fait-il ?",
        "spoken_text": "Léo a pris son parapluie et ses bottes avant de sortir. Quel temps fait-il ?",
        "expected_answer": "opt_b",
        "topic": "compréhension",
        "hint_text": "Pense à quand on porte des bottes et un parapluie.",
        "options": [
            {"label": "Il fait beau", "value": "opt_a", "icon": "☀️"},
            {"label": "Il pleut", "value": "opt_b", "icon": "🌧️"},
            {"label": "Il neige", "value": "opt_c", "icon": "❄️"},
        ],
    },
    {
        "display_text": "Mia a mangé une glace pour se rafraîchir. Quelle saison est-ce ?",
        "spoken_text": "Mia a mangé une glace pour se rafraîchir. Quelle saison est-ce ?",
        "expected_answer": "opt_c",
        "topic": "compréhension",
        "hint_text": "Quand fait-on des glaces pour se rafraîchir ?",
        "options": [
            {"label": "L'hiver", "value": "opt_a", "icon": "⛄"},
            {"label": "L'automne", "value": "opt_b", "icon": "🍂"},
            {"label": "L'été", "value": "opt_c", "icon": "🌞"},
        ],
    },
]


def _normalize_alias(answer):
    """Return a numeric alias list for numeric answers, else empty."""
    return [answer] if str(answer).isdigit() else []


def _challenge_from_template(template, subject, order_index):
    if subject == "reading":
        return {
            "order_index": order_index,
            "subject": "reading",
            "topic": template["topic"],
            "input_type": "multiple_choice",
            "display_text": template["display_text"],
            "spoken_text": template["spoken_text"],
            "hint_text": template["hint_text"],
            "expected_answer": template["expected_answer"],
            "accepted_aliases": [],
            "recognition_mode": "option",
            "points": 15,
            "options": [
                {"order_index": i, **opt} for i, opt in enumerate(template["options"])
            ],
        }
    return {
        "order_index": order_index,
        "subject": "math",
        "topic": template["topic"],
        "input_type": "number_pad",
        "display_text": template["display_text"],
        "spoken_text": template["spoken_text"],
        "hint_text": template["hint_text"],
        "expected_answer": template["expected_answer"],
        "accepted_aliases": _normalize_alias(template["expected_answer"]),
        "recognition_mode": "numeric_digit",
        "points": 15,
        "options": [],
    }


def _mock_generate(grade, subject, topic, count):
    subjects = {
        "math": ["math"],
        "reading": ["reading"],
        "mixed": ["math", "reading"],
    }.get(subject, ["math"])

    challenges = []
    for i in range(count):
        subject_i = subjects[i % len(subjects)]
        templates = MATH_TEMPLATES if subject_i == "math" else READING_TEMPLATES
        template = templates[i % len(templates)]
        challenge = _challenge_from_template(template, subject_i, i)
        if topic:
            challenge["topic"] = topic
        challenges.append(challenge)
    return challenges


def _qwen_generate(grade, subject, topic, count):
    """Generate challenges using the Qwen (DashScope) OpenAI-compatible API."""
    import urllib3

    http = urllib3.PoolManager()
    system_prompt = (
        "Tu es un assistant pédagogique qui crée des défis pour des enfants "
        f"de niveau {grade}. Matière : {subject}. "
        "Réponds UNIQUEMENT avec un objet JSON valide contenant une clé "
        '"challenges" : une liste de défis. Chaque défi a : subject (math|reading), '
        "topic, input_type (number_pad|multiple_choice), display_text, spoken_text, "
        "hint_text, expected_answer, accepted_aliases (liste), recognition_mode "
        "(numeric_digit|option), points, options (liste d'objets avec order_index, "
        "label, value, icon). Écris tout en français."
    )
    user_prompt = f"Crée {count} défis. Thème personnalisé : {topic or 'aucun'}."

    body = json.dumps(
        {
            "model": settings.QWEN_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
        }
    )
    response = http.request(
        "POST",
        f"{settings.QWEN_BASE_URL}/chat/completions",
        body=body,
        headers={
            "Authorization": f"Bearer {settings.QWEN_API_KEY}",
            "Content-Type": "application/json",
        },
        timeout=60.0,
    )
    if response.status != 200:
        raise QuestGenerationError(
            f"Qwen API error {response.status}: {response.data.decode()[:200]}"
        )
    data = json.loads(response.data.decode())
    content = data["choices"][0]["message"]["content"]
    return json.loads(content)["challenges"]


class QuestGenerationError(Exception):
    """Raised when quest generation fails."""


def generate_challenges(*, grade, subject, topic, count):
    provider = getattr(settings, "AI_PROVIDER", "mock")
    if provider == "mock" or getattr(settings, "AI_MOCK", True):
        return _mock_generate(grade, subject, topic, count)
    if provider == "qwen":
        return _qwen_generate(grade, subject, topic, count)
    raise QuestGenerationError(f"Fournisseur d'IA inconnu : {provider}")
