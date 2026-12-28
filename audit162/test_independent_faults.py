#!/usr/bin/env python3
"""Fault-injection tests for the independent audit, never the production builder.

Most mutations are rehashed with an independent local SHA256 implementation so
that a bad layout/reference cannot pass merely because its page signature is
valid. Mutated candidates exist only in memory and are never delivered.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from independent159 import (
    HOST_SETTINGS_ENTRY_VERSION, Image, audit, direct_instruction, read_signature, read_tables,
    require, unpack, version_word,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--expected-version", choices=("1.6.2", "1.6.3", "1.6.4", "1.6.5", "1.6.6", "1.6.7", "1.7.1", "1.7.2", "1.7.3", "1.7.4", "1.74", "1.75", "1.76", "1.78", "1.78R2", "1.78R3", "1.78R4", "1.78R5", "1.78R6", "1.78R7", "1.78R8", "1.78R9", "1.78R10", "1.78R11", "1.78R12", "1.78R13", "1.78R14", "1.78R15", "1.78R16", "1.78R25", "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"), default="1.6.2")
    args = parser.parse_args()
    data, baseline = args.candidate.read_bytes(), args.baseline.read_bytes()
    good = audit(baseline, data, expected_version=args.expected_version)
    require(good["passed"], "Positive control must pass before mutation tests")
    image = Image(data)
    tables = read_tables(image, args.expected_version)
    signature = read_signature(image)
    cd = signature["directory_offset"]
    rows = []

    def rehash(mutated):
        for slot in range(signature["code_slots"]):
            start = slot * 4096
            at = cd + signature["hash_offset"] + slot * 32
            mutated[at:at + 32] = hashlib.sha256(mutated[start:min(start + 4096, cd - 24)]).digest()

    def case(name, mutate, expected_check, resign=True):
        mutated = bytearray(data)
        mutate(mutated)
        if resign:
            rehash(mutated)
        result = audit(baseline, bytes(mutated), expected_version=args.expected_version)
        check = result["checks"].get(expected_check)
        require(not result["passed"] and check and not check["passed"],
                f"Fault escaped its gate: {name}, expected {expected_check}")
        if resign and expected_check != "parse":
            require(result["checks"]["code_signature"]["passed"],
                    f"Rehashed fault {name} failed only because of signing")
        rows.append({"name": name, "expected_rejection": expected_check,
                     "rejected": True, "page_hashes_recomputed": resign,
                     "reason": check["error"]})

    def u32(offset, value):
        return lambda blob: struct.pack_into("<I", blob, offset, value)

    def u64(offset, value):
        return lambda blob: struct.pack_into("<Q", blob, offset, value)

    def be32(offset, value):
        return lambda blob: struct.pack_into(">I", blob, offset, value)

    def flip(offset, mask=1):
        return lambda blob: blob.__setitem__(offset, blob[offset] ^ mask)

    patch = image.segment("__FQPATCH")["command"]["offset"]
    fixups, _ = image.link_range(0x80000034)
    dysym = image.one(0xB)["offset"]
    symtab = image.one(0x2)["offset"]
    symoff = unpack("<I", data, symtab + 8)[0]
    dependency = next(c for c in image.commands if c["kind"] == 0xC)
    dependency_string = dependency["offset"] + unpack("<I", dependency["raw"], 8)[0]
    runtime_version = good["checks"]["version_consistency"]["details"]["runtime_constants"][0]["address"]

    case("unsigned_instruction_corruption", flip(0x14081), "code_signature", resign=False)
    case("wrong_macho_magic", flip(0), "parse")
    case("unreviewed_original_text_edit", flip(0x4010), "original_sections")
    if version_word(args.expected_version) >= HOST_SETTINGS_ENTRY_VERSION:
        case("host_settings_wrapper_branch_reverted", u32(0x4FA8, 0x37000C48), "original_sections")
        case("host_settings_spacing_reverted", u32(0x4FE4, 0xD2E80948), "original_sections")
        case("host_settings_entry_title_changed", flip(0xEBCA), "original_sections")
        case("host_settings_entry_encoding_reverted", u64(0x113C0, 0x7D0), "original_sections")
        case("host_settings_entry_length_reverted", u64(0x113D0, 5), "original_sections")
        case("unreviewed_host_settings_adjacent_edit", flip(0x4FAC), "original_sections")
    elif args.expected_version == "1.9.7beta4":
        case("host_settings_wrapper_branch_patched_early", u32(0x4FA8, 0xD503201F), "original_sections")
    case("initial_material_reverted_to_clear", u32(0x649C, 0x52800022), "instruction_addresses")
    case("changed_dylib_dependency", flip(dependency_string + 10), "load_commands")
    case("extension_initial_writable_executable", u32(patch + 60, 7), "layout")
    case("extension_maximum_writable_executable", u32(patch + 56, 7), "layout")
    case("unaligned_extension_capacity", u64(patch + 32, 0x9000), "layout")
    case("wrong_chained_segment_count", u32(fixups + 28, 3), "linkedit_and_chained_fixups")
    case("altered_chained_pointer", flip(0x10000), "linkedit_and_chained_fixups")
    case("changed_import_symbol", flip(fixups + 165), "linkedit_and_chained_fixups")
    indirect = unpack("<I", data, dysym + 56)[0]
    case("unmoved_indirect_symbols", u32(dysym + 56, indirect - 0x4000), "linkedit_and_chained_fixups")
    case("altered_nlist_table", flip(symoff + 8), "linkedit_and_chained_fixups")
    case("wrong_signature_slot_count", be32(cd + 28, signature["code_slots"] - 1),
         "code_signature", resign=False)
    case("wrong_signature_code_limit", be32(cd + 32, signature["code_limit"] - 4096),
         "code_signature", resign=False)
    last_version_digit = len(args.expected_version) - 1
    case("stale_signature_version", flip(cd + 88 + len("FanqieX-") + last_version_digit),
         "version_consistency", resign=False)
    case("stale_settings_version", flip(0xEC84 + 2 * last_version_digit), "version_consistency")
    if args.expected_version in ("1.74", "1.75", "1.76", "1.78", "1.78R2", "1.78R3", "1.78R4", "1.78R5", "1.78R6", "1.78R7", "1.78R8", "1.78R9", "1.78R10", "1.78R11", "1.78R12", "1.78R13", "1.78R14", "1.78R15", "1.78R16", "1.78R25", "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
        footer_length = unpack("<Q", data, 0x114B0)[0]
        case("stale_settings_footer_length", u64(0x114B0, footer_length + 1), "version_consistency")
    case("stale_shared_runtime_version", flip(runtime_version + last_version_digit), "version_consistency")
    reserved_word = {"1.6.2": 24, "1.6.3": 25}.get(args.expected_version, 27)
    case("nonzero_extension_reserved_word", u32(0x14010 + reserved_word * 4, 1), "repair_directories")
    if args.expected_version in ("1.6.3", "1.6.4", "1.6.5", "1.6.6", "1.6.7", "1.7.1", "1.7.2", "1.7.3", "1.7.4", "1.74", "1.75", "1.76", "1.78", "1.78R2", "1.78R3", "1.78R4", "1.78R5", "1.78R6", "1.78R7", "1.78R8", "1.78R9", "1.78R10", "1.78R11", "1.78R12", "1.78R13", "1.78R14", "1.78R15", "1.78R16", "1.78R25", "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
        case("unaligned_hook_resolver", u32(0x14010 + 24 * 4, 1), "repair_directories")
    if args.expected_version in ("1.6.4", "1.6.5", "1.6.6", "1.6.7", "1.7.1", "1.7.2", "1.7.3", "1.7.4", "1.74", "1.75", "1.76", "1.78", "1.78R2", "1.78R3", "1.78R4", "1.78R5", "1.78R6", "1.78R7", "1.78R8", "1.78R9", "1.78R10", "1.78R11", "1.78R12", "1.78R13", "1.78R14", "1.78R15", "1.78R16", "1.78R25", "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
        unwind_slot = next(section for section in image.sections if section['name'] == '__unwind_info')
        unwind_at = unwind_slot['offset']
        index_at = unpack('<I', data, unwind_at + 20)[0]
        function_base, page = unpack('<II', data, unwind_at + index_at)
        entry_at, entry_count = unpack('<HH', data, unwind_at + page + 4)
        page_kind = unpack('<I', data, unwind_at + page)[0]
        if args.expected_version in ('1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0") and page_kind == 3:
            common_at, common_count = unpack('<II', data, unwind_at + 4)
            local_at, local_count = unpack('<HH', data, unwind_at + page + 8)
            encodings = list(unpack('<' + 'I' * common_count, data, unwind_at + common_at))
            encodings += list(unpack('<' + 'I' * local_count, data, unwind_at + page + local_at))
            words = [unpack('<I', data, unwind_at + page + entry_at + 4 * i)[0]
                     for i in range(entry_count)]
            frame_index = next(i for i, word in enumerate(words)
                               if function_base + (word & 0xFFFFFF) >= 0x14080 and
                               encodings[word >> 24] & 0xFF000000 == 0x04000000)
            frame_at = unwind_at + page + entry_at + 4 * frame_index
            packed = words[frame_index]
            alternate = next(i for i, encoding in enumerate(encodings)
                             if encoding & 0xFF000000 == 0x04000000 and
                             encoding != encodings[packed >> 24])
            case('wrong_native_frame_registers', u32(frame_at, (alternate << 24) | (packed & 0xFFFFFF)), 'original_sections')
            case('missing_native_frame_encoding', u32(frame_at, (encodings.index(0) << 24) | (packed & 0xFFFFFF)), 'original_sections')
            require(len(encodings) < 256, 'Candidate has room for an invalid compressed encoding index')
            case('invalid_compressed_encoding_index', u32(frame_at, (len(encodings) << 24) | (packed & 0xFFFFFF)), 'original_sections')
            case('overlapping_compressed_tables', lambda value: struct.pack_into(
                 '<H', value, unwind_at + page + 8, entry_at), 'original_sections')
            case('wrong_unwind_page_kind', u32(unwind_at + page, 2), 'original_sections')
        else:
            native_frame = next(unwind_at + page + entry_at + 8 * i
                for i in range(entry_count)
                if unpack('<II', data, unwind_at + page + entry_at + 8 * i)[0] >= 0x14080
                and unpack('<II', data, unwind_at + page + entry_at + 8 * i)[1] & 0xFF000000 == 0x04000000)
            case('wrong_native_frame_registers', flip(native_frame + 4), 'original_sections')
            case('missing_native_frame_encoding', u32(native_frame + 4, 0), 'original_sections')
            case('wrong_unwind_page_kind', u32(unwind_at + page, 3), 'original_sections')
        case('nonzero_unwind_padding', flip(unwind_at + unwind_slot['size'] - 1), 'original_sections')
        # Clang may branch over a leaf return to the framed path. Corrupt
        # that actual machine guard when it occurs in the candidate build.
        inverse_guard = struct.pack('<5I', 0x34000060, 0x52800020, 0xD65F03C0,
                                    0xA9BF7BFD, 0x910003FD)
        guard_at = next((match for start, end in tables['code_ranges']
                         if start >= 0x14080 and (match := data.find(inverse_guard, start, end)) >= 0), None)
        if guard_at is not None:
            case('pre_frame_fallthrough_modifies_stack', u32(guard_at + 4, 0xD10043FF), 'original_sections')
            case('pre_frame_fallthrough_overwrites_lr', u32(guard_at + 4, 0xAA0003FE), 'original_sections')
            case('pre_frame_branch_skips_fp_lr_save', u32(guard_at, 0x34000080), 'original_sections')
        case("unaligned_startup_installer", u32(0x14010 + 25 * 4, 1), "repair_directories")
        startup_branch = unpack("<I", data, 0x4650)[0]
        case("wrong_startup_installer_target", u32(0x4650, startup_branch + 1), "instruction_addresses")
        case("unreviewed_startup_adjacent_edit", flip(0x4654), "original_sections")
        case("unaligned_tabbar_spacing", u32(0x14010 + 26 * 4, 1), "repair_directories")
        tabbar_branch = unpack("<I", data, 0x6568)[0]
        case("wrong_tabbar_spacing_target", u32(0x6568, tabbar_branch + 1), "instruction_addresses")
        case("unreviewed_tabbar_adjacent_edit", flip(0x656C), "original_sections")
    gap_start = 0x800 + tables["main"]["end"]
    require(gap_start < 0x14000, "Expected main constants reserve for padding fault")
    case("occupied_reserved_data_gap", u32(gap_start, 1), "repair_directories")
    for pc in (0x5D50, 0x5DA0, 0x5DEC, 0x5E38):
        reader_branch = unpack("<I", data, pc)[0]
        case(f"wrong_reader_entry_target_{pc:x}", u32(pc, reader_branch + 1), "instruction_addresses")

    references = []
    for start, end in tables["code_ranges"]:
        for pc in range(start, end, 4):
            word = unpack("<I", data, pc)[0]
            decoded = direct_instruction(word, pc)
            if decoded and decoded[0] == "ADR":
                references.append((pc, word, decoded[1]))

    def adr_word(pc, target, register):
        delta = target - pc
        require(-(1 << 20) <= delta < (1 << 20), "ADR mutation is in ISA range")
        encoded = delta & ((1 << 21) - 1)
        return 0x10000000 | ((encoded & 3) << 29) | (((encoded >> 2) & 0x7FFFF) << 5) | register

    pc, word, _ = references[0]
    case("adr_to_unmapped_memory", u32(pc, adr_word(pc, 0x80000, word & 31)), "instruction_addresses")
    field_writes = {row['pc'] for row in good['checks']['version_consistency']['details']['shared_event_export_writes']}
    shared_refs = [row for row in references if row[2] == runtime_version and row[1] & 31 == 0
                   and row[0] in field_writes]
    require(len(shared_refs) >= 2, "Shared version fault requires both event and export references")
    pc, word, target = shared_refs[-1]
    case("export_stops_using_shared_constant", u32(pc, adr_word(pc, target + 1, 0)), "version_consistency")

    old = audit(baseline, baseline, expected_version="1.5.8")
    require(not old["passed"] and not old["checks"]["version_consistency"]["passed"] and
            "1.5.7" in old["checks"]["version_consistency"]["error"],
            "The known 1.5.8 export-version bug must be rejected explicitly")
    require(all(value["passed"] for name, value in old["checks"].items() if name != "version_consistency"),
            "1.5.8 negative control must fail specifically on its stale version, not an unrelated gate")
    rows.append({"name": "original_158_stale_export_157", "expected_rejection": "version_consistency",
                 "rejected": True, "page_hashes_recomputed": False,
                 "reason": old["checks"]["version_consistency"]["error"]})
    report = {"passed": True, "candidate_sha256": good["candidate_sha256"],
              "positive_control_passed": True, "negative_controls": len(rows), "cases": rows,
              "device_tested": False}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"passed": True, "candidate_sha256": good["candidate_sha256"],
                      "negative_controls": len(rows), "report": str(args.report)}, indent=2))


if __name__ == "__main__":
    main()
