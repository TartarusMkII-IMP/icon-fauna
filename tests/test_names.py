"""Tests for reading item names from materials.csv."""

import pytest

from tests.conftest import FIXTURES, PROJECT_DIR
from fauna.names import MaterialsFileError, display_name, load_materials


def test_real_materials_file_loads():
    """Tartarus's real file loads with all 370 items."""
    materials = load_materials(PROJECT_DIR / "data" / "materials.csv")
    assert len(materials) == 370
    assert materials["RAT"].readable_name == "Basic Rations"
    assert materials["RAT"].category == "Consumables (Basic)"


def test_lookup_ignores_case_and_falls_back_to_bare_ticker():
    materials = load_materials(FIXTURES / "sample_materials.csv")
    assert display_name(materials, "rat") == "Basic Rations"
    assert display_name(materials, " DW ") == "Drinking Water"
    assert display_name(materials, "xyz") == "XYZ"  # unknown: bare ticker, never a made-up name


def test_columns_are_read_by_name_not_position(tmp_path):
    """The columns can be in any order, because they are read by their header names."""
    path = tmp_path / "materials.csv"
    path.write_text("category,readable_name,ticker,fio_name\nLiquids,Water,H2O,water\n",
                    encoding="utf-8")
    assert display_name(load_materials(path), "h2o") == "Water"


def test_fio_name_kept_exactly(tmp_path):
    """fio_name may contain deliberate typos; we never change it."""
    path = tmp_path / "materials.csv"
    path.write_text("ticker,fio_name,readable_name,category\n"
                    "WAI,weakArtificalIntelligence,Weak AI,Software\n", encoding="utf-8")
    assert load_materials(path)["WAI"].fio_name == "weakArtificalIntelligence"


@pytest.mark.parametrize("content, message", [
    ("ticker,name\nRAT,Basic Rations\n", "expected columns"),
    ("ticker,fio_name,readable_name,category,extra\nRAT,r,R,C,x\n", "expected columns"),
    ("", "expected columns"),
    ("ticker,fio_name,readable_name,category\n", "no items"),
])
def test_wrong_files_stop_with_a_clear_message(tmp_path, content, message):
    path = tmp_path / "materials.csv"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(MaterialsFileError, match=message):
        load_materials(path)


def test_missing_file(tmp_path):
    with pytest.raises(MaterialsFileError, match="missing"):
        load_materials(tmp_path / "materials.csv")
