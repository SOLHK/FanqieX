#!/usr/bin/env python3
"""Rebuild FanqieX over the unchanged pinned 1.5.6 original image.
The reconstruction input 1.5.8, user-tested predecessor 1.6.1 and original base
are hash checked. The 1.6.2 repair sources continue 1.6.1 and replace the whole
extension in a clean rebuild; no second extension is stacked on an old patch.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import uuid
from macho_tools import assemble_object, sections, macho_commands, disassemble
from extend_macho import extend, verify_extension, verify_signature
from native_unwind import add_native_unwind

UPLOADED_SHA = '55a2c02e5962ad740816aaf2f8f2f6d9269eb9ecce37c69402897ff3776a4354'
SOURCE_SHA = '918313ffab725b9b4c53d030fac463f836032b164b9b30b9815720418e8d36d4'
PREVIOUS_SHA = '8c8aedc3643c52efa1180119a983c8cd22006123ea095db617ea901be0fbcf8e'
VERSION, ENCODED = '1.6.2', 0x10602
RELEASES = {VERSION: ENCODED, '1.6.3': 0x10603, '1.6.4': 0x10604, '1.6.5': 0x10605,
 '1.6.6': 0x10606, '1.6.7': 0x10607, '1.7.1': 0x10701, '1.7.2': 0x10702,
 '1.7.3': 0x10703, '1.7.4': 0x10704, '1.74': 0x14a00, '1.75': 0x14b00, '1.76': 0x14c00,
 '1.78': 0x14e00, '1.78R2': 0x14e02, '1.78R3': 0x14e03, '1.78R4': 0x14e04, '1.78R5': 0x14e05, '1.78R6': 0x14e06, '1.78R7': 0x14e07, '1.78R8': 0x14e08, '1.78R9': 0x14e09, '1.78R10': 0x14e0a, '1.78R11': 0x14e0b, '1.78R12': 0x14e0c, '1.78R13': 0x14e0d, '1.78R14': 0x14e0e, '1.78R15': 0x14e0f, '1.78R16': 0x14e10, '1.78R19': 0x14e13, '1.78R20': 0x14e14, '1.78R21': 0x14e15, '1.78R22': 0x14e16, '1.78R23': 0x14e17, '1.78R24': 0x14e18, '1.78R25': 0x14e19, '1.78R26': 0x14e1a, '1.78R27': 0x14e1b, '1.78R28': 0x14e1c, '1.78R29': 0x14e1d, '1.78R30': 0x14e1e, '1.78R31': 0x14e1f, '1.78R32': 0x14e20, '1.78R33': 0x14e21, '1.78R34': 0x14e22, '1.78R35': 0x14e23, '1.78R36': 0x14e24, '1.79R1': 0x14f01, '1.79R2': 0x14f02, '1.79R3': 0x14f03, '1.79R4': 0x14f04, '1.79R5': 0x14f05, '1.8R1': 0x15001, '1.8R2': 0x15002, '1.8R3': 0x15003, '1.8R4': 0x15004, '1.8R5': 0x15005, '1.8R6': 0x15006, '1.8R7': 0x15007, '1.8R8': 0x15008, '1.8R9': 0x15009, '1.8R10': 0x1500A, '1.8R11': 0x1500B, '1.8R12': 0x1500C, '1.8R13': 0x1500D, '1.8R14': 0x1500E, '1.8R15': 0x1500F, '1.8R16': 0x15010, '1.8R17': 0x15011, '1.8R18': 0x15012, '1.8R19': 0x15013, '1.9.1beta1': 0x15101, '1.9.1beta2': 0x15102, '1.9.1beta3': 0x15103, '1.9.1beta4': 0x15104, '1.9.1beta5': 0x15105, '1.9.1beta6': 0x15106, '1.9.1beta7': 0x15107, '1.9.1beta8': 0x15108, '1.9.1beta9': 0x15109, '1.9.1beta10': 0x1510A, '1.9.1beta11': 0x1510B, '1.9.1beta12': 0x1510C, '1.9.1beta13': 0x1510D, '1.9.1beta14': 0x1510E, '1.9.1beta15': 0x1510F, '1.9.1beta16': 0x15110, '1.9.1beta17': 0x15111, '1.9.1beta18': 0x15112, '1.9.1beta19': 0x15113, '1.9.1beta20': 0x15114, '1.9.1beta21': 0x15115, '1.9.1beta22': 0x15116, '1.9.1beta23': 0x15117, '1.9.1beta24': 0x15118, '1.9.1beta25': 0x15119, '1.9.1beta26': 0x1511A, '1.9.5beta1': 0x15501, '1.9.5beta2': 0x15502, '1.9.5beta3': 0x15503, '1.9.5beta4': 0x15504, '1.9.5beta5': 0x15505, '1.9.5beta6': 0x15506, '1.9.5beta7': 0x15507, '1.9.5beta8': 0x15508, '1.9.5beta9': 0x15509, '1.9.6beta1': 0x15601, '1.9.6beta2': 0x15602, '1.9.6beta3': 0x15603, '1.9.6beta4': 0x15604, '1.9.6beta5': 0x15605, '1.9.6beta6': 0x15606, '1.9.6beta7': 0x15607, '1.9.6beta8': 0x15608, '1.9.6beta9': 0x15609, '1.9.7beta1': 0x15701, '1.9.7beta2': 0x15702, '1.9.7beta3': 0x15703, '1.9.7beta4': 0x15704, '1.9.7beta5': 0x15705, '1.9.7beta6': 0x15706, '1.9.7beta7': 0x15707, '1.9.7beta8': 0x15708, '1.9.7beta9': 0x15709, '1.9.7beta10': 0x1570A, '1.9.8beta': 0x15800, '1.9.8beta2': 0x15802, '2.0': 0x20000, '2.0.1beta1': 0x20101, '2.0.1beta2': 0x20102, '2.0.1beta3': 0x20103, '2.0.1beta4': 0x20104, '2.0.1beta5': 0x20105, '2.0.1beta6': 0x20106, '2.0.1beta7': 0x20107, '2.0.1beta8': 0x20108, '2.0.1beta9': 0x20109, '2.0.1': 0x20100, '2.02beta2': 0x20202, '2.0.3': 0x20300, '2.0.4': 0x20400, '2.0.5': 0x20500, '2.0.6': 0x20600, '2.0.7': 0x20700, '2.0.8': 0x20800, '2.0.9': 0x20900, '2.1.0': 0x21000, '2.1.1': 0x21100, '2.1.2': 0x21200, '2.1.3': 0x21300, '2.1.4': 0x21400, '2.1.5': 0x21500, '2.1.6': 0x21600, '2.1.7': 0x21700, '2.1.8': 0x21800, '2.1.9': 0x21900, '2.2.0': 0x22000}
PRODUCT_NAME = 'FanqieX'
BASE, CODE_LIMIT, DATA_BASE, DATA_LIMIT, EXT_BASE = 0x800, 0x4000, 0x11900, 0x14000, 0x14000
SETTINGS_START, SETTINGS_VERSION, SETTINGS_END = 0xec7a, 0xec84, 0xecbc
SETTINGS_LENGTH = 0x114b0
NAMES = ['ratio','layout','installer','repair','strings','end','version','reserved',
 'frame','background','restore','edge_update','edge_restore','find','round','sync',
 'eligible','visible','message','install_method','busy_key','scroll_key','edge_key',
 'hidden_key','parent_key','selected_key','sync_original','restore_original',
 'proxy_frame','material_update','material_reset','settings_boot','ui_install',
 'ui_export','ui_present','diagnostic_init','diagnostic_enqueue','diagnostic_tick',
 'diagnostic_maintenance','diagnostic_observe','diagnostic_snapshot',
 'diagnostic_snapshot_all','diagnostic_heartbeat','describe_view','describe_children',
 'string','number','dict_set','uint','now','settings_trampoline','signature_key',
 'bars_key','ui_busy_key','ui_sender_key','code_end','window','find_record',
 'capture_edge','restore_removed','extension','extension_code_end','extension_strings','extension_end']
EXT_NAMES = ['update','restore','native_update','native_restore','same_bottom_rect',
 'safe_tree','monitor_start','poll','snapshot','interaction_update','interaction_restore',
 'pan','should_begin','style_control','style_glyph','code_end','strings','end',
 'native_key','monitor_key','owner_key','timer_key','tick_key','rejected_key',
 'reserved24','reserved25','reserved26','reserved27']
SITES = [(0x41d8,'installer',True),(0x4704,'settings_boot',False),
 (0x4cbc,'ui_install',True),(0x5b94,'ratio',False),(0x60b8,'sync',False),
 (0x6c84,'frame',True),(0x6ce8,'proxy_frame',True),(0x6db4,'restore',False)]

def need(cond, why):
 if not cond: raise ValueError(why)

def branch(pc, target, link=False):
 n = target-pc
 need(n % 4 == 0 and -(1<<27) <= n < (1<<27), 'ARM64 branch range')
 return struct.pack('<I',(0x94000000 if link else 0x14000000)|((n//4)&0x3ffffff))

def compose_assembly(path, version=VERSION):
 path=Path(path); text=f'.set FQ_VERSION, {RELEASES[version]:#x}\n'+path.read_text()
 extension=['native_surface.s','native_guard.s','glass_interaction.s','native_selection.s','interaction_diagnostics.s','control_geometry.s','feed_viewport.s','reader_fastpath.s','reader_diagnostics.s','diagnostic_performance.s']
 if version != VERSION:
  extension.append('hook_ownership.s')
 if version in ('1.6.4', '1.6.5', '1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
  extension.extend(('startup_popup.s', 'tabbar_spacing.s', 'diagnostic_limits.s', 'ad_decisions.s'))
 if version in ('1.6.5', '1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
  extension.append('home_glass.s')
 if RELEASES[version] >= RELEASES['1.78R31']:
  extension.append('diagnostic_export_bridge.s')
 for group, files in [('COMPONENT',['material_lifecycle.s','diagnostic_ui.s','diagnostic_store.s']),
                       ('EXTENSION',extension)]:
  code=[]; data=[]
  for filename in files:
   parts=path.with_name(filename).read_text().split('// @COMPONENT_DATA')
   need(len(parts)==2, 'Component boundary: '+filename)
   code.append(parts[0]); data.append(parts[1])
  if group == 'EXTENSION' and version in ('1.6.4', '1.6.5', '1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
   parts=(path.parents[1]/'native'/('FanqieXDiagnostics.s' if version in ('1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0") else 'LegacyDiagnostics168.s')).read_text().split('// @COMPONENT_DATA')
   need(len(parts)==2,'Native diagnostic component boundary')
   code.append(parts[0]); data.append(parts[1])
  if group == 'EXTENSION' and version in ('1.6.5', '1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
   parts=(path.parents[1]/'native'/('AlignedGlass.s' if version in ('1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0") else 'AlignedGlass167.s' if version == '1.6.7' else 'ControlGlass.s' if version == '1.6.6' else 'HomeGlass.s')).read_text().split('// @COMPONENT_DATA')
   need(len(parts)==2,'Home glass component boundary')
   code.append(parts[0]); data.append(parts[1])
  for kind, values in [('CODE',code),('DATA',data)]:
   marker='// @'+group+'_'+kind
   need(text.count(marker)==1,'Composition marker: '+marker)
   text=text.replace(marker,'\n'.join(values))
 return text

def extension_limit(version):
 # The 2.1.1 glass component crosses 25 pages with Linux Clang 18.
 if version in (RELEASES['2.1.1'], RELEASES['2.1.2'], RELEASES['2.1.3'], RELEASES['2.1.4'], RELEASES['2.1.5'], RELEASES['2.1.6'], RELEASES['2.1.7'], RELEASES['2.1.8'], RELEASES['2.1.9'], RELEASES['2.2.0']):
  return 0x68000
 # Apple Clang's beta16 component needs 0x604b0 bytes after regeneration.
 # Allocate one additional 16 KiB page without changing earlier profiles.
 if version in (RELEASES['1.9.1beta16'], RELEASES['1.9.1beta17'], RELEASES['1.9.1beta18'], RELEASES['1.9.1beta19'], RELEASES['1.9.1beta20'], RELEASES['1.9.1beta21'], RELEASES['1.9.1beta22'], RELEASES['1.9.1beta23'], RELEASES['1.9.1beta24'], RELEASES['1.9.1beta25'], RELEASES['1.9.1beta26'], RELEASES['1.9.5beta1'], RELEASES['1.9.5beta2'], RELEASES['1.9.5beta3'], RELEASES['1.9.5beta4'], RELEASES['1.9.5beta5'], RELEASES['1.9.5beta6'], RELEASES['1.9.5beta7'], RELEASES['1.9.5beta8'], RELEASES['1.9.5beta9'], RELEASES['1.9.6beta1'], RELEASES['1.9.6beta2'], RELEASES['1.9.6beta3'], RELEASES['1.9.6beta4'], RELEASES['1.9.6beta5'], RELEASES['1.9.6beta6'], RELEASES['1.9.6beta7'], RELEASES['1.9.6beta8'], RELEASES['1.9.6beta9'], RELEASES['1.9.7beta1'], RELEASES['1.9.7beta2'], RELEASES['1.9.7beta3'], RELEASES['1.9.7beta4'], RELEASES['1.9.7beta5'], RELEASES['1.9.7beta6'], RELEASES['1.9.7beta7'], RELEASES['1.9.7beta8'], RELEASES['1.9.7beta9'], RELEASES['1.9.7beta10'], RELEASES['1.9.8beta'], RELEASES['1.9.8beta2'], RELEASES['2.0'], RELEASES['2.0.1beta1'], RELEASES['2.0.1beta2'], RELEASES['2.0.1beta3'], RELEASES['2.0.1beta4'], RELEASES['2.0.1beta5'], RELEASES['2.0.1beta6'], RELEASES['2.0.1beta7'], RELEASES['2.0.1beta8'], RELEASES['2.0.1beta9'], RELEASES['2.0.1'], RELEASES['2.02beta2'], RELEASES['2.0.3'], RELEASES['2.0.4'], RELEASES['2.0.5'], RELEASES['2.0.6'], RELEASES['2.0.7'], RELEASES['2.0.8'], RELEASES['2.0.9'], RELEASES['2.1.0']):
  return 0x64000
 if version in (RELEASES['1.79R3'], RELEASES['1.79R4'], RELEASES['1.79R5'], RELEASES['1.8R1'], RELEASES['1.8R2'], RELEASES['1.8R3'], RELEASES['1.8R4'], RELEASES['1.8R5'], RELEASES['1.8R6'], RELEASES['1.8R7'], RELEASES['1.8R8'], RELEASES['1.8R9'], RELEASES['1.8R10'], RELEASES['1.8R11'], RELEASES['1.8R12'], RELEASES['1.8R13'], RELEASES['1.8R14'], RELEASES['1.8R15'], RELEASES['1.8R16'], RELEASES['1.8R17'], RELEASES['1.8R18'], RELEASES['1.8R19'], RELEASES['1.9.1beta1'], RELEASES['1.9.1beta2'], RELEASES['1.9.1beta3'], RELEASES['1.9.1beta4'], RELEASES['1.9.1beta5'], RELEASES['1.9.1beta6'], RELEASES['1.9.1beta7'], RELEASES['1.9.1beta8'], RELEASES['1.9.1beta9'], RELEASES['1.9.1beta10'], RELEASES['1.9.1beta11'], RELEASES['1.9.1beta12'], RELEASES['1.9.1beta13'], RELEASES['1.9.1beta14'], RELEASES['1.9.1beta15'], RELEASES['1.9.1beta16'], RELEASES['1.9.1beta17'], RELEASES['1.9.1beta18'], RELEASES['1.9.1beta19'], RELEASES['1.9.1beta20'], RELEASES['1.9.1beta21'], RELEASES['1.9.1beta22'], RELEASES['1.9.1beta23'], RELEASES['1.9.1beta24'], RELEASES['1.9.1beta25'], RELEASES['1.9.1beta26'], RELEASES['1.9.5beta1'], RELEASES['1.9.5beta2'], RELEASES['1.9.5beta3'], RELEASES['1.9.5beta4'], RELEASES['1.9.5beta5'], RELEASES['1.9.5beta6'], RELEASES['1.9.5beta7'], RELEASES['1.9.5beta8'], RELEASES['1.9.5beta9'], RELEASES['1.9.6beta1'], RELEASES['1.9.6beta2'], RELEASES['1.9.6beta3'], RELEASES['1.9.6beta4'], RELEASES['1.9.6beta5'], RELEASES['1.9.6beta6'], RELEASES['1.9.6beta7'], RELEASES['1.9.6beta8'], RELEASES['1.9.6beta9'], RELEASES['1.9.7beta1'], RELEASES['1.9.7beta2'], RELEASES['1.9.7beta3'], RELEASES['1.9.7beta4'], RELEASES['1.9.7beta5'], RELEASES['1.9.7beta6'], RELEASES['1.9.7beta7'], RELEASES['1.9.7beta8'], RELEASES['1.9.7beta9'], RELEASES['1.9.7beta10'], RELEASES['1.9.8beta'], RELEASES['1.9.8beta2'], RELEASES['2.0'], RELEASES['2.0.1beta1'], RELEASES['2.0.1beta2'], RELEASES['2.0.1beta3'], RELEASES['2.0.1beta4'], RELEASES['2.0.1beta5'], RELEASES['2.0.1beta6'], RELEASES['2.0.1beta7'], RELEASES['2.0.1beta8'], RELEASES['2.0.1beta9'], RELEASES['2.0.1'], RELEASES['2.02beta2'], RELEASES['2.0.3'], RELEASES['2.0.4'], RELEASES['2.0.5'], RELEASES['2.0.6'], RELEASES['2.0.7'], RELEASES['2.0.8'], RELEASES['2.0.9'], RELEASES['2.1.0'], RELEASES['2.1.1'], RELEASES['2.1.2'], RELEASES['2.1.3'], RELEASES['2.1.4'], RELEASES['2.1.5'], RELEASES['2.1.6'], RELEASES['2.1.7'], RELEASES['2.1.8'], RELEASES['2.1.9'], RELEASES['2.2.0']):
  return 0x60000
 if version in (RELEASES['1.78R29'], RELEASES['1.78R30'], RELEASES['1.78R31'], RELEASES['1.78R32'], RELEASES['1.78R33'], RELEASES['1.78R34'], RELEASES['1.78R35'], RELEASES['1.78R36'], RELEASES['1.79R1'], RELEASES['1.79R2']):
  return 0x5c000
 if version in (RELEASES['1.78R19'], RELEASES['1.78R20'], RELEASES['1.78R21'], RELEASES['1.78R22'], RELEASES['1.78R23'], RELEASES['1.78R24'], RELEASES['1.78R25'], RELEASES['1.78R26'], RELEASES['1.78R27'], RELEASES['1.78R28'], RELEASES['1.78R29'], RELEASES['1.78R30'], RELEASES['1.78R31'], RELEASES['1.78R32'], RELEASES['1.78R33'], RELEASES['1.78R34'], RELEASES['1.78R35'], RELEASES['1.78R36'], RELEASES['1.79R1'], RELEASES['1.79R2'], RELEASES['1.79R3'], RELEASES['1.79R4'], RELEASES['1.79R5'], RELEASES['1.8R1'], RELEASES['1.8R2'], RELEASES['1.8R3'], RELEASES['1.8R4'], RELEASES['1.8R5'], RELEASES['1.8R6'], RELEASES['1.8R7'], RELEASES['1.8R8'], RELEASES['1.8R9'], RELEASES['1.8R10'], RELEASES['1.8R11'], RELEASES['1.8R12'], RELEASES['1.8R13'], RELEASES['1.8R14'], RELEASES['1.8R15'], RELEASES['1.8R16'], RELEASES['1.8R17'], RELEASES['1.8R18'], RELEASES['1.8R19'], RELEASES['1.9.1beta1'], RELEASES['1.9.1beta2'], RELEASES['1.9.1beta3'], RELEASES['1.9.1beta4'], RELEASES['1.9.1beta5'], RELEASES['1.9.1beta6'], RELEASES['1.9.1beta7'], RELEASES['1.9.1beta8'], RELEASES['1.9.1beta9'], RELEASES['1.9.1beta10'], RELEASES['1.9.1beta11'], RELEASES['1.9.1beta12'], RELEASES['1.9.1beta13'], RELEASES['1.9.1beta14'], RELEASES['1.9.1beta15'], RELEASES['1.9.1beta16'], RELEASES['1.9.1beta17'], RELEASES['1.9.1beta18'], RELEASES['1.9.1beta19'], RELEASES['1.9.1beta20'], RELEASES['1.9.1beta21'], RELEASES['1.9.1beta22'], RELEASES['1.9.1beta23'], RELEASES['1.9.1beta24'], RELEASES['1.9.1beta25'], RELEASES['1.9.1beta26'], RELEASES['1.9.5beta1'], RELEASES['1.9.5beta2'], RELEASES['1.9.5beta3'], RELEASES['1.9.5beta4'], RELEASES['1.9.5beta5'], RELEASES['1.9.5beta6'], RELEASES['1.9.5beta7'], RELEASES['1.9.5beta8'], RELEASES['1.9.5beta9'], RELEASES['1.9.6beta1'], RELEASES['1.9.6beta2'], RELEASES['1.9.6beta3'], RELEASES['1.9.6beta4'], RELEASES['1.9.6beta5'], RELEASES['1.9.6beta6'], RELEASES['1.9.6beta7'], RELEASES['1.9.6beta8'], RELEASES['1.9.6beta9'], RELEASES['1.9.7beta1'], RELEASES['1.9.7beta2'], RELEASES['1.9.7beta3'], RELEASES['1.9.7beta4'], RELEASES['1.9.7beta5'], RELEASES['1.9.7beta6'], RELEASES['1.9.7beta7'], RELEASES['1.9.7beta8'], RELEASES['1.9.7beta9'], RELEASES['1.9.7beta10'], RELEASES['1.9.8beta'], RELEASES['1.9.8beta2'], RELEASES['2.0'], RELEASES['2.0.1beta1'], RELEASES['2.0.1beta2'], RELEASES['2.0.1beta3'], RELEASES['2.0.1beta4'], RELEASES['2.0.1beta5'], RELEASES['2.0.1beta6'], RELEASES['2.0.1beta7'], RELEASES['2.0.1beta8'], RELEASES['2.0.1beta9'], RELEASES['2.0.1'], RELEASES['2.02beta2'], RELEASES['2.0.3'], RELEASES['2.0.4'], RELEASES['2.0.5'], RELEASES['2.0.6'], RELEASES['2.0.7'], RELEASES['2.0.8'], RELEASES['2.0.9'], RELEASES['2.1.0'], RELEASES['2.1.1'], RELEASES['2.1.2'], RELEASES['2.1.3'], RELEASES['2.1.4'], RELEASES['2.1.5'], RELEASES['2.1.6'], RELEASES['2.1.7'], RELEASES['2.1.8'], RELEASES['2.1.9'], RELEASES['2.2.0']):
  return 0x58000
 if version in (RELEASES['1.78R15'], RELEASES['1.78R16']):
  return 0x54000
 if version in (RELEASES['1.78R13'], RELEASES['1.78R14']):
  return 0x50000
 if version == RELEASES['1.78R12']:
  return 0x4c000
 if version in (RELEASES['1.78R10'], RELEASES['1.78R11']):
  return 0x48000
 if version in (RELEASES['1.78R7'], RELEASES['1.78R8'], RELEASES['1.78R9']):
  return 0x44000
 if version in (RELEASES['1.78R4'], RELEASES['1.78R5'], RELEASES['1.78R6']):
  return 0x40000
 if version in (RELEASES['1.78'], RELEASES['1.78R2'], RELEASES['1.78R3']):
  return 0x3c000
 if version in (RELEASES['1.7.4'], RELEASES['1.74'], RELEASES['1.75'], RELEASES['1.76']):
  return 0x34000
 return 0x20000 if version>=0x10604 else 0x10000

def directory(data, version):
 d=dict(zip(NAMES,struct.unpack_from('<64I',data)))
 need(d['version']==version and d['reserved']==0,'Repair version')
 need(256 <= d['ratio'] < d['code_end'] <= CODE_LIMIT-BASE,'Main code bounds')
 need(d['strings']==DATA_BASE-BASE and d['strings']<d['end']<=DATA_LIMIT-BASE,'Main data bounds')
 for name in NAMES[:4]+NAMES[8:20]+NAMES[26:51]+NAMES[56:60]:
  need(256<=d[name]<d['code_end'] and d[name]%4==0,'Code entry '+name)
 for name in NAMES[20:26]+NAMES[51:55]:
  need(d['strings']<=d[name]<d['end'],'Data entry '+name)
 if version==0x10506:
  need(all(d[n]==0 for n in NAMES[60:]),'Unexpected existing extension')
 else:
  need(d['extension']==EXT_BASE-BASE and d['extension']+128<d['extension_code_end']<=d['extension_strings']<d['extension_end']<=d['extension']+extension_limit(version),'Extension bounds')
 return d

def build(source_path, output_path, *, version=VERSION):
 source_path=Path(source_path); output_path=Path(output_path)
 encoded=RELEASES[version]
 isolated=version != VERSION
 profile164=version in ('1.6.4', '1.6.5', '1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0")
 need(source_path.resolve()!=output_path.resolve(),'No in-place edit')
 uploaded=source_path.read_bytes()
 need(len(uploaded)==123280 and hashlib.sha256(uploaded).hexdigest()==UPLOADED_SHA,'Exact uploaded 1.5.8 required')
 need(verify_signature(uploaded)['page_hashes_valid'],'Uploaded 1.5.8 page hashes')
 previous_path=Path(__file__).resolve().parents[1]/'dist'/'1.6.1'/'FanqieAdBlock-1.6.1.dylib'
 previous=previous_path.read_bytes()
 need(hashlib.sha256(previous).hexdigest()==PREVIOUS_SHA,'Exact user-tested 1.6.1 required')
 need(verify_signature(previous)['page_hashes_valid'],'User-tested 1.6.1 page hashes')
 base_path=Path(__file__).resolve().parents[1]/'baseline'/'FanqieAdBlock-1.5.6.dylib'
 source=base_path.read_bytes()
 need(len(source)==90256 and hashlib.sha256(source).hexdigest()==SOURCE_SHA,'Exact uploaded 1.5.6 required')
 original_signature=verify_signature(source)
 need(original_signature['page_hashes_valid'],'Original signature page hashes')
 old=directory(source[BASE:BASE+256],0x10506)
 for a,b in [(BASE+old['code_end'],CODE_LIMIT),(BASE+old['end'],DATA_LIMIT)]:
  need(not any(source[a:b]),'Occupied original padding')
 for a,b in [(BASE,CODE_LIMIT),(DATA_BASE,DATA_LIMIT)]:
  for s in sections(source): need(max(a,s['offset'])>=min(b,s['offset']+s['size']),'Padding overlaps original section')
 for a,v in {0x4b34:'1f2003d5',0x6798:'02008052',0x681c:'1f2003d5',0x6c28:'e003271e',0x6c40:'e003679e',0x6cd0:'1f2003d5'}.items():
  need(source[a:a+4]==bytes.fromhex(v),'Missing earlier fix '+hex(a))
 assembly=compose_assembly(Path(__file__).with_name('floating_bar_162.s'), version)
 obj=assemble_object(assembly); ss=[s for s in sections(obj) if s['name']=='__text']
 need(len(ss)==1 and ss[0]['reloc_count']==0,'Unresolved assembler relocation')
 s=ss[0]; payload=obj[s['offset']:s['offset']+s['size']]
 d=directory(payload,encoded); off=d['extension']
 need(payload[off:off+8]==b'FQ162EXT' and struct.unpack_from('<II',payload,off+8)==(encoded,32),'Extension header')
 e=dict(zip(EXT_NAMES,struct.unpack_from('<28I',payload,off+16)))
 need((e['code_end'],e['strings'],e['end'])==(d['extension_code_end'],d['extension_strings'],d['extension_end']),'Extension directory agreement')
 need(len(payload)==e['end'],'Assembled span')
 for n in EXT_NAMES[:15]: need(off+128<=e[n]<e['code_end'] and e[n]%4==0,'Extension code '+n)
 for n in EXT_NAMES[18:24]: need(e['strings']<=e[n]<e['end'],'Extension data '+n)
 if isolated:
  hook=e['reserved24']
  need(off+128<=hook<e['code_end'] and hook%4==0,'Hook ownership entry bounds')
 if version in ('1.6.5', '1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
  marker=payload.index(b'FQ165HOM')
  home_gate,home_check=struct.unpack_from('<II',payload,marker+8)
  need(all(off+128<=entry<e['code_end'] and entry%4==0 for entry in (home_gate,home_check)),'Host compatibility entries in code')
 if profile164:
  popup=e['reserved25']
  need(off+128<=popup<e['code_end'] and popup%4==0,'Startup popup installer entry bounds')
  tabbar=e['reserved26']
  need(off+128<=tabbar<e['code_end'] and tabbar%4==0,'Tab bar spacing entry bounds')
  ad_install=e['reserved27']
  need(off+128<=ad_install<e['code_end'] and ad_install%4==0,'Ad diagnostic installer entry bounds')
 need(all(e[n]==0 for n in EXT_NAMES[28 if profile164 else 24+isolated:]),'Extension reserved fields')
 for a,b in [(d['code_end'],d['strings']),(d['end'],d['extension'])]: need(not any(payload[a:b]),'Nonzero gap')
 data=bytearray(source); changes=[]
 def replace(a,expected,value,reason):
  need(len(expected)==len(value) and data[a:a+len(value)]==expected,'Patch precondition '+hex(a))
  data[a:a+len(value)]=value
  changes.append({'offset':hex(a),'size':len(value),'reason':reason,
    'old_sha256':hashlib.sha256(expected).hexdigest(),'new_sha256':hashlib.sha256(value).hexdigest()})
 stop=BASE+max(old['code_end'],d['code_end'])
 replace(BASE,source[BASE:stop],payload[:d['code_end']].ljust(stop-BASE,b'\0'),'Rebuild main repair with extension calls')
 stop=BASE+max(old['end'],d['end'])
 replace(DATA_BASE,source[DATA_BASE:stop],payload[d['strings']:d['end']].ljust(stop-DATA_BASE,b'\0'),'Rebuild constants')
 for a,n,link in SITES: replace(a,branch(a,BASE+old[n],link),branch(a,BASE+d[n],link),'Redirect '+n)
 if isolated:
  replace(0x4878,bytes.fromhex('a00200b4'),branch(0x4878,BASE+hook),'Localize legacy hook methods')
 if version in ('1.6.5', '1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
  check='Validate Fanqie bundle identity' if encoded>=0x10704 else 'Validate same-build host'
  route='Enter the runtime capability installers only in Fanqie' if encoded>=0x10704 else 'Accept compatible build or replay the original UUID gate'
  replace(0x4018,bytes.fromhex('00008052'),branch(0x4018,BASE+home_check,True),check+' under the original constructor unwind frame')
  replace(0x401c,branch(0x401c,0xa5c8,True),branch(0x401c,BASE+home_gate),route)
 if profile164:
  replace(0x4650,bytes.fromhex('fa67bba9'),branch(0x4650,BASE+popup),'Install startup popup rule')
  replace(0x6568,bytes.fromhex('0010651e'),branch(0x6568,BASE+tabbar),'Set symmetric tab bar safe area margins')
  replace(0x46d8,branch(0x46d8,0xa580,True),branch(0x46d8,BASE+ad_install,True),'Record executed ad decisions')
  unwound, unwind_report = add_native_unwind(bytes(data), obj, image_base=BASE,
                                            allow_compressed=version in ('1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"))
  at, size = unwind_report['section_offset'], unwind_report['section_size']
  replace(at,bytes(data[at:at+size]),unwound[at:at+size],
   'Link compiler-generated native exception unwind frames into the existing metadata slot')
 marker=b'FQ162RDR'
 need(payload.count(marker)==1,'One reader fix entry table')
 reader_at=payload.index(marker)
 reader_names=['reader_panel','walk','back_prepare','back_restore','image_alignment','layout_observe','finish',
  'control_busy_key','busy_key','owner_back_key','back_owned_key','back_original_key','back_mode_key','last_log_key',
  'settle_control']
 reader_offsets=struct.unpack_from('<15I',payload,reader_at+8)
 reader_entries=dict(zip(reader_names,reader_offsets))
 for name in reader_names[:7]+reader_names[14:]:
  need(off+128<=reader_entries[name]<e['code_end'] and reader_entries[name]%4==0,'Reader code '+name)
 for name in reader_names[7:14]:
  need(e['strings']<=reader_entries[name]<e['end'],'Reader data '+name)
 reader_tail_sites=[(0x5d50,0x746c),(0x5da0,0x746c),(0x5dec,0x75d4),(0x5e38,0x75d4)]
 for site,original_target in reader_tail_sites:
  replace(site,branch(site,original_target),branch(site,BASE+reader_entries['reader_panel']),
   'Replace reader navigation/menu/bottom recursive tail with bounded reader panel')
 for a,n,v in [(0x7848,'style_control','f44fbea9'),(0x7ac4,'style_glyph','eb2bba6d')]:
  replace(a,bytes.fromhex(v),branch(a,BASE+e[n]),'Scoped '+n+' with original trampoline')
 # The original proxy constructor can run before the visibility-stable repair.
 # Its first material must also be Regular if native selection is unavailable.
 replace(0x649c,bytes.fromhex('22008052'),bytes.fromhex('02008052'),
  'Initial proxy factory uses Regular glass rather than Clear')
 replace(0x568,struct.pack('<I',0x10506),struct.pack('<I',encoded),'Dylib version')
 # The shorter product name fits the existing LC_ID_DYLIB command. Preserve
 # command size/order and zero all spare bytes; no load-command movement.
 old_install=source[0x570:0x598]
 need(old_install.split(b'\0',1)[0]==b'@rpath/FanqieAdBlock-1.5.6.dylib',
      'Exact original install name')
 new_install=('@rpath/'+PRODUCT_NAME+'-'+version+'.dylib').encode()+b'\0'
 need(len(new_install)<=len(old_install),'Install name fits existing command')
 replace(0x570,old_install,new_install.ljust(len(old_install),b'\0'),'FanqieX install name')
 old_version='1.5.6'.encode('utf-16le')
 display_version=version.encode('utf-16le')
 settings_allowed=set(range(SETTINGS_VERSION,SETTINGS_VERSION+len(old_version)))
 if len(display_version)==len(old_version) and version not in ('1.8R1', '1.8R2', '1.8R3', '1.8R4', '1.8R5', '1.8R6', '1.8R7', '1.8R8', '1.8R9', '1.8R10', '1.8R11', '1.8R12', '1.8R13', '1.8R14', '1.8R15', '1.8R16', '1.8R17', '1.8R18', '1.8R19', '1.9.1beta1', '1.9.1beta2', '1.9.1beta3', '1.9.1beta4', '1.9.1beta5', '1.9.1beta6', '1.9.1beta7', '1.9.1beta8', '1.9.1beta9', '1.9.1beta10', '1.9.1beta11', '1.9.1beta12', '1.9.1beta13', '1.9.1beta14', '1.9.1beta15', '1.9.1beta16', '1.9.1beta17', '1.9.1beta18', '1.9.1beta19', '1.9.1beta20', '1.9.1beta21', '1.9.1beta22', '1.9.1beta23', '1.9.1beta24', '1.9.1beta25', '1.9.1beta26', '1.9.5beta1', '1.9.5beta2', '1.9.5beta3', '1.9.5beta4', '1.9.5beta5', '1.9.5beta6', '1.9.5beta7', '1.9.5beta8', '1.9.5beta9', '1.9.6beta1', '1.9.6beta2', '1.9.6beta3', '1.9.6beta4', '1.9.6beta5', '1.9.6beta6', '1.9.6beta7', '1.9.6beta8', '1.9.6beta9', '1.9.7beta1', '1.9.7beta2', '1.9.7beta3', '1.9.7beta4', '1.9.7beta5', '1.9.7beta6', '1.9.7beta7', '1.9.7beta8', '1.9.7beta9', '1.9.7beta10', '1.9.8beta', '1.9.8beta2', '2.0', '2.0.1beta1', '2.0.1beta2', '2.0.1beta3', '2.0.1beta4', '2.0.1beta5', '2.0.1beta6', '2.0.1beta7', '2.0.1beta8', '2.0.1beta9', '2.0.1', '2.02beta2', '2.0.3', '2.0.4', '2.0.5', '2.0.6', '2.0.7', '2.0.8', '2.0.9', '2.1.0', '2.1.1', '2.1.2', '2.1.3', '2.1.4', '2.1.5', '2.1.6', '2.1.7', '2.1.8', '2.1.9', '2.2.0'):
  replace(SETTINGS_VERSION,old_version,display_version,'Settings version')
 else:
  # The version is part of a fixed CFString that also contains the help text.
  # Shift the text after the version and update the UTF-16 length in __cfstring.
  footer=source[SETTINGS_VERSION:SETTINGS_END]
  need(footer.startswith(old_version), 'Original settings footer version')
  if 'beta' in version:
   new_footer=(version+'。开关自动保存，重启生效。').encode('utf-16le')
  elif version in ('1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
   new_footer=(version+'。开关自动保存。退出番茄小说再打开生效。').encode('utf-16le')
  elif version in ('1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9'):
   # The R-series needs one extra UTF-16 code unit. Remove the redundant 后 in the
   # restart help text, preserving the fixed CFString address and allocation.
   new_footer=(version+'。开关自动保存。完全退出番茄小说再打开生效。').encode('utf-16le')
  else:
   need(len(display_version)<len(old_version), 'Shorter settings version must fit the original footer')
   new_footer=display_version+footer[len(old_version):]
  need(len(new_footer)<=len(footer), 'Settings footer stays within its original UTF-16 allocation')
  replace(SETTINGS_VERSION,footer,new_footer.ljust(len(footer),b'\0'),'Settings footer version')
  replace(SETTINGS_LENGTH,struct.pack('<Q',(SETTINGS_END-SETTINGS_START)//2),
          struct.pack('<Q',(SETTINGS_VERSION-SETTINGS_START+len(new_footer))//2),
          'Settings footer UTF-16 length')
  settings_allowed.update(range(SETTINGS_VERSION,SETTINGS_END))
  settings_allowed.update(range(SETTINGS_LENGTH,SETTINGS_LENGTH+8))
 if encoded>=RELEASES['1.9.7beta5']:
  # The host settings opener uses this same constant for UIButton and glass configuration titles.
  old_entry_title='去广告设置'.encode('utf-16le')+b'\0\0'
  entry_title=PRODUCT_NAME.encode('ascii')
  need(len(entry_title)<len(old_entry_title),'Host settings title fits its original string storage')
  entry_string=0xebca
  entry_flags,entry_length=0x113c0,0x113d0
  replace(entry_string,old_entry_title,entry_title.ljust(len(old_entry_title),b'\0'),'Name the host settings entry FanqieX')
  replace(entry_flags,struct.pack('<Q',0x7d0),struct.pack('<Q',0x7c8),'Use the original ASCII constant string encoding')
  replace(entry_length,struct.pack('<Q',5),struct.pack('<Q',len(entry_title)),'Set host settings entry title length')
  # Give both appearances a real table-header wrapper. Preserve the existing
  # button dimensions, target, and any native header above it.
  replace(0x4fa8,bytes.fromhex('480c0037'),bytes.fromhex('1f2003d5'),'Use the settings header wrapper with or without glass')
  replace(0x4fe4,bytes.fromhex('4809e8d2'),bytes.fromhex('c809e8d2'),'Reserve 60 points below the native header for the settings entry')
  for start,size in ((entry_string,len(old_entry_title)),(entry_flags,8),(entry_length,8),(0x4fa8,4),(0x4fe4,4)):
   settings_allowed.update(range(start,start+size))
 uu=[o for c,o,n in macho_commands(source) if c==0x1b]; need(len(uu)==1,'One UUID')
 extension=payload[off:e['end']]
 ident=bytearray(hashlib.sha256(bytes(data[:original_signature['signature_offset']])+extension).digest()[:16])
 ident[6]=(ident[6]&15)|0x50; ident[8]=(ident[8]&63)|0x80
 replace(uu[0]+8,source[uu[0]+8:uu[0]+24],bytes(ident),'Deterministic UUID')
 allowed=set()
 for change in changes:
  a=int(change['offset'],16); allowed.update(range(a,a+change['size']))
 need(not any(a!=b and i not in allowed for i,(a,b) in enumerate(zip(source,data))),'Unexpected edit before extension')
 capacity=((len(extension)+0x3fff)//0x4000)*0x4000
 if profile164 and 0x10000<capacity<0x20000:
  capacity=0x20000
 need(capacity<=extension_limit(encoded),'Extension exceeds reviewed release capacity')
 out=extend(bytes(data),extension,capacity=capacity,identifier=PRODUCT_NAME+'-'+version+'.dylib')
 layout=verify_extension(bytes(data),out,extension); sig=verify_signature(out)
 # Compare actual original sections against the user's 1.5.8, independent
 # of the 1.5.6 reconstruction. Only explicitly reviewed entry branches, the
 # initial material style immediate and displayed version string may differ;
 # ad handling and host UUID gate
 # cannot be silently reverted during the clean rebuild.
 original_allowed=settings_allowed
 for a,n,link in SITES:
  original_allowed.update(range(a,a+4))
 for a in (0x7848,0x7ac4,0x5d50,0x5da0,0x5dec,0x5e38,0x649c):
  original_allowed.update(range(a,a+4))
 if version in ('1.6.5', '1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R19', '1.78R20', '1.78R21', '1.78R22', '1.78R23', '1.78R24', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
  original_allowed.update(range(0x4018,0x4020))
 if isolated:
  original_allowed.update(range(0x4878,0x487c))
 if profile164:
  original_allowed.update(range(0x4650,0x4654))
  original_allowed.update(range(0x6568,0x656c))
  original_allowed.update(range(0x46d8,0x46dc))
  original_allowed.update(range(unwind_report['section_offset'],
   unwind_report['section_offset']+unwind_report['section_size']))
 original_checked=0
 for sec in sections(uploaded):
  a=sec['offset']; b=a+sec['size']
  need(b<=0x14000,'Unexpected original section outside fixed image')
  need(not any(uploaded[i]!=out[i] and i not in original_allowed for i in range(a,b)),
       'Unexpected change relative to uploaded 1.5.8 in original section '+sec['name'])
  need(not any(previous[i]!=out[i] and i not in original_allowed for i in range(a,b)),
       'Unexpected change relative to user-tested 1.6.1 in original section '+sec['name'])
  original_checked += b-a
 need(sig['page_hashes_valid'],'Candidate page hashes')
 need(hashlib.sha256(source_path.read_bytes()).hexdigest()==UPLOADED_SHA,'Input changed')
 report={'product_name':PRODUCT_NAME,'version':version,'source_version':'1.6.1','source_sha256':PREVIOUS_SHA,
  'reconstruction_input_version':'1.5.8','reconstruction_input_sha256':UPLOADED_SHA,
  'rebuild_base_sha256':SOURCE_SHA,
  'candidate_sha256':hashlib.sha256(out).hexdigest(),'size_bytes':len(out),
  'changes':changes,'signature':sig,'extension_layout':layout,'uuid':str(uuid.UUID(bytes=bytes(ident))),
  'main_directory':{k:(v+BASE if k not in ('version','reserved') else v) for k,v in d.items()},
  'extension_directory':{k:(v+BASE if v else 0) for k,v in e.items()},
  'reader_directory':{k:v+BASE for k,v in reader_entries.items()},
  'original_unchanged':True,'original_sections_compared_to_uploaded_bytes':original_checked,'device_ui_tested':False,
  'limits':['Original plugin/host sources unavailable; repair sources are provided.',
   'No iPhone, native UIKit renderer, simulator or dyld load executed.',
   'Ad-hoc page hashes do not establish device signing/injection acceptance.',
   'Normal IPA re-signing is still required.',
   'Unknown/controller/scroll content in native wrapper prevents suppression.',
   'Regular base/native gray selection, shelf first-frame composition and original reader controls have not been visually checked on a device.',
   'Removed repeat-layout mutations are instruction-tested; real touch-to-action latency remains unmeasured.',
   'Diagnostics observe bounded plugin state; pending writes are not crash durable.']}
 if profile164:
  report['native_unwind'] = unwind_report
 output_path.parent.mkdir(parents=True,exist_ok=True)
 output_path.write_bytes(out)
 output_path.with_suffix('.validation.json').write_text(json.dumps(report,indent=2)+'\n')
 output_path.with_suffix('.preextend').write_bytes(data)
 output_path.with_suffix('.extension.bin').write_bytes(extension)
 output_path.with_suffix('.composed.s').write_text(assembly)
 output_path.with_suffix('.patch-disassembly.txt').write_text('\n'.join(disassemble(payload[d['ratio']:d['code_end']],BASE+d['ratio']))+'\nEXTENSION:\n'+'\n'.join(disassemble(payload[off+128:e['code_end']],EXT_BASE+128))+'\n')
 return report

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__); p.add_argument('source'); p.add_argument('output')
 p.add_argument('--version',choices=RELEASES,default=VERSION); a=p.parse_args()
 r=build(a.source,a.output,version=a.version)
 print(json.dumps({k:r[k] for k in ('version','candidate_sha256','size_bytes','device_ui_tested')},indent=2))
