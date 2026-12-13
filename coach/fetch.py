"""Stage 1: fetch a player's recent games from Chess.com's Published Data API."""

from __future__ import annotations

import io
import os
from urllib.parse import urlparse

import chess.pgn
import httpx

from coach.models import Game, Side

API = "https://api.chess.com/pub"
DEFAULT_USER_AGENT = "chess-coach-take-home/0.1"
RECENT_GAMES = 20
MAX_ARCHIVES = 6  # months to walk back before giving up


class PlayerNotFound(Exception):
    pass


def _client() -> httpx.AsyncClient:
    ua = os.environ.get("CHESSCOM_USER_AGENT") or DEFAULT_USER_AGENT
    return httpx.AsyncClient(headers={"User-Agent": ua}, timeout=20.0, follow_redirects=True)


def game_id_from_url(url: str) -> str:
    """'https://www.chess.com/game/live/123' -> 'live-123'. Live and daily ids can collide."""
    parts = [p for p in urlparse(url).path.split("/") if p]
    return f"{parts[-2]}-{parts[-1]}" if len(parts) >= 2 else parts[-1]


def opening_from_pgn(pgn: str) -> str | None:
    headers = chess.pgn.read_headers(io.StringIO(pgn))
    if headers is None:
        return None
    eco_url = headers.get("ECOUrl")
    if eco_url:
        return _clean_opening(eco_url.rstrip("/").rsplit("/", 1)[-1])
    return headers.get("Opening")


def _clean_opening(slug: str) -> str:
    """'Caro-Kann-Defense-Exchange-Variation...5.c3-g6' -> 'Caro-Kann Defense Exchange ...'."""
    name = slug.split("...", 1)[0]
    words: list[str] = []
    for word in name.split("-"):
        if word[:1].isdigit():
            break
        words.append(word)
    while words and words[-1].lower() in {"with", "and", "of", "the"}:
        words.pop()
    text = " ".join(words)
    for name in _HYPHENATED_OPENINGS:
        text = text.replace(name.replace("-", " "), name)
    return text


_HYPHENATED_OPENINGS = ("Caro-Kann", "Nimzo-Indian", "Bogo-Indian", "Nimzo-Larsen")


def parse_game(raw: dict) -> Game | None:
    """Turn one archive entry into a Game; None for variants or entries without moves."""
    if raw.get("rules") != "chess" or not raw.get("pgn"):
        return None
    headers = chess.pgn.read_headers(io.StringIO(raw["pgn"]))
    result = headers.get("Result", "*") if headers else "*"
    if result == "*":
        return None
    return Game(
        id=game_id_from_url(raw["url"]),
        url=raw["url"],
        pgn=raw["pgn"],
        white=Side(**{k: raw["white"].get(k) for k in ("username", "rating", "result")}),
        black=Side(**{k: raw["black"].get(k) for k in ("username", "rating", "result")}),
        time_class=raw.get("time_class", ""),
        time_control=str(raw.get("time_control", "")),
        end_time=int(raw.get("end_time", 0)),
        rated=bool(raw.get("rated", False)),
        opening=opening_from_pgn(raw["pgn"]),
        result=result,
    )


async def recent_games(username: str, limit: int = RECENT_GAMES) -> list[Game]:
    """The player's last `limit` finished standard-chess games, newest first."""
    username = username.strip().lower()
    async with _client() as client:
        resp = await client.get(f"{API}/player/{username}/games/archives")
        if resp.status_code == 404:
            raise PlayerNotFound(username)
        resp.raise_for_status()
        archives: list[str] = resp.json().get("archives", [])

        games: list[Game] = []
        for archive_url in reversed(archives[-MAX_ARCHIVES:]):
            resp = await client.get(archive_url)
            resp.raise_for_status()
            month = [g for g in map(parse_game, resp.json().get("games", [])) if g]
            games.extend(month)
            if len(games) >= limit:
                break

    games.sort(key=lambda g: g.end_time, reverse=True)
    return games[:limit]


async def find_game(username: str, game_id: str) -> Game:
    for game in await recent_games(username):
        if game.id == game_id:
            return game
    raise KeyError(f"game {game_id} is not among {username}'s recent games")
