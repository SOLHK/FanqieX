#!/usr/bin/env python3
"""Exercise the reader chevron before and after UIButton restores its own image frame."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from arm64 import require, release_version
from test_alignment167 import icon, machine, call, material, EXTRA
from test_feed_viewport import labels_for
from test_home_glass165 import LABELS


def exercise(data, labels, optical=None):
    if optical is None:
        optical = release_version(data) in ('1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0")
    cpu, rt = machine(data, labels)
    rt.labels = labels
    call(cpu, labels, 'LFQH_FQHInstall')
    nav = rt.view('FQReaderSaasNavigationView', 'reader navigation', (0., 62., 440., 44.), rt.ROOT)
    back = icon(rt, nav, 'back', (16., 10., 24., 24.), image_size=(24.,24.))
    other = icon(rt, nav, 'ordinary', (370., 10., 24., 24.))
    rt.objects[nav].state.update(backBtn=back, insertObjs=rt.obj('NSArray', 'empty inserts', items=[]))
    button = rt.objects[back].state
    glyph = rt.objects[button['imageView']].state
    original = copy.deepcopy(button)
    original_glyph = glyph['frame']
    pinned = release_version(data) == '2.2.0'
    measured = pinned or release_version(data) == '2.1.9'
    target = None
    if measured:
        # UIKit supplies the measured alpha center. Exercise the assembled
        # reader layout with both the older image and a centered replacement.
        rt._class('FQXDockMotion', 'NSObject')
        motion = rt.classes['FQXDockMotion']
        handle = rt.handle
        ink = (5.5 / 24., .5)
        def bridge(cpu, pc):
            nonlocal target
            if pc == 0xa5d4 and cpu.x[0] == motion:
                name = rt.selector_names.get(cpu.x[1])
                if name == 'respondsToSelector:':
                    sel = rt.selector_names.get(cpu.x[2])
                    return rt.finish(cpu, int(sel == 'readerBackInkCenter:' or
                                              (pinned and sel == 'setReaderBackButton:imageFrame:')))
                if name == 'setReaderBackButton:imageFrame:':
                    require(cpu.x[2] == back, 'Only the reader back button receives the layout override')
                    rect = tuple(cpu.fp(i) for i in range(4))
                    target = rect if rect[2] and rect[3] else None
                    if target:
                        glyph['frame'] = target
                    return rt.finish(cpu)
                if name == 'readerBackInkCenter:':
                    require(cpu.x[2] == button['imageView'], 'Measure the active back glyph')
                    return rt.finish(cpu, fp=ink)
            return handle(cpu, pc)
        rt.handle = bridge

    def centered():
        glass = rt.objects[material(cpu, rt, labels, back)].state['frame']
        image = glyph['frame']
        if optical:
            # Exact host SSBizReader.bundle reading_navigation_button_back_opt
            # alpha bounds (exclusive right/bottom), extracted independently
            # from the supplied 7.4.3 Assets.car. A centered transparent canvas
            # previously left the visible chevron 4.875pt left of the glass.
            for pixels, box in ((48., (1.,6.,21.,41.)), (72., (2.,9.,31.,61.))):
                x = image[0]+(box[0]+box[2])*.5/pixels*image[2]
                y = image[1]+(box[1]+box[3])*.5/pixels*image[3]
                require(abs(x-glass[0]-glass[2]*.5) < 0.001 and
                        abs(y-glass[1]-glass[3]*.5) <= 1./3.,
                        'The actual back-arrow alpha bounds are visually centered in glass')
        else:
            require(image[0]+image[2]*.5 == glass[0]+glass[2]*.5 and
                    image[1]+image[3]*.5 == glass[1]+glass[3]*.5,
                    'Historical R10/R11 centered only the transparent image canvas')

    def native_button_layout():
        if pinned:
            # Reproduce UIKit resetting the full 24pt canvas after the nav pass.
            glyph['frame'] = original_glyph
            if target:
                glyph['frame'] = target
            return
        top, left, bottom, right = button['imageEdgeInsets']
        x, y, width, height = original_glyph
        glyph['frame'] = (x+left, y+top, width-left-right, height-top-bottom)

    call(cpu, labels, 'LFQH_FQHReader', nav)
    centered()
    expected = (3.,13.875,3.,-7.875) if optical else (3.,9.,3.,-3.)
    if pinned:
        require(target == glyph['frame'] and button['imageEdgeInsets'] == original['imageEdgeInsets'],
                'First layout pins the visible arrow without changing UIButton insets')
    else:
        require(button['imageEdgeInsets'] == expected, 'Persistent inset geometry matches the visible glass')
    native_button_layout()
    centered()
    for _ in range(10):
        call(cpu, labels, 'LFQH_FQHReader', nav)
        native_button_layout()
        centered()
    if measured:
        for width, ink in ((402., (.4921875, .484375)), (1180., (.5, .5)), (820., (.5, .484375))):
            rt.objects[nav].state['bounds'] = (0., 0., width, 44.)
            call(cpu, labels, 'LFQH_FQHReader', nav)
            for phase in ('first frame', 'button relayout'):
                if phase == 'button relayout':
                    native_button_layout()
                x, y, w, h = glyph['frame']
                gx, gy, gw, gh = rt.objects[material(cpu, rt, labels, back)].state['frame']
                require((x + w * ink[0], y + h * ink[1]) == (gx + gw / 2, gy + gh / 2),
                        f'Chevron centered at {width}pt on {phase}')
    if pinned:
        stable = glyph['frame']
        for top in (-44., 0., 62., 0., -44., 62.):
            rt.objects[nav].state['frame'] = (0., top, 402., 44.)
            native_button_layout()
            require(glyph['frame'] == stable and stable[2:] == (18., 18.),
                    'Late button-only passes retain both position and size during a toolbar transition')
    require(button['frame'] == original['frame'] and all(row in button['control_targets'] for row in original['control_targets']) and
            button['images'] == original['images'], 'Original back action, image asset and tap host remain intact')
    require(rt.objects[other].state['imageEdgeInsets'] == (0.,0.,0.,0.), 'Unrelated UIButton is unchanged')
    rt.objects[rt.DEFAULTS].state['values']['FanqieAdBlock.GlassDisabled.1'] = True
    call(cpu, labels, 'LFQH_FQHReader', nav)
    require(target is None, 'Disabling glass releases the late image override')
    require(button['imageEdgeInsets'] == original['imageEdgeInsets'] and glyph['frame'] == original_glyph,
            'Disabling restores native insets and image geometry')
    rt.objects[rt.DEFAULTS].state['values']['FanqieAdBlock.GlassDisabled.1'] = False
    call(cpu, labels, 'LFQH_FQHReader', nav)
    button['imageEdgeInsets'] = (1.,2.,3.,4.)
    glyph['frame'] = (2.,1.,18.,20.)
    rt.objects[rt.DEFAULTS].state['values']['FanqieAdBlock.GlassDisabled.1'] = True
    call(cpu, labels, 'LFQH_FQHReader', nav)
    require(button['imageEdgeInsets'] == (1.,2.,3.,4.) and glyph['frame'] == (2.,1.,18.,20.),
            'Restoration preserves a newer host-owned image layout')
    return {'centered_before_and_after_native_layout': True, 'visible_artwork_centered': optical, 'stable_layouts': 10,
            'native_action_preserved': True, 'restore_and_host_ownership': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    data = args.candidate.read_bytes()
    labels = labels_for(data, args.candidate.with_suffix('.composed.s'), list(dict.fromkeys(LABELS+EXTRA)))
    report = {'passed': True, 'candidate_sha256': hashlib.sha256(data).hexdigest(),
              **exercise(data, labels), 'device_tested': False}
    args.report.write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    print(json.dumps(report, indent=2))
