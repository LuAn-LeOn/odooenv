from odooenv.core.compatibility import get_compatibility, supported_odoo_versions


def test_supported_versions_are_newest_first():
    assert supported_odoo_versions() == ["20.0", "19.0", "18.0"]


def test_odoo_20_uses_official_image():
    compatibility = get_compatibility("20.0")
    assert compatibility.image == "odoo:20.0"
    assert compatibility.postgres_version == "16"
    assert compatibility.mode == "official"
