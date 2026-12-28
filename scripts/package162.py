#!/usr/bin/env python3
"""Package only the exact candidate that completed verify162.py successfully."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

from verify162 import source_manifest
from build_xcode27 import apple_toolchain_versions
from build_book_export import FAT_MAGICS, SUPPORTED_ARCHS, validated_bundle

ROOT = Path(__file__).resolve().parents[1]
VERSION = '1.6.2'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', choices=('1.6.2','1.6.3','1.6.4','1.6.5', '1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"), default=VERSION)
    parser.add_argument('--verification-dir', type=Path, required=True)
    parser.add_argument('--arch', choices=SUPPORTED_ARCHS,
                        help='Package a standalone single-architecture integrated build (arm64 or arm64e)')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--export-dir', type=Path)
    args = parser.parse_args()
    version=args.version
    arch = args.arch
    source = args.verification_dir.resolve()
    summary = json.loads((source / 'ci-summary.json').read_text())
    if summary.get('version') != version:
        raise SystemExit('Verification version does not match the requested package')
    if not summary.get('passed') or not summary.get('source_files_unchanged_during_verification'):
        raise SystemExit('Only a successful frozen-source verification may be packaged')
    manifest_bytes = (source / 'source-manifest.json').read_bytes()
    if hashlib.sha256(manifest_bytes).hexdigest() != summary['source_manifest_sha256']:
        raise SystemExit('Verification source manifest changed after verification')
    if source_manifest() != json.loads(manifest_bytes):
        raise SystemExit('Build/test sources changed after verification; verify the current tree again')
    core_binary_name = f'FanqieX-{version}.dylib'
    binary = (source / core_binary_name).read_bytes()
    digest = hashlib.sha256(binary).hexdigest()
    if digest != summary['candidate_sha256']:
        raise SystemExit('Candidate changed after verification')
    binary_name = f'FanqieX-{version}-{arch}.dylib' if arch else core_binary_name
    integrated_report = None
    integrated_report_path = None
    if version in ('1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
        if not args.export_dir:
            raise SystemExit('This release requires the matching integrated Xcode build')
        integrated_binary, integrated_report = validated_bundle(
            args.export_dir.resolve(), summary.get('git_head_at_start'), expected_core_sha256=digest,
            expected_version=version, arch=arch)
        integrated_report_path = integrated_binary.parent / 'book-export-build-report.json'
        binary_name = integrated_binary.name
        binary = integrated_binary.read_bytes()
        if bytes(binary[:4]) in FAT_MAGICS:
            raise SystemExit('Refusing fat binary; arm64 and arm64e packages must remain separate')
        if b'FQXSettingsMenu\0' not in binary:
            raise SystemExit('Refusing package without modern FQXSettingsMenu settings UI')
        package_digest = hashlib.sha256(binary).hexdigest()
        if package_digest != integrated_report['binary']['sha256']:
            raise SystemExit('Integrated candidate changed after validation')
    else:
        package_digest = digest
    default_output = (ROOT / 'dist' / version / arch) if arch else (ROOT / 'dist' / version)
    output = (args.output or default_output).resolve()
    report_dir = (ROOT / 'verification' / version / arch) if arch else (ROOT / 'verification' / version)
    for target in (output, report_dir):
        if target.exists() and any(target.iterdir()):
            raise SystemExit(f'Packaging requires an empty generated destination: {target}')
    for path in source.glob('*.json'):
        report = json.loads(path.read_text())
        if isinstance(report, dict) and report.get('candidate_sha256', digest) != digest:
            raise SystemExit(f'Report belongs to a different candidate: {path.name}')
    output.mkdir(parents=True, exist_ok=True)
    (output / binary_name).write_bytes(binary)
    readme = f'''FanqieX {version}

使用现有 IPA 注入和重签名流程替换旧插件；同一个宿主只加载一份 FanqieX。
请先移除原来以 FanqieAdBlock 命名的旧库，再注入本版本，避免新旧插件同时加载。
本文件是 ARM64 动态库，不能直接点击当作独立 iOS 应用安装。

修复范围：主底栏保留一层 Regular 玻璃底座，选中项改用语义灰色，
保留原有按钮文字与内容，并由系统控件处理原生选择和拖动。
书架顶部的看听读时长、编辑和筛选按钮在挂入页面前完成尺寸及胶囊形状配置。
阅读页顶部保持宿主原始图标与布局；保留去广告、原始选页路径、诊断入口
和最近一小时导出。插件文件名、内部安装标识和设置页统一为 FanqieX。

本包二进制已通过可复现构建、结构与签名检查及明确范围的 ARM64 离线回归。
构建器要求云端发布校验使用匹配的 Xcode 和 iOS SDK，支持版本为 {', '.join(apple_toolchain_versions(version))}。
对应提交的真实云端构建结果见 GitHub Actions，不能从本地报告推断它已经通过。
尚未在用户 iPhone 上验证最终合成、动态折射及 IPA 注入。
宿主链接的 SDK、系统设置与兼容模式仍可能影响系统控件表现。
本次修复未新增全局设计模式覆盖，沿用旧偏好键以保留已有用户设置。

SHA-256: {digest}
大小: {len(binary)} bytes

源码与下载：https://github.com/SOLHK/FanqieX/tree/test
构建记录：https://github.com/SOLHK/FanqieX/actions
设备观察点：docs/DEVICE_ACCEPTANCE_162.md
'''
    (output / 'README_zh-CN.txt').write_text(readme, encoding='utf-8')
    verification = {key: summary[key] for key in
                    ('version', 'passed', 'candidate_sha256', 'candidate_size', 'two_builds_identical',
                     'device_tested', 'source_manifest_sha256', 'source_file_count', 'steps')}
    for key in ('candidate_source', 'linux_candidate_sha256', 'xcode_validation_sha256',
                'xcode_build_report_sha256', 'xcode_composed_assembly_sha256',
                'xcode_version', 'xcode_sdk_version'):
        if key in summary:
            verification[key] = summary[key]
    verification['scope'] = summary['scope']
    if integrated_report:
        verification['architecture'] = arch or integrated_report.get('arch', 'arm64')
        verification['fat_binary'] = False
        verification['settings_ui'] = 'FQXSettingsMenu'
        verification['verified_core_sha256'] = digest
        verification['candidate_sha256'] = package_digest
        verification['candidate_size'] = len(binary)
        verification['integrated_build'] = integrated_report['combined_image']
        verification['export_real_foundation_tests'] = True
    (output / 'VERIFICATION.json').write_text(
        json.dumps(verification, ensure_ascii=False, indent=2) + '\n')
    if version=='1.6.4':
        readme=f'''FanqieX {version}

使用现有 IPA 注入和重签名流程替换旧插件，同一宿主只加载一份 FanqieX。
本文件是 ARM64 动态库。先移除旧库，再注入并重签名。

本版增加冷启动首页非标广告规则，继承开屏广告开关。
本次启动修复补齐原生诊断 Hook 的异常展开元数据，未知类型的接口标识直接放行。
启动事件没有附加数据时，保留 JSON null，并生成关联 ID，避免把空值当作字典读取。
加载过程写入应用沙盒 Documents/FanqieX/load-diagnostics.json；正常导出也包含 loadDiagnostics。
记录上次启动最后阶段、完成标记、插件/系统/宿主版本，文件限制为 32 KiB。
上次未完成不直接等于系统崩溃；dyld 拒绝加载时插件无法留下这份文件。
底栏左右留白结合 Safe Area 对称调整，继续使用现有 UIKit 玻璃和原生选择控件。
设置页提供增强诊断开关和 JSON 导出。评论、请求、模型及实际规则调用记录匿名关联标识。
诊断保留最近一小时，队列、保留记录、文件和导出容量均有上限，丢失与写入失败在导出中标记。

启动修复及验收见 docs/STARTUP_CRASH_1.6.4.md，其他覆盖范围见 docs/REPAIR_1.6.4.md。
本包的离线验证执行真实 ARM64 指令和明确的宿主边界模型。
京东素材是否消失、评论保护、玻璃材质、触控与 iOS 性能仍需真机验收。

SHA-256 {digest}
大小 {len(binary)} bytes
'''
    if version in ('1.6.5','1.6.6', '1.6.7', '1.7.1', '1.7.2', '1.7.3', '1.7.4', '1.74', '1.75', '1.76', '1.78', '1.78R2', '1.78R3', '1.78R4', '1.78R5', '1.78R6', '1.78R7', '1.78R8', '1.78R9', '1.78R10', '1.78R11', '1.78R12', '1.78R13', '1.78R14', '1.78R15', '1.78R16', '1.78R25', "1.78R26", "1.78R27", "1.78R28", "1.78R29", "1.78R30", "1.78R31", "1.78R32", "1.78R33", "1.78R34", "1.78R35", "1.78R36", "1.79R1", "1.79R2", "1.79R3", "1.79R4", "1.79R5", "1.8R1", "1.8R2", "1.8R3", "1.8R4", "1.8R5", "1.8R6", "1.8R7", "1.8R8", "1.8R9", "1.8R10", "1.8R11", "1.8R12", "1.8R13", "1.8R14", "1.8R15", "1.8R16", "1.8R17", "1.8R18", "1.8R19", "1.9.1beta1", "1.9.1beta2", "1.9.1beta3", "1.9.1beta4", "1.9.1beta5", "1.9.1beta6", "1.9.1beta7", "1.9.1beta8", "1.9.1beta9", "1.9.1beta10", "1.9.1beta11", "1.9.1beta12", "1.9.1beta13", "1.9.1beta14", "1.9.1beta15", "1.9.1beta16", "1.9.1beta17", "1.9.1beta18", "1.9.1beta19", "1.9.1beta20", "1.9.1beta21", "1.9.1beta22", "1.9.1beta23", "1.9.1beta24", "1.9.1beta25", "1.9.1beta26", "1.9.5beta1", "1.9.5beta2", "1.9.5beta3", "1.9.5beta4", "1.9.5beta5", "1.9.5beta6", "1.9.5beta7", "1.9.5beta8", "1.9.5beta9", "1.9.6beta1", "1.9.6beta2", "1.9.6beta3", "1.9.6beta4", "1.9.6beta5", "1.9.6beta6", "1.9.6beta7", "1.9.6beta8", "1.9.6beta9", "1.9.7beta1", "1.9.7beta2", "1.9.7beta3", "1.9.7beta4", "1.9.7beta5", "1.9.7beta6", "1.9.7beta7", "1.9.7beta8", "1.9.7beta9", "1.9.7beta10", "1.9.8beta", "1.9.8beta2", "2.0", "2.0.1beta1", "2.0.1beta2", "2.0.1beta3", "2.0.1beta4", "2.0.1beta5", "2.0.1beta6", "2.0.1beta7", "2.0.1beta8", "2.0.1beta9", "2.0.1", "2.02beta2", "2.0.3", "2.0.4", "2.0.5", "2.0.6", "2.0.7", "2.0.8", "2.0.9", "2.1.0", "2.1.1", "2.1.2", "2.1.3", "2.1.4", "2.1.5", "2.1.6", "2.1.7", "2.1.8", "2.1.9", "2.2.0"):
        readme=(ROOT/'docs'/f'REPAIR_{version}.md').read_text(encoding='utf-8')
        arch_label = arch or 'arm64'
        readme += f'\n目标架构: {arch_label}（独立单架构 Mach-O 动态库，未合并为 fat 二进制；内置新版 FQXSettingsMenu 设置 UI）'
        readme += f'\n交付文件: {binary_name}'
        readme += f'\n交付 SHA-256: {package_digest}\n大小: {len(binary)} bytes\n'
    (output / 'README_zh-CN.txt').write_text(readme, encoding='utf-8')
    zip_name = f'FanqieX-{version}-{arch}.zip' if arch else f'FanqieX-{version}.zip'
    with zipfile.ZipFile(output / zip_name, 'w', compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as archive:
        for name in (binary_name, 'README_zh-CN.txt', 'VERIFICATION.json'):
            info = zipfile.ZipInfo(name, (2026, 11, 8, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (output / name).read_bytes())
    with zipfile.ZipFile(output / zip_name) as archive:
        if archive.testzip() is not None or archive.read(binary_name) != binary:
            raise SystemExit('Archive does not contain the exact verified plugin bytes')
    zip_digest = hashlib.sha256((output / zip_name).read_bytes()).hexdigest()
    (output / 'SHA256SUMS.txt').write_text(
        f'{package_digest}  {binary_name}\n{zip_digest}  {zip_name}\n')
    report_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.glob('*.json')):
        shutil.copy2(path, report_dir / path.name)
    shutil.copy2(source / 'SHA256SUMS.txt', report_dir / 'SHA256SUMS.txt')
    shutil.copytree(source / 'logs', report_dir / 'logs', dirs_exist_ok=True)
    if integrated_report and integrated_report_path:
        shutil.copy2(integrated_report_path, report_dir)
        shutil.copy2(args.export_dir / 'book-export-smoke.json', report_dir)
    print(json.dumps({'version': version, 'architecture': arch or 'arm64',
                      'fat_binary': False, 'binary_name': binary_name,
                      'candidate_sha256': package_digest,
                      'zip_sha256': zip_digest, 'size_bytes': len(binary),
                      'steps': len(summary['steps']), 'device_tested': False}, indent=2))


if __name__ == '__main__':
    main()
