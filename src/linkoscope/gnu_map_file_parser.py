"""
Copyright (c) 2016-2019 ARM Limited, 2026 Jamie Smith. All rights reserved.

SPDX-License-Identifier: Apache-2.0

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
"""

from __future__ import annotations

import pathlib
import warnings

from linkoscope.types import InputSection, MapFile, MapFileParseError, OutputSection

"""
 memap term glossary, for code reviewers and for developers working on this script
 --------------------------------------------------------------------------------------------

 - Module: In this script, a module refers to the code library (i.e. the .o file) where an object came from.
 - Symbol: Any entity declared in the program that has a global address.  Generally this means any global
     variables and all functions.  Note that symbol names have to be alphanumeric, so C++ implemented
     "mangling" to encode class and function names as valid symbol names.  This means that C++ symbols will look
     like "_ZN4mbed8AnalogIn6_mutexE" to the linker.  You can use the "c++filt" tool to convert those back
     into a human readable name like "mbed::AnalogIn::_mutex."
 - Section: A logical region of an elf of object file.  Each section has a specific name and occupies contiguous memory.
     It's a vague term.
 - Input section: The section in the object (.o/.obj) file that a symbol comes from.  It generally has a specific name,
     e.g. a function could be from the .text.my_function input section.
 - Output section: The section in the linked application file (.elf) that a symbol has been put into.  The output
     section *might* match the input section, but not always! A linker script can happily put stuff from
     any input section into any output section if so desired.
 - VMA (Virtual Memory Address): The address that an output section will have when the application runs.
     Note that this name is something of a misnomer as it is inherited from desktop Linux.  There is no virtual
     memory on microcontrollers!  A better name would be RMA (Runtime Memory Address), but oh well.
 - LMA (Load Memory Address): The address that an output section is loaded from in flash when the program boots.
 - .bss: Output section for global variables which have zero values at boot.  This region of RAM is zeroed at boot.
 - .data: Output section for global variables with nonzero default values.  This region is copied, as a single block
    of data, from the LMA to the VMA at boot.
 - .text: Output section for code and constant data (e.g. the values of constant arrays).  This region
    is mapped directly into flash and does not need to be copied at runtime.
"""

import re
from typing import TextIO

RE_OBJECT_FILE = re.compile(r"^([^ ]+\.o(?:bj)?)$")
RE_LIBRARY_OBJECT = re.compile(r"^([^ ]+lib.+\.a)\((.+\.o(?:bj)?)\)$")
RE_STD_SECTION = re.compile(r"^ .*0x(\w{8,16})\s+0x(\w+)\s(.+)$")
RE_FILL_SECTION = re.compile(r" *\*fill\*\s+0x(\w{8,16})\s+0x(\w+).*$")
RE_TRANS_FILE = re.compile(r"^(.+\/|.+\.ltrans.o(bj)?)$")
OBJECT_EXTENSIONS = (".o", ".obj")

# Parses a line beginning a new output section in the map file that has a load address
# Groups:
# 1 = section name, including dot
# 2 = in-memory address, hex, no 0x
# 3 = section size
# 4 = load address, i.e. where is the data for this section stored in flash
RE_OUTPUT_SECTION_WITH_LOAD_ADDRESS = re.compile(r"^(.\w+) +0x([0-9a-f]+) +0x([0-9a-f]+) +load address +0x([0-9a-f]+)")

# Parses a line beginning a new output section in the map file does not have a load address
# Groups:
# 1 = section name, including dot
# 2 = in-memory address, hex, no 0x
# 3 = section size
# 4 = load address, i.e. where is the data for this section stored in flash
RE_OUTPUT_SECTION_NO_LOAD_ADDRESS = re.compile(r"^(.\w+) +0x([0-9a-f]+) +0x([0-9a-f]+)")

# Gets the input section name from the line, if it exists.
# Input section names are always indented 1 space and may or may not begin with a dot.
# It can also capture "*fill*" instead of something that looks like a section name.
RE_INPUT_SECTION_NAME = re.compile(r"^ ((?:\.?\w+(?:\.\w+)*)|(?:\*fill\*))")

# Checks if this is a line with a symbol name in the current section.
# Symbol names are always indented more than 1 space and have an address, then the symbol name.
# Groups:
# 1 = address (hex, no 0x)
# 2 = symbol name
RE_SYMBOL_IN_SECTION = re.compile(r"^ +0x(\w{8,16}) +(\w+)$")

# Checks if a path looks like an absolute Windows path
RE_LOOKS_LIKE_ABSOLUTE_WINDOWS_PATH = re.compile(r"^[A-Z]:[/\\]")


def check_new_output_section(line: str) -> tuple[str, int] | None:
    """
    Check whether a new output section in a map file has been detected

    Positional arguments:
    line - the line to check for a new section

    return value - Tuple of (name, vma to lma offset), if a new section was found, None
                   otherwise
    The vma to lma offset is the offset to be added to a memory address to get the
    address where it's loaded from.  If this is zero, the section is not loaded from flash to RAM at startup.
    """
    match = re.match(RE_OUTPUT_SECTION_WITH_LOAD_ADDRESS, line)
    if match:
        section_name = match.group(1)
        memory_address = int(match.group(2), 16)
        load_address = int(match.group(4), 16)
        load_addr_offset = load_address - memory_address
    else:
        match = re.match(RE_OUTPUT_SECTION_NO_LOAD_ADDRESS, line)
        if not match:
            return None
        section_name = match.group(1)
        load_addr_offset = 0

    # Strangely, GCC still generates load address info for sections that are not loaded, such as .bss.
    # For now, suppress this for all sections other than .data.
    if section_name != ".data":
        load_addr_offset = 0

    return section_name, load_addr_offset


def check_input_section(line: str) -> str | None:
    """
    Check whether a new input section in a map file has been detected.

    Positional arguments:
    line - the line to check for a new section

    return value - Input section name if found, None otherwise
    """
    match = re.match(RE_INPUT_SECTION_NAME, line)
    if not match:
        return None

    return match.group(1)


def _string_to_path(string: str) -> pathlib.PurePath:
    """
    Convert a string to a path object. Uses heuristic to try and detect Windows-style paths.
    """
    if "\\" in string or RE_LOOKS_LIKE_ABSOLUTE_WINDOWS_PATH.match(string):
        return pathlib.PureWindowsPath(string)
    else:
        return pathlib.PurePosixPath(string)


def parse_object_name(line: str) -> tuple[pathlib.PurePath | None, str | None, pathlib.PurePath | None, str | None]:
    """
    Parse a path to object file

    Positional arguments:
    line - the path to parse the object and module name from

    return value - (object file path, object file name, archive file path, archive file name)
    """
    if re.match(RE_TRANS_FILE, line):
        return None, None, None, None

    test_re_loose_obj_file_name = re.match(RE_OBJECT_FILE, line)

    if test_re_loose_obj_file_name:
        obj_path = _string_to_path(test_re_loose_obj_file_name.group(1))
        return obj_path, obj_path.name, None, None

    else:
        test_re_obj_name = re.match(RE_LIBRARY_OBJECT, line)

        if test_re_obj_name:
            archive_path = _string_to_path(test_re_obj_name.group(1))
            obj_name = test_re_obj_name.group(2)
            return None, obj_name, archive_path, archive_path.name
        else:
            if not line.startswith("LONG") and not line.startswith("BYTE") and not line.startswith("linker stubs"):
                warnings.warn(f"Unknown object name found in GCC map file: {line}", stacklevel=2)
            return None, None, None, None


def parse_section(
    line: str,
) -> tuple[pathlib.PurePath | None, str | None, pathlib.PurePath | None, str | None, int, int]:
    """
    Parse data from a section of gcc map file describing one symbol in the code.

    examples:
                    0x00004308       0x7c ./BUILD/K64F/GCC_ARM/spi_api.o
     .text          0x00000608      0x198 ./BUILD/K64F/HAL_CM4.o

    Positional arguments:
    line - the line to parse a section from

    Returns tuple of (object name, archive name, start addr, size)
    """
    is_fill = re.match(RE_FILL_SECTION, line)
    if is_fill:
        o_start_addr = int(is_fill.group(1), 16)
        o_size = int(is_fill.group(2), 16)
        return None, None, None, None, o_start_addr, o_size

    is_section = re.match(RE_STD_SECTION, line)
    if is_section:
        o_start_addr = int(is_section.group(1), 16)
        o_size = int(is_section.group(2), 16)
        if o_size:
            o_path, o_name, a_path, a_name = parse_object_name(is_section.group(3))
            return o_path, o_name, a_path, a_name, o_start_addr, o_size

    return None, None, None, None, 0, 0


def parse_symbol_line(line: str) -> tuple[int | None, str | None]:
    """
    Parse a line of a map file containing a symbol address name.

    Returns the symbol name or None, None if there is no match
    """
    match = re.match(RE_SYMBOL_IN_SECTION, line)
    if match:
        return int(match.group(1), 16), match.group(2)
    return None, None


def parse_mapfile(file_desc: TextIO) -> MapFile:
    """
    Main logic to decode gcc map files

    Positional arguments:
    file_desc - a stream object to parse as a gcc map file
    """
    # GCC can put the section/symbol info on its own line or on the same line as the size and address.
    # So since this is a line oriented parser, we have to remember the most recently seen input & output
    # section name for later.
    current_output_section_name = "unknown"
    current_input_section_name = "unknown"
    most_recent_input_section: InputSection | None = None

    output_sections: dict[str, OutputSection] = {}
    input_sections: list[InputSection] = []

    seen_mem_map_header = False

    with file_desc as infile:
        for line in infile:
            if line.startswith("Linker script and memory map"):
                seen_mem_map_header = True
                break

        for line in infile:
            if line.startswith("OUTPUT("):
                # Done with memory map part of the map file
                break

            # Each line in the OUTPUT section can be one of three things:
            # - The start of a new output section
            # - The start of a new input section (this can be one line or split across two lines depending on the length
            #    of the input section)
            # - A symbol declared in this input section

            next_section = check_new_output_section(line)
            if next_section is not None:
                # Output section
                current_output_section_name = next_section[0]
                output_sections[current_output_section_name] = OutputSection(
                    current_output_section_name, next_section[1]
                )
            else:
                next_input_section = check_input_section(line)
                if next_input_section is not None:
                    # Input section (part 1)
                    current_input_section_name = next_input_section

                # Check for input section part 2 (might be on same line or next line)
                object_path, object_name, archive_path, archive_name, symbol_start_addr, symbol_size = parse_section(
                    line
                )

                if object_name or symbol_size:
                    # Input section part 2 found.  Add section
                    most_recent_input_section = InputSection(
                        name=current_input_section_name,
                        object_file_name=object_name,
                        object_file_path=object_path,
                        archive_file_name=archive_name,
                        archive_file_path=archive_path,
                        vma=symbol_start_addr,
                        size=symbol_size,
                        output_section=current_output_section_name,
                    )
                    input_sections.append(most_recent_input_section)

                else:
                    # Check for symbol name
                    symbol_address, symbol_name = parse_symbol_line(line)
                    if symbol_address is not None and symbol_name is not None:
                        if most_recent_input_section is None:
                            message = "Symbol name seen without input section!"
                            raise MapFileParseError(message)

                        most_recent_input_section.symbols.append((symbol_address, symbol_name.encode("ASCII")))

        if not seen_mem_map_header:
            message = "Specified file does not appear to be a GNU linker map"
            raise MapFileParseError(message)

    return MapFile(input_sections, output_sections)
