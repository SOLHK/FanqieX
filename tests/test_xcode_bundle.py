"""Reject mixed-commit or modified Apple artifacts before byte-level audits."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_xcode27 import matches_apple_toolchain
from verify162 import digest, validated_xcode_bundle


class XcodeArtifactTests(unittest.TestCase):
    VERSION = '1.78'

    def fixture(self, folder):
        candidate = Path(folder) / f'FanqieX-{self.VERSION}.dylib'
        # This test isolates provenance validation. Real Mach-O, assembly and
        # unwind checks remain separate mandatory verify162.py audit steps.
        candidate.write_bytes(b'provenance test candidate')
        for suffix in ('.composed.s', '.preextend', '.extension.bin'):
            candidate.with_suffix(suffix).write_bytes(suffix.encode())
        validation = {'version': self.VERSION, 'candidate_sha256': digest(candidate),
                      'native_unwind': {'passed': True}}
        report = {
            'plugin_version': self.VERSION, 'candidate_sha256': digest(candidate),
            'passed': True, 'two_builds_identical': True,
            'github_sha': 'a' * 40, 'xcode': 'Xcode 27.2\nBuild version test',
            'sdk_version': '27.2',
            'composed_assembly_sha256': digest(candidate.with_suffix('.composed.s')),
            'audit_input_sha256': {
                suffix: digest(candidate.with_suffix(suffix))
                for suffix in ('.preextend', '.extension.bin')},
            'native_source_sha256': {
                path: digest(ROOT / path)
                for path in ('native/AlignedGlass.m', 'native/FanqieXDiagnostics.m')},
        }
        candidate.with_suffix('.validation.json').write_text(json.dumps(validation))
        (candidate.parent / 'xcode-build-report.json').write_text(json.dumps(report))
        return candidate, validation, report

    def test_complete_same_commit_artifact_is_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate, _, _ = self.fixture(folder)
            validation, composed, report = validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)
            self.assertEqual(validation, candidate.with_suffix('.validation.json'))
            self.assertEqual(composed, candidate.with_suffix('.composed.s'))
            self.assertEqual(report, candidate.parent / 'xcode-build-report.json')

    def test_modified_or_incomplete_artifacts_are_rejected(self):
        for suffix in ('.dylib', '.validation.json', '.composed.s', '.preextend', '.extension.bin'):
            with self.subTest(file=suffix), tempfile.TemporaryDirectory() as folder:
                candidate, _, _ = self.fixture(folder)
                candidate.with_suffix(suffix).unlink()
                with self.assertRaises(RuntimeError):
                    validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)
        for suffix in ('.dylib', '.composed.s', '.preextend', '.extension.bin'):
            with self.subTest(modified=suffix), tempfile.TemporaryDirectory() as folder:
                candidate, _, _ = self.fixture(folder)
                path = candidate.with_suffix(suffix)
                path.write_bytes(path.read_bytes() + b'modified')
                with self.assertRaises(RuntimeError):
                    validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)

    def test_foreign_or_failed_reports_are_rejected(self):
        mutations = {
            'commit': {'github_sha': 'b' * 40},
            'version': {'plugin_version': '1.76'},
            'toolchain': {'xcode': 'Xcode 26.2'},
            'sdk': {'sdk_version': '26.2'},
            'failed': {'passed': False},
            'not reproducible': {'two_builds_identical': False},
            'source': {'native_source_sha256': {}},
            'candidate': {'candidate_sha256': '0' * 64},
        }
        for name, mutation in mutations.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory() as folder:
                candidate, _, report = self.fixture(folder)
                report.update(mutation)
                (candidate.parent / 'xcode-build-report.json').write_text(json.dumps(report))
                with self.assertRaises(RuntimeError):
                    validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)
        with tempfile.TemporaryDirectory() as folder:
            candidate, validation, _ = self.fixture(folder)
            validation['native_unwind']['passed'] = False
            candidate.with_suffix('.validation.json').write_text(json.dumps(validation))
            with self.assertRaises(RuntimeError):
                validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)


class XcodeR2ArtifactTests(XcodeArtifactTests):
    VERSION = '1.78R2'

    def test_previous_release_metadata_cannot_be_renamed_to_r2(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate, validation, report = self.fixture(folder)
            validation['version'] = '1.78'
            report['plugin_version'] = '1.78'
            candidate.with_suffix('.validation.json').write_text(json.dumps(validation))
            (candidate.parent / 'xcode-build-report.json').write_text(json.dumps(report))
            with self.assertRaises(RuntimeError):
                validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)


class XcodeR3ArtifactTests(XcodeArtifactTests):
    VERSION = '1.78R3'

    def test_previous_candidate_metadata_cannot_be_renamed_to_r3(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate, validation, report = self.fixture(folder)
            validation['version'] = '1.78R2'
            report['plugin_version'] = '1.78R2'
            candidate.with_suffix('.validation.json').write_text(json.dumps(validation))
            (candidate.parent / 'xcode-build-report.json').write_text(json.dumps(report))
            with self.assertRaises(RuntimeError):
                validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)


class XcodeR4ArtifactTests(XcodeArtifactTests):
    VERSION = '1.78R4'

    def test_previous_candidate_metadata_cannot_be_renamed_to_r4(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate, validation, report = self.fixture(folder)
            validation['version'] = '1.78R3'
            report['plugin_version'] = '1.78R3'
            candidate.with_suffix('.validation.json').write_text(json.dumps(validation))
            (candidate.parent / 'xcode-build-report.json').write_text(json.dumps(report))
            with self.assertRaises(RuntimeError):
                validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)


class XcodeR5ArtifactTests(XcodeArtifactTests):
    VERSION = '1.78R5'

    def test_previous_candidate_metadata_cannot_be_renamed_to_r5(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate, validation, report = self.fixture(folder)
            validation['version'] = '1.78R4'
            report['plugin_version'] = '1.78R4'
            candidate.with_suffix('.validation.json').write_text(json.dumps(validation))
            (candidate.parent / 'xcode-build-report.json').write_text(json.dumps(report))
            with self.assertRaises(RuntimeError):
                validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)


class XcodeR15ArtifactTests(XcodeArtifactTests):
    VERSION = '1.78R15'

    def fixture(self, folder):
        candidate, validation, report = super().fixture(folder)
        self.write_toolchain_report(candidate, report, '27.2', '27.2')
        return candidate, validation, report

    @staticmethod
    def write_toolchain_report(candidate, report, xcode, sdk, target=None):
        report.update(xcode=f'Xcode {xcode}\nBuild version test',
                      sdk_version=sdk, sdk_typecheck_target=target or f'arm64-apple-ios{sdk}')
        (candidate.parent / 'xcode-build-report.json').write_text(json.dumps(report))

    def test_matching_27_3_and_patch_reported_27_2_are_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate, _, report = self.fixture(folder)
            for xcode, sdk in (('27.3 beta', '27.3'), ('27.2.0', '27.2'), ('27.2', '27.2.0')):
                with self.subTest(xcode=xcode, sdk=sdk):
                    self.write_toolchain_report(candidate, report, xcode, sdk)
                    validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)

    def test_crossed_toolchains_and_wrong_typecheck_target_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate, _, report = self.fixture(folder)
            for xcode, sdk, target in (('27.3', '27.2', None), ('27.2', '27.3', None),
                                       ('27.2', '27.2', 'arm64-apple-ios27.3')):
                with self.subTest(xcode=xcode, sdk=sdk, target=target), self.assertRaises(RuntimeError):
                    self.write_toolchain_report(candidate, report, xcode, sdk, target)
                    validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)

    def test_fallback_does_not_change_earlier_release_profiles(self):
        self.assertTrue(matches_apple_toolchain('Xcode 27.3', '27.3', '1.78R14'))
        self.assertFalse(matches_apple_toolchain('Xcode 27.2', '27.2', '1.78R14'))
        self.assertTrue(matches_apple_toolchain('Xcode 27.2', '27.2', '1.78R10'))
        self.assertFalse(matches_apple_toolchain('Xcode 27.3', '27.3', '1.78R10'))


class Xcode210FlexibleSDKTests(XcodeR15ArtifactTests):
    VERSION = '2.1.1'

    def test_foreign_or_failed_reports_are_rejected(self):
        mutations = {
            'commit': {'github_sha': 'b' * 40},
            'version': {'plugin_version': '1.76'},
            'toolchain': {'xcode': 'Xcode 16.4'},
            'sdk': {'sdk_version': '18.5'},
            'failed': {'passed': False},
            'not reproducible': {'two_builds_identical': False},
            'source': {'native_source_sha256': {}},
            'candidate': {'candidate_sha256': '0' * 64},
        }
        for name, mutation in mutations.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory() as folder:
                candidate, _, report = self.fixture(folder)
                report.update(mutation)
                (candidate.parent / 'xcode-build-report.json').write_text(json.dumps(report))
                with self.assertRaises(RuntimeError):
                    validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)

    def test_matching_27_3_and_patch_reported_27_2_are_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate, _, report = self.fixture(folder)
            for xcode, sdk in (
                ('26.0', '26.0'),
                ('26.2', '26.2'),
                ('26.4 Release Candidate', '26.4'),
                ('26.4.1', '26.2'),
                ('27.2', '27.2'),
                ('27.3 beta', '27.4'),
            ):
                with self.subTest(xcode=xcode, sdk=sdk):
                    self.write_toolchain_report(candidate, report, xcode, sdk)
                    validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)

    def test_crossed_toolchains_and_wrong_typecheck_target_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate, _, report = self.fixture(folder)
            for xcode, sdk, target in (
                ('16.4', '18.5', None),
                ('25.2', '26.0', None),
                ('26.2', '18.5', None),
                ('26.4', '26.4', 'arm64-apple-ios26.2'),
            ):
                with self.subTest(xcode=xcode, sdk=sdk, target=target), self.assertRaises(RuntimeError):
                    self.write_toolchain_report(candidate, report, xcode, sdk, target)
                    validated_xcode_bundle(candidate, self.VERSION, 'a' * 40)


if __name__ == '__main__':
    unittest.main()
