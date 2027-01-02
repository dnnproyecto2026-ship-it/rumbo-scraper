"""The 34 agents: who each one is, its profile and what it runs on.

The 34 are identities: a task, the log and the board say which one did what. Their instructions are 9 profiles in
``.claude/agents/``, because the 24 specialists are four kinds of reader that receive the country, and the 6
coordinators are one that does too. Claude Code loads every profile's description in every session of the repository, so
25 files saying the same would be paid for again each time, and would drift apart.
"""

from __future__ import annotations

from dataclasses import dataclass

CODIGO, BARATO, CAPAZ = "codigo", "barato", "capaz"

PAISES = {"AR": ("argentina", "Argentina"), "CL": ("chile", "Chile"), "UY": ("uruguay", "Uruguay"),
          "PY": ("paraguay", "Paraguay"), "PE": ("peru", "Perú"), "BO": ("bolivia", "Bolivia")}
NIVELES = {"GRA": ("grado", "Grado"), "PRE": ("pregrado", "Pregrado"), "POS": ("posgrado", "Posgrado"),
           "TER": ("terciarios", "Terciarios")}


@dataclass(frozen=True)
class Agente:
    codigo: str      # "PE-POS": what the queue, the board and the log call it
    perfil: str      # "especialista-posgrado": its file in .claude/agents/
    animal: str
    emoji: str
    rol: str
    clase: str       # gestor | coordinador | especialista | auditor | publicador | mejora
    motor: str       # what it runs on when code is not enough
    pais: str = ""
    nivel: str = ""

    @property
    def titulo(self) -> str:
        return f"{self.emoji} {self.animal} · {self.rol} ({self.codigo})"


_COORDINADORES = {"AR": ("Hornero", "🐦"), "CL": ("Huemul", "🦌"), "UY": ("Tero", "🐤"), "PY": ("Carpincho", "🐹"),
                  "PE": ("Vicuña", "🦙"), "BO": ("Flamenco", "🦩")}
_ESPECIALISTAS = {
    "AR": (("Puma", "🐆"), ("Mara", "🐇"), ("Ballena", "🐋"), ("Tatú", "🦔")),
    "CL": (("Pudú", "🦌"), ("Chungungo", "🦦"), ("Cachalote", "🐳"), ("Degú", "🐭")),
    "UY": (("Ñandú", "🦃"), ("Apereá", "🐹"), ("Lobo marino", "🦭"), ("Mulita", "🦔")),
    "PY": (("Jaguar", "🐆"), ("Coatí", "🦝"), ("Tapir", "🐗"), ("Tucán", "🦜")),
    "PE": (("Gallito", "🐓"), ("Otorongo", "🐅"), ("Delfín rosado", "🐬"), ("Cuy", "🐹")),
    "BO": (("Llama", "🦙"), ("Chinchilla", "🐭"), ("Jucumari", "🐻"), ("Paraba", "🦜")),
}


def _armar() -> tuple[Agente, ...]:
    agentes = [Agente("GES", "gestor-maestro", "Yaguareté", "🐆", "Gestor maestro", "gestor", CAPAZ)]
    for pais, (_, nombre) in PAISES.items():
        animal, emoji = _COORDINADORES[pais]
        agentes.append(Agente(pais, "coordinador-pais", animal, emoji, f"Coordinación {nombre}",
                              "coordinador", CODIGO, pais))
    for pais, (_, nombre) in PAISES.items():
        for (nivel, (slug, rotulo)), (animal, emoji) in zip(NIVELES.items(), _ESPECIALISTAS[pais]):
            agentes.append(Agente(f"{pais}-{nivel}", f"especialista-{slug}", animal, emoji, f"{rotulo} {nombre}",
                                  "especialista", BARATO, pais, nivel))
    agentes += [Agente("AUD", "auditor", "Búho", "🦉", "Auditoría independiente", "auditor", BARATO),
                Agente("PUB", "publicador", "Golondrina", "🕊️", "Publicación en rumboi", "publicador", CODIGO),
                Agente("MEJ", "mejora-continua", "Zorro", "🦊", "Planificación y mejora", "mejora", BARATO)]
    return tuple(agentes)


AGENTES = _armar()
POR_CODIGO = {a.codigo: a for a in AGENTES}

_POSGRADO = {"posgrado", "maestria", "doctorado", "especializacion"}
_PREGRADO = {"pregrado", "tecnicatura"}


def es_universidad(tipo_institucion: str | None) -> bool:
    """Peru's register brings no kind of institution: SUNEDU licenses universities only."""
    return not tipo_institucion or "universi" in tipo_institucion.lower()


def especialista(pais: str, nivel: str, tipo_institucion: str | None = None) -> str | None:
    """The one specialist an offer belongs to, so two never read the same one. None: a level rumboi does not publish."""
    nivel = nivel.lower()
    if nivel in _POSGRADO:
        return f"{pais}-POS"
    if nivel != "grado" and nivel not in _PREGRADO:
        return None  # (diplomados are courses: no importer takes them)
    if not es_universidad(tipo_institucion):
        return f"{pais}-TER"
    return f"{pais}-{'GRA' if nivel == 'grado' else 'PRE'}"
