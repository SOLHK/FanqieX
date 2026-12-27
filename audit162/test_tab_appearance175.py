"""Execute the complete floating-bar repair against explicit page/color APIs.

The host background resolver and UIKit traits are modeled boundaries. Actual
candidate ARM64 decides appearance, foreground, material ownership and updates.
This does not render UIKit pixels or claim iPhone visual acceptance.
"""
import argparse
import hashlib
import json
from pathlib import Path

from arm64 import release_version, require
from test_feed_viewport import labels_for
from test_native_orchestration162 import Runtime as Base, make, repair, effect_writes


class Runtime(Base):
    BACKGROUND = 0x330d0000

    def __init__(self, *args, **options):
        super().__init__(*args, **options)
        if 'SSTabBarController' not in self.classes:
            self._class('SSTabBarController', 'UIViewController')
        self._add(self.classes['SSTabBarController'], 'bottomTabBackgroundColorWithTabModel:',
                  self.BACKGROUND, '@24@0:8@16')
        self.page = self.obj('UIViewController', 'selected page', currentTabModel=0)
        self.owner = self.obj('SSTabBarController', 'tab owner', selectedViewController=self.page)
        self.objects[self.BAR].state['delegate'] = self.owner
        self.background = self.fresh_color((0, 0, 0, 1))
        self.style_writes = []
        self.ink_writes = []
        self.model_reads = []
        self.appearance_records = []
        self.labels = {}
        for button in self.buttons:
            self.objects[button].state.update(titleColors={}, tintColor=self.color('stockInk'))

    def responds(self, receiver, name):
        if receiver in self.objects:
            if self.is_kind(receiver, self.UIView) and name == 'traitCollection':
                return True
            if self.is_kind(receiver, self.classes['UIColor']) and name in (
                    'resolvedColorWithTraitCollection:', 'description'):
                return True
        return super().responds(receiver, name)

    def handle(self, cpu, pc):
        local = pc - self.slide
        if local == 0xa5ec:
            super().handle(cpu, pc)
            for offset, byte in enumerate(self.string(cpu.x[0]).encode() + b'\0'):
                cpu.memory[cpu.x[0] + offset] = byte
            return True
        if local == self.labels.get('Lrecord_named'):
            self.appearance_records.append((self.string(cpu.x[0]), self.native(cpu.x[1])))
            return self.finish(cpu)
        if pc == self.BACKGROUND:
            self.model_reads.append(cpu.x[2])
            return self.finish(cpu, self.background)
        if local == 0xa5d4 and cpu.x[0] in self.objects:
            receiver = cpu.x[0]
            name = self.selector_names.get(cpu.x[1])
            state = self.objects[receiver].state
            if name in ('delegate', 'selectedViewController', 'currentTabModel', 'bookStoreTabContext',
                        'containerProvider', 'currentCategoryTabModel', 'tintColor', 'overrideUserInterfaceStyle'):
                return self.finish(cpu, state.get(name, 0))
            if name == 'setOverrideUserInterfaceStyle:':
                state['overrideUserInterfaceStyle'] = cpu.x[2]
                self.style_writes.append((receiver, cpu.x[2]))
                return self.finish(cpu)
            if name == 'titleColorForState:':
                return self.finish(cpu, state.get('titleColors', {}).get(cpu.x[2], 0))
            if name == 'setTitleColor:forState:':
                state.setdefault('titleColors', {})[cpu.x[3]] = cpu.x[2]
                self.ink_writes.append((receiver, cpu.x[3], cpu.x[2]))
                return self.finish(cpu)
            if name == 'description' and self.is_kind(receiver, self.classes['UIColor']):
                return self.finish(cpu, self.text_object(str(self.semantic_rgba(receiver))))
            if name == 'isEqual:' and self.is_kind(receiver, self.classes['UIColor']):
                return self.finish(cpu, int(receiver == cpu.x[2]))
        return super().handle(cpu, pc)


def fixture(data, labels, slide=0):
    cpu, runtime, entries = make(data, slide=slide, runtime_class=Runtime)
    runtime.labels = labels
    return cpu, runtime, entries


def exercise(data, labels, slide):
    cpu, runtime, entries = fixture(data, labels, slide)
    frames = {view: runtime.objects[view].state['frame'] for view in
              (runtime.WINDOW, runtime.ROOT, runtime.SCROLL, runtime.BAR, runtime.PROXY)}
    repair(cpu, runtime, entries)
    require(runtime.objects[runtime.PROXY].state['overrideUserInterfaceStyle'] == 2,
            'A black drama page makes the real mounted glass dark in a light system')
    effect = runtime.objects[runtime.PROXY].state['effect']
    control = runtime.control()
    drag_selection = release_version(data) in ('1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0")
    input_surface = runtime.associated(runtime.PROXY, 'overlay') if drag_selection else control
    require(effect and input_surface and runtime.objects[effect].state['style'] == 0,
            'Dark appearance retains Regular glass and the active input surface')
    require(runtime.objects[runtime.PROXY].state['backgroundColor'] == runtime.color('clearColor'),
            'Appearance does not add an opaque mask behind the glass')
    for button in runtime.buttons:
        state = runtime.objects[button].state
        require(state['tintColor'] == runtime.color('labelColor') and
                state['titleColors'] == {i: runtime.color('labelColor') for i in range(8)},
                'Visible buttons use semantic foreground in every selected/highlighted/disabled state')
    writes = (len(runtime.style_writes), len(runtime.ink_writes), len(effect_writes(runtime)))
    for _ in range(8):
        repair(cpu, runtime, entries)
    require(writes == (len(runtime.style_writes), len(runtime.ink_writes), len(effect_writes(runtime))),
            'Settled repairs do not churn style, ink or glass')

    # The host resolver is authoritative for the selected tab/subtab, so an
    # unchanged system style can coexist with either a light or a dark page.
    model = runtime.obj('NSObject', 'selected bookstore subtab')
    runtime.objects[runtime.page].state['currentTabModel'] = model
    for rgba, expected in [((1, 1, 1, 1), 1), ((0.1, 0.14, 0.2, 1), 2), ((0.97, 0.97, 0.97, 1), 1)]:
        runtime.background = runtime.fresh_color(rgba)
        repair(cpu, runtime, entries)
        require(runtime.objects[runtime.PROXY].state['overrideUserInterfaceStyle'] == expected,
                'Page switches refresh the local material appearance')
        if drag_selection:
            require(all(runtime.objects[button].state['overrideUserInterfaceStyle'] == expected
                        for button in runtime.buttons),
                    'The buttons over the glass inherit the same page-local appearance')
        require(runtime.model_reads[-1] == model, 'Current subtab model reaches the host resolver')
    runtime.objects[runtime.BAR].state['userInterfaceStyle'] = 2
    runtime.background = runtime.fresh_color(dynamic={1: (1, 1, 1, 1), 2: (0, 0, 0, 1)})
    repair(cpu, runtime, entries)
    require(runtime.objects[runtime.PROXY].state['overrideUserInterfaceStyle'] == 2,
            'Dynamic page colors resolve in host traits, not the previously forced capsule traits')
    runtime.objects[runtime.BAR].state['userInterfaceStyle'] = 1
    repair(cpu, runtime, entries)
    require(runtime.objects[runtime.PROXY].state['overrideUserInterfaceStyle'] == 1,
            'System returning to light updates a dynamic light page')
    runtime.background = runtime.fresh_color((0.05, 0.05, 0.05, 1), conversion='gray')
    repair(cpu, runtime, entries)
    require(runtime.objects[runtime.PROXY].state['overrideUserInterfaceStyle'] == 2,
            'Grayscale black backgrounds also select dark glass')
    runtime.background = runtime.fresh_color((0, 0, 0, 0))
    repair(cpu, runtime, entries)
    require(runtime.objects[runtime.PROXY].state['overrideUserInterfaceStyle'] == 0,
            'A transparent background leaves the capsule inheriting the host appearance')

    # A subsequent host sync may write explicit ink; the next repair fixes the
    # visible buttons, even though the selected scene has not changed.
    runtime.objects[runtime.buttons[0]].state['titleColors'][4] = runtime.color('lateBlackInk')
    repair(cpu, runtime, entries)
    require(runtime.objects[runtime.buttons[0]].state['titleColors'][4] == runtime.color('labelColor'),
            'Late selected-state ink is repaired')
    styled_views = (runtime.PROXY, *runtime.buttons) if drag_selection else (runtime.PROXY,)
    require(all(view in styled_views for view, _ in runtime.style_writes),
            'Window, page, reader and global app appearance are never overridden')
    require(all(runtime.objects[view].state['frame'] == frame for view, frame in frames.items()),
            'Appearance changes preserve the accepted video, control and dock geometry')
    require(runtime.objects[runtime.PROXY].state['effect'] == effect,
            'Light/dark switches reuse the existing effect')
    if drag_selection:
        require(runtime.associated(runtime.PROXY, 'overlay') == input_surface,
                'Light/dark switches reuse the drag overlay')
        cpu.run(0x56c0, runtime.BAR, runtime.sel('fqab_homeTabPressed:'), runtime.buttons[0],
                max_steps=3000000)
    else:
        require(runtime.control() == control, 'Light/dark switches reuse native input')
        runtime.fire(cpu, index=0)
    require(runtime.route_calls == [0], 'The original selection route still navigates once')
    return {'slide': hex(slide),
            'local_style_sequence': [value for view, value in runtime.style_writes if view == runtime.PROXY],
            'material_writes': len(effect_writes(runtime)), 'geometry_unchanged': True,
            'global_appearance_untouched': True, 'late_ink_repaired': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    data = args.candidate.read_bytes()
    labels = labels_for(data, args.candidate.with_suffix('.composed.s'), ['Lrecord_named'])
    rows = [exercise(data, labels, slide) for slide in (0, 0x180000000)]
    previous = None
    if args.previous:
        old = args.previous.read_bytes()
        old_labels = labels_for(old, args.previous.with_suffix('.composed.s'), ['Lrecord_named'])
        cpu, runtime, entries = fixture(old, old_labels)
        repair(cpu, runtime, entries)
        require(runtime.objects[runtime.PROXY].state.get('overrideUserInterfaceStyle', 0) == 0,
                'Previous R7 reproduces system-light glass on the same black page')
        previous = {'sha256': hashlib.sha256(old).hexdigest(), 'light_system_on_dark_page_reproduced': True}
    report = {'passed': True, 'sha256': hashlib.sha256(data).hexdigest(), 'cases': rows,
              'previous': previous, 'device_tested': False, 'pixel_rendering_tested': False}
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
