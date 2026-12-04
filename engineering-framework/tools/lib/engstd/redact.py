"""Masquage des secrets dans les journaux et les rapports.

Deux mécanismes complémentaires :
1. les valeurs des variables d'environnement dont le nom évoque un secret (TOKEN, SECRET, PASSWORD…)
   sont remplacées partout où elles apparaissent ;
2. des motifs reconnaissables (clés privées, clés AWS, jetons GitHub/GitLab/Slack, Bearer, JWT,
   affectations `password=…`, identifiants dans les URL) sont masqués.

Le masquage réduit le risque de fuite mais ne le supprime pas : les rapports restent des documents
internes (le dossier audits/ est exclu de git par l'installateur).
"""

import os
import re

MASK = "[MASQUÉ]"

_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----", re.S), "[CLÉ PRIVÉE MASQUÉE]"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), MASK),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), MASK),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), MASK),
    (re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b"), MASK),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"), MASK),
    (re.compile(r"\bsqp_[A-Za-z0-9]{30,}\b"), MASK),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), MASK),
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 " + MASK),
    (re.compile(
        r"(?i)\b([A-Za-z0-9_.-]*(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|credentials?)"
        r"[A-Za-z0-9_.-]*)([\"']?\s*=\s*|[\"']?:\s*)(\"[^\"\n]*\"|'[^'\n]*'|[^\s,;\"'}]+)"), r"\1\2" + MASK),
    (re.compile(r"(?i)(-D[A-Za-z0-9_.]*(?:password|token|secret|login)[A-Za-z0-9_.]*=)\S+"), r"\1" + MASK),
    (re.compile(r"(://[^/\s:@]+:)[^@\s/]+@"), r"\1" + MASK + "@"),
]

SECRET_ENV_NAME = re.compile(r"(?i)(TOKEN|SECRET|PASSWORD|PASSWD|API_?KEY|PRIVATE_?KEY|CREDENTIAL|ACCESS_?KEY)")


class Redactor(object):
    def __init__(self, environ=None, extra_values=()):
        environ = os.environ if environ is None else environ
        values = set()
        for name, value in environ.items():
            if value and len(value) >= 8 and SECRET_ENV_NAME.search(name):
                values.add(value)
        for value in extra_values:
            if value and len(value) >= 4:
                values.add(value)
        self._values = sorted(values, key=len, reverse=True)

    def __call__(self, text):
        if not text:
            return text
        for value in self._values:
            text = text.replace(value, MASK)
        for pattern, replacement in _PATTERNS:
            text = pattern.sub(replacement, text)
        return text
