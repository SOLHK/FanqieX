#!/usr/bin/env python3
"""Execute the complete repair with four real modeled tab buttons.

No repair entry is intercepted. Platform/Foundation/host IMPs are modeled;
candidate instructions implement the full control flow. This is not UIKit.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from arm64 import CPU, release_version, require
from interaction_runtime import Runtime as Interaction, read_entries
from legacy_runtime import Runtime as Legacy

class Integrated(Interaction, Legacy):
    def handle(self,cpu,pc):
        if pc-self.slide==self.entries['main_repair']:
            # Remove the dedicated interaction audit's component isolation.
            return Legacy.handle(self,cpu,pc)
        return super().handle(cpu,pc)

def run(data):
    entries=read_entries(data)
    words=struct.unpack_from('<64I',data,0x800)
    ext=struct.unpack_from('<28I',data,0x800+words[60]+16)
    e={k:0x800+ext[i] for i,k in [(0,'update'),(1,'restore'),(7,'poll'),
       (19,'monitor_key'),(21,'timer_key')]}
    r=Integrated(data,entries)
    # Match the uploaded 440x956 screen: the list reaches beneath y=882 bar.
    r.objects[r.SCROLL].state.update(frame=(0,106,440,850), bounds=(0,0,440,850),
                                     contentSize=(440,2200))
    c=CPU(data,r,ranges=[(0x900,entries['main_code_end']),
                         (0x14080,entries['extension_code_end']), (0x4000,0xa574)])
    c.pointers.update(r.rebase_pointers)
    cases=[]
    c.run(entries['main_repair'],r.BAR)
    overlay=r.associated(r.PROXY,'overlay'); lens=r.associated(r.PROXY,'lens')
    ctrl=r.associated(r.PROXY,'controller'); pan=r.associated(r.PROXY,'pan')
    require(overlay and lens and ctrl and pan,'Full repair constructs interaction')
    require(r.objects[r.BAR].state['subviews'][-1]==overlay,'Foreground overlay is topmost')
    require(r.objects[r.EDGE].state['hidden'],'Full repair manages scroll edge alongside interaction')
    monitor=r.associations[(r.BAR,e['monitor_key'])]
    timer=r.associations[(monitor,e['timer_key'])]
    require(r.objects[timer].state['interval']==.25,'Scoped monitor interval')
    require((timer,'kCFRunLoopCommonModes') in r.objects[r.main_runloop].state['timers'],
            'Scrolling does not exclude the monitor run-loop mode')
    cases.append({'name':'full_repair_material_interaction_edge_monitor','passed':True})

    start=len(r.events)
    for _ in range(3): c.run(entries['main_repair'],r.BAR)
    reorders=[x for x in r.events[start:] if x['event']=='bring_front']
    require(not reorders,'Stable maintenance never swaps base/lens foreground order')
    cases.append({'name':'stable_foreground_no_glass_z_order_churn','passed':True})

    r.objects[pan].state.update(state=1,location=(259,28))
    c.run(entries['pan'],ctrl,r.sel('pan:'),pan)
    r.objects[pan].state.update(state=2,location=(154,28))
    c.run(entries['pan'],ctrl,r.sel('pan:'),pan)
    dragging=r.objects[lens].state['frame']
    require(r.route_calls==[],'Dragging has not loaded another page')
    r.objects[r.SCROLL].state['bounds']=(0,512,440,850)
    for _ in range(4):
        r.now+=.25
        c.run(e['poll'],monitor,r.sel('fqabPoll:'),timer,max_steps=3000000)
    require(r.objects[lens].state['frame']==dragging and r.associated(ctrl,'drag'),
            'Actual complete monitor/rescan keeps a live drag')
    r.objects[pan].state.update(state=3,location=(55,28))
    c.run(entries['pan'],ctrl,r.sel('pan:'),pan,max_steps=3000000)
    require(r.route_calls==[0] and r.selected_index()==0,'Click/sync/complete repair route commits once')
    require(r.objects[lens].state['frame']==r.objects[r.buttons[0]].state['frame'],
            'Full sync displays actual selected tab')
    cases.append({'name':'pan_poll_original_route_full_repair_closed_loop','passed':True})

    r.flush_main(c); r.drain_operations(c)
    from new_scenarios import saved
    records=saved(r)
    selection_records = [item.get('data', {}) for item in records
                         if item.get('data', {}).get('glassSelectionLens')]
    require(selection_records, 'Actual snapshots include the selection lens')
    if release_version(data) in ('1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
        active = [row for row in selection_records if row.get('glassSelectionDragging')]
        idle = [row for row in selection_records if not row.get('glassSelectionDragging')]
        require(active and all(row['glassSelectionLens'].get('effectClass') == 'UIGlassEffect'
                              for row in active),
                'Active drag snapshots show system glass on the moving lens')
    else:
        idle = selection_records
    require(idle and all(row['glassSelectionLens'].get('effectClass') in (None, 'nil', 'NSNull')
                         for row in idle),
            'The resting selection uses adaptive fill')
    effect = r.objects[r.PROXY].state['effect']
    require(effect and r.class_names[r.objects[effect].cls] == 'UIGlassEffect' and
            r.objects[effect].state['style'] == 0,
            'Complete fallback repair uses one Regular glass surface')
    require(any(any(v.get('bounds',[0,0])[1]==512 for v in item.get('data',{}).get('managedScrolls',[]))
                for item in records),'Actual scrolling offset is captured without bar layout')
    cases.append({'name':'scroll_offset_and_lens_diagnostic_observation','passed':True})

    c.run(0x6db4,r.BAR,r.PROXY,max_steps=3000000)
    require(not r.objects[r.EDGE].state['hidden'],'Original edge restored')
    require(not r.associated(r.PROXY,'overlay'),'Interaction ownership cleared')
    require(all(r.objects[b].state['superview']==r.PROXY_CONTENT for b in r.buttons),
            'Original button ownership restored')
    require(not r.objects[timer].state['valid'] and (r.BAR,e['monitor_key']) not in r.associations,
            'Original restore invalidates monitor and releases its owner association')
    cases.append({'name':'original_restore_tears_down_all_extensions','passed':True})
    return {'sha256':hashlib.sha256(data).hexdigest(),'passed':True,'cases':cases,
            'instructions':c.steps,'repair_entries_intercepted':False,
            'device_ui_tested':False,'limitations':['Objective-C/UIKit and host methods are modeled.',
                'No GPU glass sampling, physical touches, iOS load or installation is tested.']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args();r=run(a.candidate.read_bytes());s=json.dumps(r,indent=2)+'\n'
    if a.output:a.output.write_text(s)
    print(s)
