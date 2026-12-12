"""Central registry of application blueprints."""
from collections.abc import Iterable
import os
from typing import NamedTuple

from flask import Blueprint, Flask

from app.projects.professional_positioning import bp as positioning_bp, public_bp as positioning_public_bp
from app.projects.professional_positioning import models as _positioning_models
from app.main import bp as main_bp
from app.projects.todolist import bp as todolist_bp
from app.projects.countries import bp as countries_bp
from app.projects.memory import bp as memory_bp
from app.projects.musculation import bp as musculation_bp
from app.projects.phaser import bp as phaser_bp
from app.projects.charts import bp as charts_bp
from app.projects.game_of_life import bp as game_of_life_bp
from app.projects.game_of_life_3d import bp as game_of_life_3d_bp
from app.projects.viewer360 import bp as viewer_360_bp
from app.projects.projet_test import bp as projet_test_bp
from app.projects.gpt_from_scratch import bp as gpt_from_scratch_bp
from app.projects.a_star import bp as a_star_bp
from app.projects.sudoku import bp as sudoku_bp
from app.experiences import bp as experiences_bp
from app.realizations import bp as realizations_bp
from app.projects.chess_programming import bp as chess_programming_bp
from app.projects.connect_four import bp as connect_four_bp
from app.projects.snake import bp as snake_bp
from app.projects.snow_layers import bp as snow_layers_bp
from app.projects.tetris import bp as tetris_bp
from app.projects.shortest_path import bp as shortest_path_bp
from app.projects.prey_predator import bp as prey_predator_bp


class BlueprintRegistration(NamedTuple):
    blueprint: Blueprint
    url_prefix: str


BLUEPRINT_REGISTRY: tuple[BlueprintRegistration, ...] = (
    BlueprintRegistration(main_bp, "/"),
    BlueprintRegistration(positioning_bp, "/projects/professional_positioning"),
    BlueprintRegistration(positioning_public_bp, "/positioning"),
    BlueprintRegistration(todolist_bp, "/projects/todolist"),
    BlueprintRegistration(countries_bp, "/projects/countries"),
    BlueprintRegistration(memory_bp, "/projects/memory"),
    BlueprintRegistration(musculation_bp, "/projects/musculation"),
    BlueprintRegistration(phaser_bp, "/projects/phaser"),
    BlueprintRegistration(charts_bp, "/projects/charts"),
    BlueprintRegistration(game_of_life_bp, "/projects/game_of_life"),
    BlueprintRegistration(game_of_life_3d_bp, "/projects/game_of_life_3d"),
    BlueprintRegistration(viewer_360_bp, "/projects/viewer360"),
    BlueprintRegistration(projet_test_bp, "/projects/projet_test"),
    BlueprintRegistration(gpt_from_scratch_bp, "/projects/gpt_from_scratch"),
    BlueprintRegistration(a_star_bp, "/projects/a_star"),
    BlueprintRegistration(sudoku_bp, "/projects/sudoku"),
    BlueprintRegistration(chess_programming_bp, "/projects/chess_programming"),
    BlueprintRegistration(connect_four_bp, "/projects/connect_four"),
    BlueprintRegistration(snake_bp, "/projects/snake"),
    BlueprintRegistration(snow_layers_bp, "/projects/snow_layers"),
    BlueprintRegistration(tetris_bp, "/projects/tetris"),
    BlueprintRegistration(shortest_path_bp, "/projects/shortest_path"),
    BlueprintRegistration(prey_predator_bp, "/projects/prey_predator"),
    BlueprintRegistration(experiences_bp, "/experiences"),
    BlueprintRegistration(realizations_bp, "/realizations"),
)


def iter_blueprints() -> Iterable[BlueprintRegistration]:
    """Return every explicit application route registration in a stable order."""
    return BLUEPRINT_REGISTRY


def register_blueprints(app: Flask) -> None:
    """Register the explicit blueprint registry and import migration models."""

    # Importer les modèles pour créer les tables
    from app.projects.charts import models as _charts_models
    from app.projects.musculation import models as _muscu_models

    for registration in iter_blueprints():
        if registration.blueprint is positioning_bp and os.getenv("POSITIONING_HUB_ORIGIN"):
            continue
        app.register_blueprint(
            registration.blueprint, url_prefix=registration.url_prefix
        )
