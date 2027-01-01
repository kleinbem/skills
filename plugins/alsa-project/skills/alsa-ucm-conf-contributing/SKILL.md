---
name: alsa-ucm-conf-contributing
description: Contributing to alsa-project/alsa-ucm-conf; covers UCM2 syntax, Qualcomm x1e80100 audio profiles, DMI matching, validation, and PR drafting.
disable-model-invocation: true
---

# alsa-project/alsa-ucm-conf Contribution Workflow

Layer 3 of 3: read `upstream-contributing` and `alsa-project-org` first (as files,
`~/.agents/skills/<name>/SKILL.md`). This skill holds only what is specific to `alsa-ucm-conf` and wins
where they differ.

Sources of truth: `README.md`, `ucm2/README.md`, `DCO.txt`, `.github/workflows/{validate.yml,pr-validation.yml,label-automation.yml}`,
recent PRs #862, #879, #914. As of 2027-01-01.

## 0. Hard rules that decide the agent's role

- **AI Policy:** Standard workflow. Agent drafts, Martin reviews and approves. No disclosure (not required).
  Contributors' AI trailers stay in the commits perexg lands: `Assisted-by:` (#889, #901, #956) and
  `Co-Authored-By: Claude ...` (#903, #977, f7e6eb5 on 2026-12-26).
- **Commits:** One logical machine/profile per commit: `ucm2: Qualcomm: x1e80100: add <Model> profile`.
  Sign-off (`Signed-off-by: Martin Kleinberger <martin.kleinberger@gmail.com>`) included; `pr-validation.yml`
  runs the org's `sob-validator` on every commit of the PR (`DCO.txt` in the repo root).
- **How PRs land:** perexg applies the commits by hand and the PR shows as closed (`alsa-project-org`; no GitHub
  merge here since 2026-01-08), often with a follow-up fix of his own. A PR can sit for weeks (#879:
  2026-10-13 to 12-21) or land the same day (#977, f7e6eb5, 2026-12-26). Every commit lands, so squash
  fixups yourself (#659).
- **PR Titles:** Clear imperative summary: `ucm2: Qualcomm: x1e80100: add Acer Aspire 16 AI, ASUS ProArt PZ13 and Surface Laptop 13 profiles`.

## 1. Before starting

- Check existing tree under `ucm2/Qualcomm/x1e80100/` for conflicting DMI matches or existing profiles.
- Verify DMI regex match strings against actual `/sys/class/dmi/id/` attributes, and keep them narrow: `Ideapad.*5.*`
  also matched the Slim 3 15Q8X10 and had to be narrowed (2d04998, #879).
- Our #909 (Acer Aspire 16 AI, ASUS ProArt PZ13, Surface Laptop 13) is open, sign-off check green, no review
  yet (2027-01-01). Its Aspire profile still has the old "HiFi quality Music." comment and all three
  DisplayPort/HDMI outputs on `MultiMedia1`; the ProArt profile has no DisplayPort (section 2).
  #976 (IdeaPad 5 2-in-1) and #978 (IdeaPad Slim 3), opened 2026-12-26 and 12-27, also change
  `x1e80100.conf`; #909 needs a rebase if one of them lands first.

## 2. Profile Structure for Qualcomm Snapdragon X Elite (x1e80100)

- Dispatcher: `ucm2/Qualcomm/x1e80100/x1e80100.conf`
  - Evaluates `If.<DeviceName>` using `RegexMatch` against `${var:DMI_info}`.
  - Includes top-level device config: `True.Include.<device>.File "/Qualcomm/x1e80100/<Device>.conf"`.
- Top-level device conf (`<Device>.conf`):
  - Defines SectionUseCase `HiFi` and includes `<Device>-HiFi.conf`.
  - Verb comment is plain `Comment "HiFi (default)"`, not "HiFi quality Music." (perexg changed every
    profile on 2026-11-30, e.g. f3f6d45 for `Dell-Xps-9345.conf`: sound servers consume UCM, so the comment
    doesn't describe direction or purpose).
  - HDMI/DisplayPort outputs are commented `HDMI / DisplayPort`, `HDMI` or `DisplayPort`, with an index when
    there are several (65cdcc4, 2026-12-08); the x1e80100 USB-C DisplayPort-Alt entries keep their text.
- HiFi conf (`<Device>-HiFi.conf`):
  - Defines `SectionVerb` (boot/shutdown sequence, mixer controls).
  - Defines `SectionDevice` for Speaker, Mic, Headset, DisplayPort. Srinivas-Kandagatla, who
    reviews the Qualcomm profiles, asks for missing DisplayPort and Headset devices (#879, #881) and wants
    each DisplayPort on its own `MultiMedia` frontend, so they play independently (#916, #928). Don't copy
    `T14s-HiFi.conf` there: it still routes headphones and every DisplayPort through `MultiMedia1`.
  - Give hardware volumes to the sound server with the volume and mixer-element values (`CaptureMixerElem`,
    `PlaybackVolume`) instead of setting fixed levels in an enable sequence (#862, #914).

## 3. Validation

- When introducing a new machine profile, collect `alsa-info.sh` output from the target hardware so
  the validation harness has the necessary hardware data to emulate the device.
- Validate local checkout files by setting `ALSA_CONFIG_UCM2` to point to the repository:
  ```bash
  ALSA_CONFIG_UCM2="$(pwd)/ucm2" alsaucm -c <card> reload
  ```
- Or run the repository syntax check workflow locally via `alsa-tests/python/ucm-validator2`.
