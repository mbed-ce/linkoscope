import dataclasses


@dataclasses.dataclass
class InputSection:
    """
    Information about one input section in the linker map file.

    Each input section always comes from a specific object file and has a specific input section name.
    The input section contains one or more symbols.
    """

    name: str
    """ Name of the input section, e.g. ".text.foo" or "*fill*" """

    object_file_name: str | None
    """ Either the name of the object file, or
        None if there is no object file. """

    archive_file_name: str | None
    """ If this section is from an object in an archive file, this gives the name of the archive file. """

    vma: int
    """ The VMA of this section (address it will be at when the app runs) """

    size: int
    """ How much space the input section takes up in the output file. """

    output_section: str
    """ Section of the output elf file that this input section ended up in.
        This will correspond to a top-level section defined in the linker script. """

    output_section_vma_to_lma_offset: int
    """ VMA to LMA offset of the output section. """

    symbols: list[tuple[int, bytes]] = dataclasses.field(default_factory=list)
    """ Map of VMA addresses to (mangled) symbol names in this input section.
        Note: This is NOT a dict because multiple symbols can have the same address. """


class MapFileParseError(RuntimeError):
    pass
