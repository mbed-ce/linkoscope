import pathlib
import tempfile

import pytest

import linkoscope
from linkoscope import InputSection, MapFileParseError
from linkoscope.linker_map_to_json import linker_map_to_json

THIS_SCRIPT_DIR = pathlib.Path(__file__).parent


def test_simple_gnu_map_file_parsing() -> None:
    """
    Test that we can parse a constructed test memory map and get the expected results.
    """
    symbols_in_map = linkoscope.parse_sections(THIS_SCRIPT_DIR / "test_simple_gcc_map_file.map")

    assert symbols_in_map == [
        InputSection(
            name=".text",
            object_file_name="testObj1.obj",
            archive_file_name=None,
            vma=0x10000000,
            size=4,
            output_section=".text",
            output_section_vma_to_lma_offset=0,
            symbols=[(0x10000000, b"sym1"), (0x10000002, b"sym2")],
        ),
        InputSection(
            name=".text.longInputSectionName",
            object_file_name="testObj2.o",
            archive_file_name=None,
            vma=0x10000004,
            size=3,
            output_section=".text",
            output_section_vma_to_lma_offset=0,
            symbols=[(0x10000004, b"sym3")],
        ),
        InputSection(
            name="*fill*",
            object_file_name=None,
            archive_file_name=None,
            vma=0x10000007,
            size=1,
            output_section=".text",
            output_section_vma_to_lma_offset=0,
            symbols=[],
        ),
        InputSection(
            name=".text.longInputSectionName2",
            object_file_name="testObj3.o",
            archive_file_name="libbaz.a",
            vma=0x10000008,
            size=4,
            output_section=".text",
            output_section_vma_to_lma_offset=0,
            symbols=[(0x10000008, b"sym4")],
        ),
        InputSection(
            name=".text.shortSec",
            object_file_name="testObj4.o",
            archive_file_name="libbaz.a",
            vma=0x1000000C,
            size=4,
            output_section=".text",
            output_section_vma_to_lma_offset=0,
            symbols=[(0x1000000C, b"sym5")],
        ),
        InputSection(
            name=".text.optimizedFunc.part.0",
            object_file_name="testObj2.o",
            archive_file_name=None,
            vma=0x10000010,
            size=4,
            output_section=".text",
            output_section_vma_to_lma_offset=0,
            symbols=[(0x10000010, b"sym6")],
        ),
        InputSection(
            name="CodeQuickAccess.ramFunc",
            object_file_name="testObj2.o",
            archive_file_name=None,
            vma=0x10000014,
            size=4,
            output_section=".text",
            output_section_vma_to_lma_offset=0,
            symbols=[(0x10000014, b"sym7")],
        ),
        InputSection(
            name=".text.short2",
            object_file_name="testObj4.o",
            archive_file_name="libbaz.a",
            vma=0x10000018,
            size=4,
            output_section=".text",
            output_section_vma_to_lma_offset=0,
            symbols=[],
        ),
    ]


def test_empty_file_raises_error() -> None:
    """
    Test that trying to parse an empty file generates an error.
    """
    with pytest.raises(MapFileParseError):
        linkoscope.parse_sections(THIS_SCRIPT_DIR / "blank_file.txt")


def test_smoke_parse_mbed_map_file() -> None:
    """
    Smoke test: Verify that parsing an Mbed map file produces the historic result.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpfile_path = pathlib.Path(tmpdir) / "parsed_map.json"
        linker_map_to_json(THIS_SCRIPT_DIR / "smoke" / "mbed_example_map_file.map", tmpfile_path)

        assert tmpfile_path.read_text(encoding="utf-8") == (
            THIS_SCRIPT_DIR / "smoke" / "mbed_example_map_file.json"
        ).read_text(encoding="utf-8")
