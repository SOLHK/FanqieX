# FanqieX 工程与发布规则

在 `FanqieX` 仓库中开发、构建、修改 CI 或发版时，必须严格遵守以下规则：

## 1. `test` 分支预发布与发布产物规则（兼容 `straa.cn`）
- **必须自动发布 GitHub Pre-release**：每次推送到 `test` 分支并通过构建校验后，`.github/workflows/verify.yml` 必须自动创建或更新对应的 GitHub Pre-release（Tag 为 `v<VERSION>-test`，Title 为 `FanqieX <VERSION> (test)`，带 `--prerelease`），不得仅停留在 GitHub Actions Artifact，避免发布页（`straa.cn`）回退抓取 `.zip` 或丢失版本号显示为 `test-<sha>`。
- **只附带直链 `.dylib` 插件**：GitHub Release / Pre-release 附件**只允许**包含两个独立单架构动态库与校验文件：
  - `FanqieX-<VERSION>-arm64.dylib`（自签 / 巨魔 / 无根）
  - `FanqieX-<VERSION>-arm64e.dylib`（arm64e / 隐根）
  - `SHA256SUMS.txt`
  - **严禁**把 `.zip` 压缩包、`source-checkout.zip` 或含历史基线（如 `baseline/FanqieAdBlock-*.dylib`）的归档作为发布产物上传。
- **内部构建证据命名必须带忽略关键词**：`.github/workflows/xcode27.yml` 等内部构建/诊断归档名称必须包含 `evidence`（如 `xcode27-evidence-${{ github.sha }}`）或 `verification` / `report` / `debug`，确保 `straa.cn` 的 `IGNORED_ARTIFACT_RE` 始终忽略它们，绝不会误把诊断压缩包当成插件下载包。
- **版本号与更新日志同步**：升级版本号时，同步更新 `VERSION`、`native/FanqieXReleaseNotes.h`、`.github/workflows/xcode27.yml`、`.github/workflows/verify.yml` 及相关构建/测试脚本中的版本号；Pre-release 说明自动从 `native/FanqieXReleaseNotes.h` 提取对应版本日志。

## 2. 双架构独立构建规则（严禁合二为一）
- 必须始终输出**两个独立的单架构薄二进制（thin Mach-O）**：
  - `FanqieX-<VERSION>-arm64.dylib`（`cpusubtype = 0x0`）
  - `FanqieX-<VERSION>-arm64e.dylib`（`cpusubtype = 0x80000002`，带 PAC fixup 与 ObjC IMP 桥接）
- **严禁使用 `lipo` 将 `arm64` 与 `arm64e` 合并为单个 fat 二进制**。
- 在 Xcode 27 工作流中不要对包含无 section 段（如 `__FQCOREDATA`）的产物执行 `xcrun dyld_info -fixups`（会触发 `Trace/BPT trap`）；使用 Mach-O 头与符号校验、`otool -hv`、`codesign --verify --strict` 与 `verify162.py` 校验。

## 3. 插件设置 UI 规则
- 所有构建产物（`arm64` 与 `arm64e`）必须内置并强制启用新版分组设置界面 `FQXSettingsMenu`，**严禁回退或允许切换回老版本设置 UI**。

## 4. 构建节奏与仓库卫生
- `test` 分支默认走快速构建验证（`verify162.py --fast`），仅在提交信息含 `[full-ci]`、手动触发 `full_verify` 或合入 `main` 时跑完整指令仿真审计。
- 每次修改原生代码或 CI 后必须跑完相关测试与实际构建验证，再汇报完成。
- 原始 IPA、截图、用户诊断日志及本地未跟踪的 `dist/*` 产物不得提交入库。
