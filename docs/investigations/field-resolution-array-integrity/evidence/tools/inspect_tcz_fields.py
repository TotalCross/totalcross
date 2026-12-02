# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Print field-category records from TotalCross TCZ class chunks."""

import argparse
import struct
import zlib
from pathlib import Path


def read_small_strings(data: bytes, offset: int, count: int) -> tuple[list[str | None], int]:
    values: list[str | None] = [None]
    for _ in range(1, count):
        if offset >= len(data):
            raise ValueError("truncated string table")
        size = data[offset]
        offset += 1
        values.append(data[offset : offset + size].decode("utf-8"))
        offset += size
    return values, offset


def read_chunks(path: Path) -> dict[str, bytes]:
    data = path.read_bytes()
    version, attributes = struct.unpack_from("<HH", data, 0)
    header_end = struct.unpack_from("<I", data, 4)[0]
    header = zlib.decompress(data[8:header_end])
    count = struct.unpack_from("<I", header, 0)[0]
    offset = 4
    compressed_offsets = list(struct.unpack_from("<" + "I" * (count + 1), header, offset))
    offset += 4 * (count + 1)
    uncompressed_sizes = list(struct.unpack_from("<" + "I" * count, header, offset))
    offset += 4 * count
    names = []
    for _ in range(count):
        size = header[offset]
        offset += 1
        names.append(header[offset : offset + size].decode("utf-8"))
        offset += size
    chunks: dict[str, bytes] = {}
    for index, name in enumerate(names):
        start = header_end + compressed_offsets[index]
        end = header_end + compressed_offsets[index + 1]
        chunk = zlib.decompress(data[start:end])
        # For class entries, TCZ's size table describes the source .class file,
        # while the chunk expands to the converter's compressed TClass payload.
        chunks[name] = chunk
    print(f"TCZ version={version} attributes={attributes} chunks={count}")
    return chunks


def read_constant_pool(data: bytes) -> tuple[
    list[str | None], list[str | None], list[tuple[int, int]], list[tuple[int, int]]
]:
    counts = struct.unpack_from("<9H", data, 0)
    i32_count, i64_count, double_count, class_count, static_count, instance_count, method_count, name_count, _ = counts
    offset = 18
    offset += (i32_count - 1) * 4
    offset += (i64_count - 1) * 8
    offset += (double_count - 1) * 8
    static_deltas = list(struct.unpack_from("<" + "h" * (static_count - 1), data, offset))
    offset += (static_count - 1) * 2
    static_classes = list(struct.unpack_from("<" + "H" * (static_count - 1), data, offset))
    offset += (static_count - 1) * 2
    instance_deltas = list(struct.unpack_from("<" + "h" * (instance_count - 1), data, offset))
    offset += (instance_count - 1) * 2
    instance_classes = list(struct.unpack_from("<" + "H" * (instance_count - 1), data, offset))
    offset += (instance_count - 1) * 2
    offset += method_count - 1
    if method_count > 1:
        method_bytes = struct.unpack_from("<I", data, offset)[0]
        offset += 4 + method_bytes
    field_name_bytes = struct.unpack_from("<I", data, offset)[0]
    offset += 4
    field_names, offset = read_small_strings(data, offset, name_count)
    if field_name_bytes == 0 and name_count > 1:
        raise ValueError("invalid method/field-name byte count")
    class_name_bytes = struct.unpack_from("<I", data, offset)[0]
    offset += 4
    class_names, offset = read_small_strings(data, offset, class_count)
    if class_name_bytes == 0 and class_count > 1:
        raise ValueError("invalid class-name byte count")

    def resolve(deltas: list[int], classes: list[int]) -> list[tuple[int, int]]:
        field_index = 0
        references = []
        for delta, class_index in zip(deltas, classes):
            field_index += delta
            references.append((class_index, field_index))
        return references

    return field_names, class_names, resolve(static_deltas, static_classes), resolve(
        instance_deltas, instance_classes
    )


def describe(path: Path) -> None:
    chunks = read_chunks(path)
    field_names, class_names, static_references, instance_references = read_constant_pool(
        chunks["ConstantPool"]
    )
    for label, references in (("sfield", static_references), ("ifield", instance_references)):
        for symbol, (class_index, name_index) in enumerate(references, start=1):
            owner = class_names[class_index]
            if owner in chunks:
                print(f"  {label}[{symbol}] owner={owner} name={field_names[name_index]}")
    for class_name, block in chunks.items():
        if class_name == "ConstantPool" or class_name.startswith("META-INF/") or class_name == "tcparms.bin":
            continue
        if len(block) < 22:
            raise ValueError(f"short class chunk: {class_name}")
        values = struct.unpack_from("<11H", block, 0)
        (flags, class_index, super_index, interfaces, i32_fields, object_fields,
         v64_fields, static_i32_fields, static_object_fields, static_v64_fields,
         method_count) = values
        cursor = 22 + interfaces * 2
        print(
            f"{class_name}: flags=0x{flags:04x} "
            f"class={class_names[class_index]} "
            f"super={class_names[super_index] if super_index else None} "
            f"instance=({i32_fields},{object_fields},{v64_fields}) "
            f"static=({static_i32_fields},{static_object_fields},{static_v64_fields}) "
            f"methods={method_count}"
        )
        for category, count in (("static i32", static_i32_fields),
                                ("static object", static_object_fields),
                                ("static v64", static_v64_fields),
                                ("instance i32", i32_fields),
                                ("instance object", object_fields),
                                ("instance v64", v64_fields)):
            for _ in range(count):
                field_flags, name_index, type_index = struct.unpack_from("<3H", block, cursor)
                cursor += 6
                name = field_names[name_index]
                field_type = class_names[type_index] if type_index else None
                print(f"  {category} flags=0x{field_flags:04x} name={name} type={field_type}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("tcz", type=Path)
    args = parser.parse_args()
    describe(args.tcz)


if __name__ == "__main__":
    main()
