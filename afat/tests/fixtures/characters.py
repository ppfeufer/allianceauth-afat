"""
Character and ownership fixtures for AFAT tests.
"""

# Standard Library
import datetime as dt

# Django
from django.utils import timezone
from django.utils.crypto import get_random_string

# Django ESI
from esi.models import Scope, Token

# Alliance Auth
from allianceauth.authentication.models import CharacterOwnership, User
from allianceauth.eveonline.models import (
    EveAllianceInfo,
    EveCharacter,
    EveCorporationInfo,
)
from allianceauth.tests.auth_utils import AuthUtils


def dt_eveformat(my_dt: dt.datetime) -> str:
    my_dt_2 = dt.datetime(
        my_dt.year,
        my_dt.month,
        my_dt.day,
        my_dt.hour,
        my_dt.minute,
        my_dt.second,
    )
    return my_dt_2.isoformat()


def _generate_token(
    character_id: int,
    character_name: str,
    owner_hash: str | None = None,
    access_token: str = "access_token",
    refresh_token: str = "refresh_token",
    scopes: list[str] | None = None,
    timestamp_dt: dt.datetime | None = None,
    expires_in: int = 1200,
) -> dict:
    if timestamp_dt is None:
        timestamp_dt = timezone.now()

    if scopes is None:
        scopes = [
            "esi-mail.read_mail.v1",
            "esi-wallet.read_character_wallet.v1",
            "esi-universe.read_structures.v1",
        ]

    if owner_hash is None:
        owner_hash = get_random_string(length=28)

    return {
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": expires_in,
        "refresh_token": refresh_token,
        "timestamp": int(timestamp_dt.timestamp()),
        "CharacterID": character_id,
        "CharacterName": character_name,
        "ExpiresOn": dt_eveformat(timestamp_dt + dt.timedelta(seconds=expires_in)),
        "Scopes": " ".join(scopes),
        "TokenType": "Character",
        "CharacterOwnerHash": owner_hash,
        "IntellectualProperty": "EVE",
    }


def _store_as_token(token: dict, user: object) -> Token:
    character_tokens = user.token_set.filter(character_id=token["CharacterID"])

    if character_tokens.exists():
        token["CharacterOwnerHash"] = character_tokens.first().character_owner_hash

    obj = Token.objects.create(
        access_token=token["access_token"],
        refresh_token=token["refresh_token"],
        user=user,
        character_id=token["CharacterID"],
        character_name=token["CharacterName"],
        token_type=token["TokenType"],
        character_owner_hash=token["CharacterOwnerHash"],
    )

    for scope_name in token["Scopes"].split(" "):
        scope, _ = Scope.objects.get_or_create(name=scope_name)
        obj.scopes.add(scope)

    return obj


def add_new_token(
    user: User,
    character: EveCharacter,
    scopes: list[str] | None = None,
    owner_hash: str | None = None,
) -> Token:
    return _store_as_token(
        token=_generate_token(
            character_id=character.character_id,
            character_name=character.character_name,
            owner_hash=owner_hash,
            scopes=scopes,
        ),
        user=user,
    )


def add_character_to_user(
    user: User,
    character: EveCharacter,
    is_main: bool = False,
    scopes: list[str] | None = None,
    disconnect_signals: bool = False,
) -> CharacterOwnership:
    if not scopes:
        scopes = ["publicData"]

    alliance = None
    if character.alliance_id:
        alliance, _ = EveAllianceInfo.objects.update_or_create(
            alliance_id=character.alliance_id,
            defaults={
                "alliance_name": character.alliance_name,
                "alliance_ticker": character.alliance_ticker,
                "executor_corp_id": character.corporation_id,
            },
        )

    EveCorporationInfo.objects.update_or_create(
        corporation_id=character.corporation_id,
        defaults={
            "corporation_name": character.corporation_name,
            "corporation_ticker": character.corporation_ticker,
            "member_count": 99,
            "alliance": alliance,
        },
    )

    if disconnect_signals:
        AuthUtils.disconnect_signals()

    add_new_token(user=user, character=character, scopes=scopes)

    if is_main:
        user.profile.main_character = character
        user.profile.save()
        user.save()

    if disconnect_signals:
        AuthUtils.connect_signals()

    return CharacterOwnership.objects.get(
        user=user,
        character=character,
    )
