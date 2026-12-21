"""Datenmodell und Laden der Run-Profile (YAML)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,23}$")
MAX_MILESTONES = 99


def _check_id(value: str, what: str) -> str:
    if not ID_PATTERN.match(value):
        raise ValueError(
            f"{what} '{value}' ist ungültig: nur a-z, 0-9 und _, mit Buchstabe beginnen, höchstens 24 Zeichen"
        )
    return value


def _check_script(value: str, what: str) -> str:
    if value.count("{") != value.count("}"):
        raise ValueError(f"{what}: geschweifte Klammern sind nicht ausgeglichen")
    if '"' in value and value.count('"') % 2:
        raise ValueError(f"{what}: Anführungszeichen sind nicht ausgeglichen")
    if not value.strip():
        raise ValueError(f"{what}: darf nicht leer sein")
    return value.strip()


class Milestone(BaseModel):
    id: str
    name_de: str = Field(min_length=1)
    name_en: str = Field(min_length=1)
    trigger: str
    target_month: Optional[int] = Field(default=None, ge=0)

    @field_validator("id")
    @classmethod
    def valid_id(cls, v: str) -> str:
        return _check_id(v, "Meilenstein-ID")

    @field_validator("trigger")
    @classmethod
    def valid_trigger(cls, v: str) -> str:
        return _check_script(v, "trigger")


class Profile(BaseModel):
    id: str
    name_de: str = Field(min_length=1)
    name_en: str = Field(min_length=1)
    description_de: str = ""
    description_en: str = ""
    milestones: list[Milestone] = Field(min_length=1)
    checklist: Optional[str] = None

    @field_validator("id")
    @classmethod
    def valid_id(cls, v: str) -> str:
        return _check_id(v, "Profil-ID")

    @field_validator("checklist")
    @classmethod
    def valid_checklist(cls, v: Optional[str]) -> Optional[str]:
        return None if v is None else _check_script(v, "checklist")

    @model_validator(mode="after")
    def unique_milestones(self) -> "Profile":
        if len(self.milestones) > MAX_MILESTONES:
            raise ValueError(f"höchstens {MAX_MILESTONES} Meilensteine je Profil")
        seen: set[str] = set()
        for m in self.milestones:
            if m.id in seen:
                raise ValueError(f"Meilenstein-ID '{m.id}' kommt doppelt vor")
            seen.add(m.id)
        return self


class ProfileError(Exception):
    """Ein Profil konnte nicht geladen werden; die Meldung nennt Datei und Grund."""


def load_profile(path: Path) -> Profile:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ProfileError(f"{path.name}: YAML-Fehler: {exc}") from exc
    if not isinstance(data, dict):
        raise ProfileError(f"{path.name}: Profil muss ein YAML-Objekt sein")
    try:
        return Profile.model_validate(data)
    except ValidationError as exc:
        lines = [f"{path.name}: Profil ist ungültig"]
        for err in exc.errors():
            where = ".".join(str(p) for p in err["loc"]) or "(Profil)"
            lines.append(f"  - {where}: {err['msg']}")
        raise ProfileError("\n".join(lines)) from exc


def load_profiles(folder: Path) -> list[Profile]:
    files = sorted(folder.glob("*.yaml")) + sorted(folder.glob("*.yml"))
    if not files:
        raise ProfileError(f"Keine Profile in {folder} gefunden")
    profiles = [load_profile(f) for f in files]
    seen: set[str] = set()
    for p in profiles:
        if p.id in seen:
            raise ProfileError(f"Profil-ID '{p.id}' kommt in mehreren Dateien vor")
        seen.add(p.id)
    return profiles
