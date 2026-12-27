import dataclasses
import pathlib
from typing import Any


@dataclasses.dataclass(frozen=True)
class InputSection:
    """
    Information about one input section in the linker map file.

    Each input section always comes from a specific object file and has a specific input section name.
    The input section contains one or more symbols.
    """

    name: str
    """ Name of the input section, e.g. ".text.foo" or "*fill*" """

    object_file_name: str | None
    """ Either the name (with extension) of the object file this section came from, or
        None if there is no object file. """

    archive_file_name: str | None
    """ If this section is from an object in an archive file, this gives the name (with extension) of the archive file. """

    object_file_path: pathlib.PurePath | None
    """ Full path to the object file, if known.
    Note: This might be a relative or absolute path depending on how your linker was invoked, and whether the object
    comes from a toolchain library or from the codebase being linked.
    Note: This is generally only known for object files passed to the linker directly, rather than via an archive
    file.
    """

    archive_file_path: pathlib.PurePath | None
    """ Full path to the archive file, if known and the section comes from an archive file.
    Note: This might be a relative or absolute path depending on how your linker was invoked, and whether the archive
    comes from a toolchain library or from the codebase being linked.
    """

    vma: int
    """ The VMA of this section (address it will be at when the app runs) """

    size: int
    """ How much space the input section takes up in the output file. """

    output_section: str
    """ Section of the output elf file that this input section ended up in. """

    symbols: list[tuple[int, bytes]] = dataclasses.field(default_factory=list)
    """ Map of VMA addresses to (mangled) symbol names in this input section.
        Note: This is NOT a dict because multiple symbols can have the same address. """


@dataclasses.dataclass(frozen=True)
class OutputSection:
    """
    Information about one output section in the linker map file.

    Each output section corresponds to a top-level section defined in the linker script.
    """

    name: str
    """ Name of the output section, e.g. '.text' """

    vma_to_lma_offset: int | None
    """
    VMA to LMA offset of the output section, if known.

    Note that toolchains other than GNU may not include this information in the map file.
    Also note that, with GNU toolchain, this can sometimes be set for sections where it doesn't make sense,
    e.g. .bss and heap/stack sections. Additional logic outside of the memory map parser may be required to
    determine which sections _actually_ have initializer data at an LMA.
    """


@dataclasses.dataclass
class MapFile:
    input_sections: list[InputSection]
    """ Input sections in the map file.
    Note that this cannot be a dict by name because multiple different input sections may have the same name."""

    output_sections: dict[str, OutputSection]
    """ Output sections in the map file, by name """

    def asdict(self) -> dict[str, Any]:
        """
        Convert the parsed map to a dict representation.
        """
        return {
            "input_sections": [dataclasses.asdict(sect) for sect in self.input_sections],
            "output_sections": {name: dataclasses.asdict(sect) for name, sect in self.output_sections.items()},
        }


class MapFileParseError(RuntimeError):
    pass
