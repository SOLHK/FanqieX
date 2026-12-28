"""Independent ARM64 unwind audit; imports no production builder or decoder.

The pinned image has no personality functions or LSDA. Native C functions
must use standard frame-pointer or leaf compact encodings, verified directly
against their emitted prologue instructions.
"""
from __future__ import annotations

import hashlib
import struct


def need(value, message):
    if not value:
        raise ValueError('Native unwind: ' + message)


def read(data, offset, fmt):
    length = struct.calcsize(fmt)
    need(0 <= offset <= len(data) - length, 'truncated field')
    return struct.unpack_from(fmt, data, offset)


def image_layout(data):
    magic, cpu, _, kind, count, size, _, _ = read(data, 0, '<8I')
    need((magic, cpu, kind) == (0xFEEDFACF, 0x100000C, 6), 'expected ARM64 dylib')
    need(count <= 64 and 32 + size <= len(data), 'load-command span')
    cursor, segments, sections = 32, {}, {}
    for _ in range(count):
        cmd, length = read(data, cursor, '<II')
        need(length >= 8 and length % 8 == 0 and cursor + length <= 32 + size,
             'invalid load command')
        if cmd == 0x19:
            name, vm, vm_size, off, file_size, maximum, initial, nsect, _ = read(
                data, cursor + 8, '<16s4Q4I')
            name = name.rstrip(b'\0').decode('ascii')
            need(length == 72 + 80 * nsect and name not in segments, 'segment section count')
            need(off + file_size <= len(data), 'segment file bounds')
            segments[name] = (vm, vm_size, off, file_size, maximum, initial)
            for index in range(nsect):
                position = cursor + 72 + index * 80
                section, owner, address, section_size, fileoff, _, _, _, _, _, _, _ = read(
                    data, position, '<16s16sQQIIIIIIII')
                key = (owner.rstrip(b'\0').decode('ascii'), section.rstrip(b'\0').decode('ascii'))
                need(key not in sections and key[0] == name, 'duplicate or foreign section')
                need(vm <= address <= address + section_size <= vm + vm_size and
                     off <= fileoff <= fileoff + section_size <= off + file_size,
                     'section bounds')
                sections[key] = (address, fileoff, section_size, data[position:position + 80])
        cursor += length
    need(cursor == 32 + size, 'load-command total')
    return segments, sections


def supported(encoding):
    return (encoding == 0 or
            encoding & 0xFF000000 == 0x04000000 and encoding & ~0x04000F1F == 0 or
            encoding & 0xFF000000 == 0x02000000 and encoding & ~0x02FFF000 == 0)


def decode(blob):
    version, common_offset, common_count, personality_offset, personality_count, index_offset, index_count = read(blob, 0, '<7I')
    need(version == 1 and personality_count == 0 and 2 <= index_count <= 129 and
         common_count <= 256, 'unsupported table header')
    need(personality_offset % 4 == 0 and personality_offset <= len(blob), 'personality pointer')
    used = bytearray(len(blob))

    def claim(offset, length):
        need(offset % 4 == 0 and 0 <= offset <= len(blob) - length, 'table region bounds')
        need(not any(used[offset:offset + length]), 'overlapping table regions')
        used[offset:offset + length] = bytes([1]) * length

    claim(0, 28)
    claim(common_offset, common_count * 4)
    common = list(read(blob, common_offset, '<' + 'I' * common_count))
    claim(index_offset, index_count * 12)
    index = [read(blob, index_offset + i * 12, '<III') for i in range(index_count)]
    need(all(a[0] < b[0] for a, b in zip(index, index[1:])) and index[-1][1] == 0,
         'first-level ordering or sentinel')
    need(len({entry[2] for entry in index}) == 1 and index[0][2] <= len(blob), 'unexpected LSDA')
    entries, page_kinds = [], []
    for row, following in zip(index, index[1:]):
        base, page, _ = row
        need(page >= 28 and page + 4096 <= len(blob), 'second-level page bounds')
        kind, = read(blob, page, '<I')
        page_kinds.append(kind)
        if kind == 2:
            _, offset, count = read(blob, page, '<IHH')
            need(offset >= 8 and 0 < count <= 511 and offset + count * 8 <= 4096,
                 'regular page bounds')
            claim(page, 8)
            claim(page + offset, count * 8)
            page_entries = [read(blob, page + offset + i * 8, '<II') for i in range(count)]
        elif kind == 3:
            _, offset, count, local_offset, local_count = read(blob, page, '<IHHHH')
            need(offset >= 12 and 0 < count <= 1021 and offset + count * 4 <= 4096 and
                 local_offset >= 12 and local_offset + local_count * 4 <= 4096,
                 'compressed page bounds')
            claim(page, 12)
            claim(page + offset, count * 4)
            claim(page + local_offset, local_count * 4)
            encodings = common + list(read(blob, page + local_offset, '<' + 'I' * local_count))
            page_entries = []
            for i in range(count):
                packed, = read(blob, page + offset + i * 4, '<I')
                selector, delta = packed >> 24, packed & 0xFFFFFF
                need(selector < len(encodings), 'compressed encoding index')
                page_entries.append((base + delta, encodings[selector]))
        else:
            raise ValueError('Native unwind: unsupported second-level page')
        need(page_entries[0][0] == base and
             all(base <= item[0] < following[0] and item[0] % 4 == 0 and supported(item[1])
                 for item in page_entries) and
             all(a[0] < b[0] for a, b in zip(page_entries, page_entries[1:])),
             'entry alignment, ordering or encoding')
        entries.extend(page_entries)
    need(not any(byte for byte, occupied in zip(blob, used) if not occupied), 'nonzero table padding')
    return entries, index[-1][0], page_kinds


def instructions(data, start, end):
    need(start % 4 == end % 4 == 0 and start < end <= len(data), 'instruction range')
    return list(read(data, start, '<' + 'I' * ((end - start) // 4)))


def terminal(word):
    return word == 0xD65F03C0 or word & 0xFFFFFC1F == 0xD61F0000 or word & 0xFC000000 == 0x14000000


def leaf_return_path(words, target):
    """Accept a tiny register-move return block, but no calls or stack effects."""
    if not 0 <= target < len(words):
        return False
    for word in words[target:target + 4]:
        if word == 0xD65F03C0:  # ret
            return True
        if (word & 0xFFE0FFE0) == 0xAA0003E0 and word & 31 < 18:  # mov xD, xM
            continue
        if (word & 0x7FE0001F) == 0x52800000:  # movz w0/x0, #imm16
            continue
        if (word & 0xFFFFFC1F) == 0x13001C00:  # sxtb w0, wN
            continue
        if (word & 0xFFE00C00) == 0x1A800400 and word & 31 < 18:  # cset wD, cond
            continue
        return False
    return False


def frame_encoding(words):
    """Interpret standard stack setup after a verified, frameless guard prefix."""
    sp, saves, fp, frame_entry = 0, {}, None, 0
    for index, word in enumerate(words[:32]):
        if index < frame_entry:
            continue
        if word == 0xD503201F:  # Alignment NOP, never a frame save.
            continue
        if sp == 0 and not saves:
            if (word & 0x7FE00000) == 0x52800000 and word & 31 < 18:  # movz wD/xD, #imm16
                continue
            # Clang may emit comparisons and CSETs before the frame, followed
            # by multiple conditional branches to a tiny leaf return block.
            # These paths must not touch the stack or execute a call.
            if (word & 0xFF00001F) == 0xF100001F:  # cmp xN, #imm
                continue
            if (word & 0xFFE0FC1F) == 0xEB00001F:  # cmp xN, xM
                continue
            if word & 0x7FE00C10 in (0x7A400000, 0x7A400800):  # ccmp wN/xN, register/immediate
                continue
            if (word & 0xFFE00C00) == 0x1A800400 and word & 31 < 18:  # cset wD, cond
                continue
            width = 0
            if word & 0xFF000010 == 0x54000000 or word & 0x7E000000 == 0x34000000:  # b.cond/cbz/cbnz
                width = 19
            elif word & 0x7E000000 == 0x36000000:  # tbz/tbnz
                width = 14
            if width:
                delta = (word >> 5) & ((1 << width) - 1)
                if delta & (1 << (width - 1)):
                    delta -= 1 << width
                target = index + delta
                if not leaf_return_path(words, target):
                    # The inverse guard falls through to a leaf return and
                    # branches directly to the first stack save. The rest of
                    # the prologue is still checked against the unwind entry.
                    first_save = words[target] if 0 <= target < len(words) else 0
                    need(index + 1 < target < min(len(words), 32) and
                         leaf_return_path(words[:target], index + 1) and
                         first_save & 0xFFC003E0 in (0xA98003E0, 0x6D8003E0) and
                         first_save & (1 << 21),
                         'unsupported pre-frame conditional path')
                    frame_entry = target
                continue
        if word & 0xFF8003FF == 0xD10003FF:  # sub sp,sp,#imm
            sp -= ((word >> 10) & 0xFFF) << (12 if word & (1 << 22) else 0)
            continue
        form = word & 0xFFC00000
        if form in (0xA9000000, 0xA9800000, 0x6D000000, 0x6D800000) and (word >> 5) & 31 == 31:
            immediate = (word >> 15) & 127
            immediate = (immediate - 128 if immediate & 64 else immediate) * 8
            if form in (0xA9800000, 0x6D800000):
                sp += immediate
                address = sp
            else:
                address = sp + immediate
            group = 'd' if form in (0x6D000000, 0x6D800000) else 'x'
            saves[(group, word & 31)] = address
            saves[(group, (word >> 10) & 31)] = address + 8
            continue
        if word & 0xFF8003FF == 0x910003FD:  # add/mov fp,sp,#imm
            fp = sp + (((word >> 10) & 0xFFF) << (12 if word & (1 << 22) else 0))
        break
    if fp is None:
        return None, -sp
    need(fp == -16 and saves.get(('x', 29)) == fp and saves.get(('x', 30)) == fp + 8,
         'nonstandard saved FP/LR locations')
    encoding, address = 0x04000000, fp - 8
    for group, pairs, bit_base in (('x', range(19, 29, 2), 0), ('d', range(8, 16, 2), 8)):
        for bit, low in enumerate(pairs):
            present = (group, low) in saves or (group, low + 1) in saves
            if present:
                need(saves.get((group, low)) == address and
                     saves.get((group, low + 1)) == address - 8,
                     'nonstandard callee-saved register pair layout')
                encoding |= 1 << (bit_base + bit)
                address -= 16
    return encoding, -sp


def check_native_unwind(baseline: bytes, candidate: bytes) -> dict:
    _, old_sections = image_layout(baseline)
    segments, new_sections = image_layout(candidate)
    key = ('__TEXT', '__unwind_info')
    need(key in old_sections and key in new_sections, 'missing unwind section')
    old_slot, slot = old_sections[key], new_sections[key]
    need(slot == old_slot, 'unwind section descriptor changed')
    _, offset, size, _ = slot
    old, old_end, _ = decode(baseline[offset:offset + size])
    current, end, kinds = decode(candidate[offset:offset + size])
    need(len(old) == 63 and old_end == 0xA574, 'unexpected pinned baseline unwind')
    need(current[:len(old)] == old, 'original 63 entries changed')
    need(current[len(old)] == (old_end, 0), 'old sentinel must become a zero range')
    version, = read(candidate, 0x818, '<I')
    expected_kind = 3 if version in (0x14e00, 0x14e02, 0x14e03, 0x14e04, 0x14e05, 0x14e06, 0x14e07, 0x14e08, 0x14e09, 0x14e0a, 0x14e0b, 0x14e0c, 0x14e0d, 0x14e0e, 0x14e0f, 0x14e10, 0x14e19, 0x14e1a, 0x14e1b, 0x14e1c, 0x14e1d, 0x14e1e, 0x14e1f, 0x14e20, 0x14e21, 0x14e22, 0x14e23, 0x14e24, 0x14f01, 0x14f02, 0x14f03, 0x14f04, 0x14f05, 0x15001, 0x15002, 0x15003, 0x15004, 0x15005, 0x15006, 0x15007, 0x15008, 0x15009, 0x1500A, 0x1500B, 0x1500C, 0x1500D, 0x1500E, 0x1500F, 0x15010, 0x15011, 0x15012, 0x15012, 0x15011, 0x15012, 0x15012, 0x15013, 0x15101, 0x15102, 0x15103, 0x15104, 0x15105, 0x15106, 0x15107, 0x15108, 0x15109, 0x1510A, 0x1510B, 0x1510C, 0x1510D, 0x1510E, 0x1510F, 0x15110, 0x15111, 0x15112, 0x15113, 0x15114, 0x15115, 0x15116, 0x15117, 0x15118, 0x15119, 0x1511A, 0x15501, 0x15502, 0x15503, 0x15504, 0x15505, 0x15506, 0x15507, 0x15508, 0x15509, 0x15601, 0x15602, 0x15603, 0x15604, 0x15605, 0x15606, 0x15607, 0x15608, 0x15609, 0x15701, 0x15702, 0x15703, 0x15704, 0x15705, 0x15706, 0x15707, 0x15708, 0x15709, 0x1570A, 0x15800, 0x15802, 0x20000, 0x20101, 0x20102, 0x20103, 0x20104, 0x20105, 0x20106, 0x20107, 0x20108, 0x20109, 0x20100, 0x20202, 0x20300, 0x20400, 0x20500, 0x20600, 0x20700, 0x20800, 0x20900, 0x21000, 0x21100, 0x21200, 0x21300, 0x21400, 0x21500, 0x21600, 0x21300, 0x21400, 0x21500, 0x21600, 0x21700, 0x21800, 0x21900, 0x22000) and len(current) > 511 else 2
    need(kinds == [expected_kind], 'expected the version-specific bounded unwind page')
    need('__FQPATCH' in segments, 'missing executable extension')
    vm, vm_size, fileoff, filesize, maximum, initial = segments['__FQPATCH']
    need(vm == fileoff == 0x14000 and vm_size == filesize and maximum == initial == 5,
         'unexpected extension mapping')
    words = read(candidate, 0x800, '<64I')
    code_start, code_end = vm + 128, 0x800 + words[61]
    need(code_start < code_end <= vm + vm_size and end <= code_end, 'extension code bounds')
    native = [(start, following[0], encoding) for (start, encoding), following in
              zip(current[len(old) + 1:], current[len(old) + 2:] + [(end, 0)]) if encoding]
    need(len(native) >= 3, 'missing native function metadata')
    starts = {start for start, _, _ in native}
    native_begin = native[0][0]
    checked_frames = checked_leaves = branches = 0
    for start, finish, encoding in native:
        need(code_start <= start < finish <= code_end, 'native unwind outside code')
        machine = instructions(candidate, start, finish)
        need(terminal(machine[-1]), 'function metadata includes trailing padding or another body')
        computed, stack_size = frame_encoding(machine)
        if encoding & 0xFF000000 == 0x04000000:
            need(computed == encoding, f'frame register encoding differs from prologue at {start:#x}')
            checked_frames += 1
        else:
            need(computed is None and stack_size == ((encoding >> 12) & 0xFFF) * 16,
                 f'leaf stack size differs from prologue at {start:#x}')
            need(not any(word & 0xFC000000 == 0x94000000 or
                         word & 0xFFFFFC1F == 0xD63F0000 for word in machine),
                 'frameless function overwrites LR with a call')
            checked_leaves += 1
        for index, word in enumerate(machine):
            pc = start + index * 4
            target = None
            if word & 0xFC000000 in (0x14000000, 0x94000000):
                displacement = word & 0x3FFFFFF
                target = pc + ((displacement - (1 << 26) if displacement & (1 << 25) else displacement) << 2)
                if start <= target < finish:
                    target = None
            elif word & 0x9F000000 == 0x10000000:  # ADR function-pointer references.
                displacement = ((word >> 5) & 0x7FFFF) << 2 | ((word >> 29) & 3)
                target = pc + (displacement - (1 << 21) if displacement & (1 << 20) else displacement)
            if target is not None and native_begin <= target < end:
                need(target in starts, f'native call or function address lacks metadata at {target:#x}')
                branches += 1
    for index in range(len(old) + 1, len(current)):
        start, encoding = current[index]
        finish = current[index + 1][0] if index + 1 < len(current) else end
        if not encoding:
            need(all(word == 0xD503201F for word in instructions(candidate, start, finish)),
                 'unwind gap hides native instructions')
    if end < code_end:
        need(all(word == 0xD503201F for word in instructions(candidate, end, code_end)),
             'native instructions after final unwind sentinel')
    need(candidate.count(b'FQ164DIA') == 1, 'native API directory absent or duplicated')
    marker = candidate.index(b'FQ164DIA')
    for address in read(candidate, marker + 8, '<3I'):
        need(0x800 + address in starts, 'diagnostic API entry lacks exact function metadata')
    return {'passed': True, 'original_entries_preserved': len(old),
            'page_format': 'compressed' if expected_kind == 3 else 'regular',
            'native_functions': len(native), 'frame_prologues_checked': checked_frames,
            'leaf_functions_checked': checked_leaves, 'native_code_references_checked': branches,
            'old_sentinel_zero': True, 'section_descriptor_unchanged': True,
            'all_unused_table_bytes_zero': True, 'function_gaps_bounded': True,
            'table_sha256': hashlib.sha256(candidate[offset:offset + size]).hexdigest(),
            'scope': 'Independent compact-unwind decoding and emitted ARM64 frame-layout audit'}
