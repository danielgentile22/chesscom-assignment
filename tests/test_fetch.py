from coach.fetch import _clean_opening, game_id_from_url, parse_game
from coach.models import Color


def test_parse_archive_entry(blitz_game):
    assert blitz_game.id == "live-189442583498"
    assert blitz_game.result == "0-1"
    assert blitz_game.white.username == "Tenergy19"
    assert blitz_game.color_of("hikaru") == Color.BLACK
    assert blitz_game.opening == "Sicilian Defense Open Dragon Yugoslav Attack"


def test_variants_and_unfinished_games_are_skipped():
    assert parse_game({"rules": "chess960", "pgn": "1. e4 *"}) is None
    assert parse_game({"rules": "chess", "pgn": ""}) is None


def test_game_id_keeps_live_and_daily_apart():
    assert game_id_from_url("https://www.chess.com/game/live/42") == "live-42"
    assert game_id_from_url("https://www.chess.com/game/daily/42") == "daily-42"


def test_opening_names_lose_move_lists():
    slug = "Caro-Kann-Defense-Exchange-Variation...5.c3-g6-6.Nf3-Bg7-7.O-O"
    assert _clean_opening(slug) == "Caro-Kann Defense Exchange Variation"
    assert _clean_opening("Modern-Defense-with-1-e4-2.Nc3-Bg7-3.g3") == "Modern Defense"
    assert _clean_opening("Vienna-Game") == "Vienna Game"
