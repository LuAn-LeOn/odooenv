from __future__ import annotations

from importlib.resources import files

from jinja2 import Environment as JinjaEnvironment
from jinja2 import StrictUndefined


def render_template(template_name: str, **context: object) -> str:
    template_path = files("odooenv.templates").joinpath(template_name)
    source = template_path.read_text(encoding="utf-8")
    environment = JinjaEnvironment(
        undefined=StrictUndefined,
        autoescape=False,
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return environment.from_string(source).render(**context)
