# Store and Desktop release baseline

Evidence for [#278 (VF-01)](https://github.com/artemsemdev/VoxFlow/issues/278),
verified on 2026-12-04 on an Apple silicon Mac running macOS 27.0.1 (26A434).
Review: Codex compared the authorized install, App Store Connect and repository
release records. Account details, receipts and raw signing logs stay private.

## Release matrix

| Artifact | Edition and channel | Identity | Verification |
| --- | --- | --- | --- |
| Public download | Store, Germany Mac App Store | 2.1.1 (5), `dev.artemsem.voxflow.store`, macOS 15.0+, arm64 | [Apple storefront lookup](https://itunes.apple.com/lookup?id=6829487308&country=de&entity=macSoftware) reported 2.1.1 and macOS 15.0. The installed bundle reported build 5, contained a Store receipt and passed strict signature verification under Apple Mac OS Application Signing. |
| Build attached to the live version | Store, App Store Connect | 2.1.1 (5), `dev.artemsem.voxflow.store`, macOS 15.0+, arm64, SDK `26B118` | [Version 2.1.1](https://appstoreconnect.apple.com/apps/6829487308/distribution/macos/version/deliverable) was Ready for Distribution with [build 5](https://appstoreconnect.apple.com/apps/6829487308/testflight/macos/00496710-cc89-49e5-942a-823e8d249c0c/metadata) attached. Build status Validated, uploaded 2026-11-01 at 20:33 Berlin time. |
| Published Desktop | Desktop, GitHub Release | 2.1.2 (6), `dev.artemsem.voxflow`, macOS 15.0+, arm64 and x86_64 | [GitHub release and asset](https://github.com/artemsemdev/VoxFlow/releases/tag/v2.1.2) matched the published SHA-256 and the extracted bundle's Info.plist. Tag `v2.1.2` resolves to [`ad3028af`](https://github.com/artemsemdev/VoxFlow/commit/ad3028af02235a8552a4385b7ff7ee2d1f395cb2). |
| Local Desktop hotfix | Desktop, workstation installation | 2.1.2 (7), `dev.artemsem.voxflow`, macOS 15.0+, arm64 and x86_64 | The installed build passed strict verification under VoxFlow Dev signing. [PR #277](https://github.com/artemsemdev/VoxFlow/pull/277) targets `master`, is open and unmerged, and has no published build 7 in the checked GitHub release. |

## Store upload and symbol match

- The installed arm64 executable and the local Xcode archive-intermediate
  `VoxFlow.app.dSYM` both reported UUID `6707C26E-2B37-3B47-B7A9-70D0B3F21152`.
  The matching DWARF file was last modified at 20:30:46 Berlin time on 2026-11-01,
  the archive creation time recorded in the [upload handoff](https://github.com/artemsemdev/VoxFlow/blob/018cfe2a806be53ea08622003902543af6184646/docs/delivery/mac-app-store-2.1.1-build.5.md).
  The earlier local export `VoxFlow.pkg` contained a different executable UUID
  (`21F57A4B-94E4-3727-B54A-25CC139A2CD4`).
- The upload handoff reconstructs the source checkpoint as
  [`a205067dc2d6e55e87c91341ac62ca0b206304fe`](https://github.com/artemsemdev/VoxFlow/commit/a205067dc2d6e55e87c91341ac62ca0b206304fe).
  Its comparison with [the integrated release base](https://github.com/artemsemdev/VoxFlow/compare/a205067dc2d6e55e87c91341ac62ca0b206304fe...89eff7f177444fec887e15cdd6c0e1d6c9b4c6d4)
  contained four documentation files. The [pinned build specification](https://github.com/artemsemdev/VoxFlow/blob/a205067dc2d6e55e87c91341ac62ca0b206304fe/app-store.yml)
  defines scheme `VoxFlowStore`, Release, `APP_STORE`, 2.1.1 (5) and macOS 15.0.
  The installed bundle reports Xcode build `27B52` and SDK `26B118`, consistent
  with App Store Connect. The source mapping is based on the historical build record,
  release diff and matching archive-intermediate UUID.
- The complete `VoxFlow-upload.xcarchive` and exact uploaded package are
  **unavailable in the checked locations**. The pre-processing executable hash
  in the historical record remains unverified against the archived bytes.
  App Store Connect reported that the upload included no symbols. Release
  engineering can resolve the gap by recovering the original archive or package
  and checking its recorded SHA-256 and UUID. Keep the matching local dSYM
  available for crash symbolication in the meantime.

## Reproduce the comparisons

Use the real bundle selected from an authorized Store install and the local
archive-intermediate symbol file.

```bash
plutil -extract CFBundleVersion raw -o - "$store_app/Contents/Info.plist"
codesign --verify --strict --verbose=2 "$store_app"
dwarfdump --uuid "$store_app/Contents/MacOS/VoxFlow" "$archive_dsym"
git diff --name-status a205067dc2d6e55e87c91341ac62ca0b206304fe 89eff7f177444fec887e15cdd6c0e1d6c9b4c6d4
git rev-parse 'v2.1.2^{commit}'
```

The expected result is Store build 5 with a valid signature and identical arm64
UUIDs, four documentation-only changes in the source comparison and a separate
Desktop release commit. The matched public identity is the baseline for
[#279](https://github.com/artemsemdev/VoxFlow/issues/279). The original reporter's
build and prompt are still unknown. A successor candidate needs its own
measured archive, source, artifact and symbol identity before promotion.
