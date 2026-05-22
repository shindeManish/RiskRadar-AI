"""
Aura-Risk · backend/security.py
Privacy Firewall — PII detection and masking before any AI processing.
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass, field
from typing import ClassVar

import fitz  # PyMuPDF
import spacy
from spacy.language import Language

logger = logging.getLogger("aura_risk.security")

# ─── Data classes ─────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Redaction:
    original: str
    replacement: str
    category: str
    start: int
    end: int


@dataclass
class RedactionManifest:
    redactions: list[Redaction] = field(default_factory=list)
    entity_counts: dict[str, int] = field(default_factory=dict)

    def add(self, redaction: Redaction) -> None:
        self.redactions.append(redaction)
        self.entity_counts[redaction.category] = (
            self.entity_counts.get(redaction.category, 0) + 1
        )


# ─── Regex Patterns ───────────────────────────────────────────────────────────


class _RegexPatterns:
    """Compiled patterns for structured PII."""

    SSN: ClassVar[re.Pattern] = re.compile(
        r"\b(?!000|666|9\d{2})\d{3}[- ](?!00)\d{2}[- ](?!0{4})\d{4}\b"
    )
    CREDIT_CARD: ClassVar[re.Pattern] = re.compile(
        r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|"
        r"6(?:011|5[0-9]{2})[0-9]{12})\b"
    )
    IBAN: ClassVar[re.Pattern] = re.compile(
        r"\b[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7}(?:[A-Z0-9]?){0,16}\b"
    )
    BANK_ACCOUNT: ClassVar[re.Pattern] = re.compile(
        r"\b(?:acct|account|a/c)[.\s#:]*([0-9]{8,20})\b", re.IGNORECASE
    )
    PHONE: ClassVar[re.Pattern] = re.compile(
        r"\b(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}\b"
    )
    EMAIL: ClassVar[re.Pattern] = re.compile(
        r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"
    )
    TAX_ID: ClassVar[re.Pattern] = re.compile(
        r"\b(?:EIN|FEIN|TIN)[:\s]*\d{2}[-]?\d{7}\b", re.IGNORECASE
    )
    PASSPORT: ClassVar[re.Pattern] = re.compile(
        r"\b[A-Z]{1,2}\d{6,9}\b"
    )

    ALL: ClassVar[list[tuple[re.Pattern, str]]] = []

    @classmethod
    def initialise(cls) -> None:
        cls.ALL = [
            (cls.SSN, "SSN"),
            (cls.CREDIT_CARD, "CREDIT_CARD"),
            (cls.IBAN, "IBAN"),
            (cls.BANK_ACCOUNT, "BANK_ACCOUNT"),
            (cls.PHONE, "PHONE"),
            (cls.EMAIL, "EMAIL"),
            (cls.TAX_ID, "TAX_ID"),
            (cls.PASSPORT, "PASSPORT"),
        ]


_RegexPatterns.initialise()

# ─── NER label mapping ────────────────────────────────────────────────────────

_NER_LABEL_MAP: dict[str, str] = {
    "PERSON": "PERSON",
    "ORG": "ORGANIZATION",
    "GPE": "LOCATION",       # geopolitical entity
    "LOC": "LOCATION",
    "FAC": "FACILITY",
    "NORP": "GROUP",
    "EVENT": "EVENT",
}


# ─── Firewall ─────────────────────────────────────────────────────────────────


class PrivacyFirewall:
    """
    Two-stage PII masking pipeline:
      1. Regex patterns for structured identifiers (SSN, IBAN, etc.)
      2. spaCy NER for unstructured entities (names, orgs, locations)
    """

    def __init__(self, spacy_model: str = "en_core_web_sm") -> None:
        self._nlp: Language | None = None
        self._spacy_model = spacy_model

    def _load_nlp(self) -> Language:
        if self._nlp is None:
            logger.info("Loading spaCy model '%s'", self._spacy_model)
            self._nlp = spacy.load(self._spacy_model)
        return self._nlp

    # ── PDF extraction ────────────────────────────────────────────────────────

    @staticmethod
    def extract_text_from_pdf(raw_bytes: bytes) -> str:
        """Extract plain text from PDF bytes using PyMuPDF."""
        doc = fitz.open(stream=raw_bytes, filetype="pdf")
        pages: list[str] = []
        for page in doc:
            pages.append(page.get_text("text"))  # type: ignore[arg-type]
        doc.close()
        return "\n".join(pages)

    # ── Regex masking ─────────────────────────────────────────────────────────

    @staticmethod
    def _apply_regex_masks(
        text: str, manifest: RedactionManifest
    ) -> str:
        counters: dict[str, int] = {}

        for pattern, category in _RegexPatterns.ALL:
            def _replace(m: re.Match, cat: str = category) -> str:
                counters[cat] = counters.get(cat, 0) + 1
                placeholder = f"[{cat}_{counters[cat]:03d}]"
                manifest.add(
                    Redaction(
                        original=m.group(),
                        replacement=placeholder,
                        category=cat,
                        start=m.start(),
                        end=m.end(),
                    )
                )
                return placeholder

            text = pattern.sub(_replace, text)

        return text

    # ── NER masking ───────────────────────────────────────────────────────────

    def _apply_ner_masks(
        self, text: str, manifest: RedactionManifest
    ) -> str:
        nlp = self._load_nlp()
        counters: dict[str, int] = {}

        # Process in chunks to respect spaCy's max_length
        chunk_size = 100_000
        chunks = [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]
        masked_chunks: list[str] = []

        for chunk in chunks:
            doc = nlp(chunk)
            result = chunk
            # Process in reverse to preserve offsets
            for ent in reversed(doc.ents):
                label = _NER_LABEL_MAP.get(ent.label_)
                if label is None:
                    continue
                counters[label] = counters.get(label, 0) + 1
                placeholder = f"[{label}_{counters[label]:03d}]"
                manifest.add(
                    Redaction(
                        original=ent.text,
                        replacement=placeholder,
                        category=label,
                        start=ent.start_char,
                        end=ent.end_char,
                    )
                )
                result = result[: ent.start_char] + placeholder + result[ent.end_char :]
            masked_chunks.append(result)

        return "".join(masked_chunks)

    # ── Public API ────────────────────────────────────────────────────────────

    def process_pdf_bytes(
        self, raw_bytes: bytes
    ) -> tuple[str, dict]:
        """
        Full pipeline: extract → regex mask → NER mask.

        Returns
        -------
        anonymised_text : str
            Text with all PII replaced by typed placeholders.
        manifest : dict
            Serialisable audit record of every redaction performed.
        """
        raw_text = self.extract_text_from_pdf(raw_bytes)
        logger.info("Extracted %d characters from PDF.", len(raw_text))

        manifest = RedactionManifest()

        # Stage 1: structured patterns
        stage1_text = self._apply_regex_masks(raw_text, manifest)
        logger.info("Regex masking: %d entities redacted.", len(manifest.redactions))

        # Stage 2: NER
        stage2_text = self._apply_ner_masks(stage1_text, manifest)
        logger.info(
            "NER masking complete. Total redactions: %d | Breakdown: %s",
            len(manifest.redactions),
            manifest.entity_counts,
        )

        return stage2_text, {
            "total_redactions": len(manifest.redactions),
            "entity_counts": manifest.entity_counts,
            "redactions": [
                {
                    "replacement": r.replacement,
                    "category": r.category,
                }
                for r in manifest.redactions
            ],
        }

    def process_text(self, raw_text: str) -> tuple[str, dict]:
        """Process pre-extracted text (e.g., from a URL scrape)."""
        manifest = RedactionManifest()
        stage1 = self._apply_regex_masks(raw_text, manifest)
        stage2 = self._apply_ner_masks(stage1, manifest)
        return stage2, {
            "total_redactions": len(manifest.redactions),
            "entity_counts": manifest.entity_counts,
            "redactions": [
                {"replacement": r.replacement, "category": r.category}
                for r in manifest.redactions
            ],
        }
