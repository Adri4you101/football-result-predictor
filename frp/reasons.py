"""Why a player is out, as the website and the previews show it, in English and Spanish."""

# BSD's reasons, lower case. One that isn't here is shown in English (better than nothing).
_SPANISH = {
    "injury": "lesión", "illness": "enfermedad", "doubtful": "duda", "unavailable": "no disponible",
    "suspended": "sancionado", "suspension": "sancionado", "with national team": "con su selección",
    "unknown": "motivo desconocido", "other": "otro motivo", "coach_decision": "decisión técnica",
    "club_decision": "decisión del club", "personal_reason": "motivos personales",
    "pending_transfer": "traspaso pendiente", "fa_charge_of_improper_conduct": "expediente disciplinario",
    "muscle injury": "lesión muscular", "muscle cramps": "calambres", "strain injury": "distensión",
    "cruciate ligament injury": "lesión del ligamento cruzado", "acl knee injury": "lesión del ligamento cruzado",
    "ligament injury": "lesión de ligamentos", "tendon injury": "lesión de tendón",
    "achilles tendon injury": "lesión del tendón de Aquiles", "meniscus injury": "lesión de menisco",
    "hamstring injury": "lesión en los isquiotibiales", "thigh injury": "lesión en el muslo",
    "groin injury": "lesión en la ingle", "calf injury": "lesión en el gemelo", "shin injury": "lesión en la espinilla",
    "knee injury": "lesión de rodilla", "sprained knee injury": "esguince de rodilla",
    "knee surgery": "operación de rodilla", "ankle injury": "lesión de tobillo", "sprained ankle": "esguince de tobillo",
    "foot injury": "lesión en el pie", "heel injury": "lesión en el talón", "leg injury": "lesión en la pierna",
    "hip injury": "lesión de cadera", "back injury": "lesión de espalda", "abdominal injury": "lesión abdominal",
    "shoulder injury": "lesión de hombro", "dislocated shoulder": "hombro dislocado",
    "collarbone injury": "lesión de clavícula", "rib injury": "lesión en las costillas",
    "wrist injury": "lesión de muñeca", "head injury": "lesión en la cabeza", "eye injury": "lesión en el ojo",
    "concussion": "conmoción cerebral", "broken leg": "pierna rota", "fibula": "lesión de peroné",
    "broken foot": "pie roto", "metatarsal fracture": "fractura de metatarso", "broken nose": "nariz rota",
    "broken rib": "costilla rota", "broken wrist": "muñeca rota", "broken finger": "dedo roto",
    "broken collarbone": "clavícula rota", "knock injury": "golpe", "knock": "golpe",
    "physical discomfort": "molestias físicas", "gastrointestinal discomfort": "molestias gastrointestinales",
    "lack of fitness": "falta de forma", "virus": "virus", "appendicitis": "apendicitis",
}


def reason_text(r: str, lang: str = "en") -> str:
    """"injury (Muscle Injury)" → "muscle injury"; "suspension (…)" → "suspended"; the rest as it is."""
    if r.startswith("injury (") and r.endswith(")"):
        text = r[8:-1].lower()
    else:
        text = "suspended" if r.startswith("suspension") or r == "red card suspension" else r
    if lang != "es":
        return text
    if text in _SPANISH:
        return _SPANISH[text]
    status, _, detail = text.partition(" (")  # "illness (Virus)", "doubtful (Knee Injury)"
    detail = detail.removesuffix(")").lower()
    if status in _SPANISH and detail in _SPANISH:
        return f"{_SPANISH[status]} ({_SPANISH[detail]})"
    return text
