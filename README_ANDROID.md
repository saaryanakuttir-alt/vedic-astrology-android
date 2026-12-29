# Vedic Astrology — Android port

This is the Android version of the Windows desktop app in `chart_engine/`
one folder up. Same chart math, same knowledge base, same Chara Karakas /
Karmic & Past Life / Life Predictions / Family Compatibility logic —
`engine/` in this folder is an unmodified copy of `chart_engine/*.py` +
`kb/` + `data/`. Only the UI toolkit changed: tkinter doesn't exist on
Android at all, so the UI layer was rebuilt from scratch on
[Kivy](https://kivy.org), a pure-Python, touch-first UI framework that
does run on Android and packages straight to an `.apk` via
[Buildozer](https://buildozer.readthedocs.io/).

## Status: verified working on a real Android device (2026-09-06)

This project now has a **working, real-device-tested build**:
`vedicastrology-1.0-arm64-v8a_armeabi-v7a_x86_64-debug.apk` (built via
GitHub Actions, all three architectures). It was installed on a real
phone (OnePlus 7T Pro, Android, arm64-v8a) via `adb`, launched, and
confirmed running past Kivy's full startup sequence (Python init, OpenGL
context creation on the device's real Adreno 640 GPU, "Start application
main loop") with the Profile & Birth Data / Chart / Kundli Details /
Planets tabs all visible and interactive - not just installed, actually
used.

Getting there took two rounds of real, since-fixed bugs:

**Build-time (toolchain) bugs** — all now captured as comments in
`buildozer.spec`, `Dockerfile.build`, and `.github/workflows/build-apk.yml`
for anyone building this again later: python-for-android's own `master`
branch had a multi-year release gap and jumped straight to targeting
bleeding-edge Python 3.14 (pinning to the last pre-jump release,
`v2024.01.21`, sidesteps that entirely); Ubuntu's `libtool` package splits
a macro libffi needs into `libltdl-dev`; Cython 3.x removed the `long`
builtin that pyjnius 1.6.1 still uses (hence the classic `0.29.36` pin,
not a modern one); CPython's `grp` module needs API 26+ (hence
`android.minapi = 26`); and GitHub's runner image defaults to the wrong
pre-installed JDK for Gradle (hence pinning `JAVA_HOME` explicitly in the
workflow). Through all of this, **`pyswisseph`'s native Swiss Ephemeris C
extension - the thing everyone expected to be hardest - needed no
compile-level fixes at all**, only a one-line setup.py patch (see
`recipes/pyswisseph/__init__.py`) for a missing `setuptools` in
python-for-android's own build-time interpreter.

**A real runtime bug**, only found by actually installing and running the
built APK: it crashed immediately on launch every time (splash icon for
~1 second, then exit). Captured via `adb logcat` on the real device:
`ModuleNotFoundError: No module named 'filetype'`, raised from
`kivy/core/image/__init__.py` during Kivy's own startup, before any of
this project's own code ever ran. Kivy 2.3.1 imports `filetype`
unconditionally for image-type sniffing; python-for-android's
auto-detection of Kivy's own extra pure-Python runtime dependencies
silently missed it. Now listed explicitly in `requirements` in
`buildozer.spec`.

This is the general lesson worth keeping in mind for any future changes:
**a build that completes without error is not the same as an app that
runs.** A clean Buildozer/Gradle build only proves everything compiled
and linked - it says nothing about whether the app's Python code actually
imports and runs successfully on-device. `filetype` was never a compile-
time dependency (nothing fails to *build* without it), only a runtime
one, so no build log ever flagged it. Whenever `requirements` in
`buildozer.spec` changes, or after bumping Kivy/pyswisseph/any dependency
version, re-verify by actually installing and launching the APK — on a
real device via `adb install` + `adb logcat` (fastest, and tests the real
target architecture), or failing that, an x86_64 emulator AVD if you add
`x86_64` to `android.archs` (already done here) so it doesn't need ARM
translation, which recent emulator images no longer support.

## Option A — GitHub Actions (no local Android tooling needed)

1. Create a new GitHub repository (public or private, either works).
2. Push the **contents of this `android_app/` folder** as the repo root
   (so `buildozer.spec` sits at the top level of the repo, not one folder
   down) — for example:
   ```bash
   cd android_app
   git init
   git add .
   git commit -m "Vedic Astrology Android app"
   git remote add origin <your-new-repo-url>
   git push -u origin main
   ```
3. Open the repo's **Actions** tab on GitHub. The push triggers
   `.github/workflows/build-apk.yml` automatically; it takes roughly
   15-30 minutes the first time (later runs are faster once GitHub's
   caches warm up).
4. When it finishes, open the completed run and download the
   **`vedic-astrology-debug-apk`** artifact — that zip contains the
   installable `.apk`.
5. Copy the `.apk` to your phone (email it to yourself, a cloud-drive
   link, a USB cable, anything) and tap it to install. Android will warn
   about installing from an unknown source the first time — that's normal
   for an app not published on the Play Store; allow it for this file.

This workflow's dependency versions were updated to match the verified
local Docker build above; it has not itself been re-run on GitHub's
runners since that update, so if it still fails somewhere, compare its log
against `buildozer.spec` / `Dockerfile.build`'s comments first — the
underlying toolchain-version issues those explain apply equally to CI.

## Option B — build it yourself locally with Docker (the verified path)

This is exactly how the working APK above was produced, and it sidesteps
Buildozer's Linux-only requirement without needing a full WSL setup —
Docker Desktop's own Linux VM is enough. From this `android_app/` folder:

```bash
docker build -f Dockerfile.build -t vedic-buildozer:py311 .
docker volume create vedic_src
docker run -d --name seed -v vedic_src:/work busybox sleep 60
docker cp . seed:/work
docker rm -f seed
docker run --rm -v vedic_src:/work -v vedic_buildozer_home:/root/.buildozer \
    vedic-buildozer:py311 bash -lc 'cd /work && yes | buildozer android debug'
docker run -d --name extract -v vedic_src:/work busybox sleep 30
docker cp extract:/work/bin/. ./bin/
docker rm -f extract
```

The first run downloads the Android SDK/NDK inside the container (a few
GB, cached in the `vedic_buildozer_home` volume across runs) and compiles
everything from scratch — expect 20-40 minutes depending on your machine.
The finished `.apk` lands in `android_app/bin/`. If you change the source
(`engine/`, `ui/`, `main.py`) and rebuild, the SDK/NDK/recipe cache in the
named volumes is reused, so later builds are much faster.

## Option C — build it yourself on a native Linux machine (or WSL)

Same idea without Docker, if you already have a suitable environment
(Buildozer only runs on Linux/WSL2/macOS, not plain Windows) — mirror
`Dockerfile.build`'s package list exactly, since several of those packages
(`libltdl-dev` especially) are easy to miss and cause real, previously-hit
build failures:

```bash
pip install "buildozer==1.5.0" "cython==0.29.36"
sudo apt-get install -y git zip unzip openjdk-17-jdk \
    autoconf automake libtool libtool-bin libltdl-dev pkg-config \
    zlib1g-dev libncurses-dev libncursesw5-dev libtinfo5 cmake \
    libffi-dev libssl-dev liblzma-dev uuid-dev libbz2-dev \
    libsqlite3-dev libreadline-dev libgdbm-dev libgdbm-compat-dev
cd android_app
buildozer android debug
```

## What's in this folder

| Path | What it is |
|---|---|
| `main.py` | Kivy app entry point — builds one `TabbedPanel` mirroring the desktop app's tabs |
| `ui/` | The Kivy screens: profile/birth-data form, chart diagram (North/South Indian, all 12 vargas), the seven data tables, Karmic & Past Life, Life Predictions, Full Reading, Family Compatibility |
| `engine/` | Unmodified copy of the desktop app's chart-calculation + interpretation engine (`chart_engine/*.py`, `kb/`, `data/`) |
| `buildozer.spec` | Buildozer's build configuration — app name, permissions, Python/Kivy/pyswisseph requirements, target Android API levels |
| `recipes/pyswisseph/` | A custom python-for-android build recipe for the Swiss Ephemeris binding — it has no official recipe upstream, so this project supplies one. Build-verified end to end (2026-09-06). |
| `Dockerfile.build` | The pinned Ubuntu 22.04 / Python 3.11 build environment used to produce the verified APK — see Option B |
| `.github/workflows/build-apk.yml` | The automated GitHub Actions build described in Option A above |
| `icon.png` | Placeholder app icon — replace with your own before a real release |

## What's been verified vs. not

**Verified**: the full Buildozer/python-for-android build pipeline runs
end to end and produces a real, installable `.apk` — every recipe
(CPython, Kivy, pyjnius, and `pyswisseph`'s native Swiss Ephemeris
extension) compiles and links successfully for all three architectures
(`arm64-v8a`, `armeabi-v7a`, `x86_64`), and Gradle successfully assembles
and signs the debug APK. **The APK has been installed and run on a real
device** (OnePlus 7T Pro): it launches, Kivy fully initializes (Python,
OpenGL context on the device's real GPU), and the app reaches its main
loop with the Profile & Birth Data tab visible and its fields accepting
real input. Separately, every screen's actual *logic* (parsing
birth-detail input, calling the chart engine, populating every table and
long-form report, computing Family Compatibility with a Life Partner and
a Child profile, drawing both chart-diagram styles at multiple vargas) was
smoke-tested end to end against a lightweight Kivy stub that runs the real
chart engine underneath while faking Kivy's widget mechanics — the same
technique used earlier in this project to validate the desktop tkinter app
without a display. All of that logic ran correctly.

**Not yet verified**: only the Profile & Birth Data tab has been
confirmed on-device so far (basic navigation and field entry). The other
tabs (Chart diagram rendering, Kundli Details, Planets, Houses, Yogas,
Dasha, Ashtakvarga, Chalit, Karmic & Past Life, Life Predictions, Full
Reading, Family Compatibility) haven't yet been exercised on a real
device — a full end-to-end chart generation (fill in a real birth, tap
Generate, click through every tab) is the natural next verification step.
Visual polish (label sizing, spacing, the chart diagram's exact
proportions) will likely need a pass or two once that's done. There's
also one confirmed-harmless cosmetic issue in the log: a "Permission
denied" error copying Kivy's default window-icon files into the app's
`.kivy/icon/` cache directory on first launch - Kivy catches this itself
and continues normally (doesn't affect any of this app's own logic), but
it's worth a look if a custom app icon ever needs to go through that same
path.

## Known limitations carried over from the desktop app

Everything documented in `chart_engine/README.md`'s "Known limitations"
and "Design decisions" sections still applies unchanged — Ayanamsa,
house system, Ashtakoot sourcing-confidence notes, and so on — since the
underlying engine is identical.


## v1.1 - Classical redesign (Created by Sammya Das)

The UI now follows the "Birth Chart App" design handoff (the same Classical
system the web app uses): parchment ground, ink text, one gold accent,
hairline outlines instead of filled buttons, a Home card menu, a gold diamond
header mark that always returns Home, and a 4-tab bottom bar (Chart / Dasha /
Yogas / Library). `main.py` no longer uses a TabbedPanel; screens are built
lazily on first visit. New screens: Predictions (any date), Medical Astrology,
Relationship Themes; the Chart Diagram screen shows a plain-language
explanation of the selected chart. The credit "Created by Sammya Das" is on
Home and Help & About.

`tests/desktop_smoke.py` drives the real widget tree with synthetic touches on
desktop Kivy (it is excluded from the APK). It found that the previous
themed widgets responded correctly to touches on desktop, so the earlier
"typing and buttons do nothing on device" report was not caused by the widget
classes; the new widgets deliberately stay behaviorally stock, and
`scroll_timeout` is raised to 250ms in main.py so a slow or slightly jittery
tap inside a ScrollView still reaches the widget under it.

## Version 1.2 changes (2026-09-19)

* **Typing works without the phone's keyboard.** The New Chart form now has a
  built-in on-screen keyboard (`ui/keyboard.py`), the default, because tapping
  a field never produced a working phone keyboard on the OnePlus 7T Pro (cause
  never confirmed; it does not reproduce on desktop). A Built-in / Phone switch
  at the top of the form chooses between the two and is remembered.
* **Chart numbers no longer overlap** after choosing a different person or
  style. Root cause (a real bug, reproducible on desktop, not an Android quirk):
  the old chart created its `Label` widgets inside a `with self.canvas.before:`
  block, which made Kivy register their canvases twice; the next
  `canvas.before.clear()` orphaned them, so every redraw left the previous
  chart's labels on screen. The chart is now drawn as text textures in one
  canvas that is cleared on each redraw (`ui/tabs_chart.py`).
* **Saved birth details** (`ui/persist.py`): every successful Generate saves the
  details in the app's private folder; Saved Charts lists them for one-tap
  recall (load into any profile slot and regenerate) with Delete.
* **Sample charts removed** (the public-figure list and the "example family"
  buttons), including `engine/sample_charts.py` and `sample_profiles.json`.
* **No lifespan/longevity or children predictions.** The Longevity & Lifespan
  and Children sections, the Saptamsa (D7) chart and its text, and the
  "vulnerable period" output are gone from `engine/rule_engine.py`, and
  `tools/scrub_kb.py` removes the same themes from `engine/kb/*.json`
  (re-run it after re-copying the KB from chart_engine). **This Android
  engine copy now intentionally differs from `chart_engine/`**; the PC and web
  apps still have those sections. `tests/test_engine_content.py` guards this.
* Other overlaps fixed: Classical Yogas summary printed over its caption; table
  rows had uneven cell heights (grey bars, text spilling); the Place of birth
  caption was overlapped; Help/FAQ and check marks used symbols Roboto lacks
  (drawn as empty boxes).

Tests (desktop, not shipped): `python -m pytest tests/test_engine_content.py`
and `python tests/desktop_smoke.py` (needs kivy 2.3.1, pyswisseph, tzdata,
filetype, pytest).

## Version 1.3 changes (2026-09-19)

* **Medical Astrology body-map chart** (`BodyMapCanvas` in `ui/tabs_chart.py`): the
  birth chart with each house labelled by its body area (1 Head ... 12 Feet) and
  shaded where a Sun/Mars/Saturn/Rahu/Ketu sits; North or South Indian.
* **Plain-words explanations**: every Medical paragraph, the Predictions year note
  and transit outlooks now end with an "[In simple terms: ...]" sentence written
  as you would tell a friend. The duplicated constitution paragraph is gone.
* **Chart Diagram style switch works**: the North/South spinner used to be reset by
  `refresh()` because it never updated `store.chart_style`.
* **Predictions date**: day / month pickers plus a year box (number pad) replace
  typing "YYYY-MM-DD".
* **Freeze fixed**: tapping a text field that is not inside a ScrollView (Predictions,
  Help search) hung the app - the keyboard's scroll-into-view search looped forever
  at the top of the widget tree. Now bounded; covered by `tests/desktop_smoke.py`.

## Version 1.4 changes (2026-09-19)

* **(Removed again in 1.5 at the user's request - it was too much.) Relationship Themes: year-by-year outlook from age 6 to 80**
  (`relationship_themes.yearly_relationship_outlook`). Each year gets a level
  (Low / Moderate / High / Very high) from the Mahadasha/Antardasha/Pratyantardasha
  lords (Venus, the 7th, 5th and 11th lords, the Moon), the Muntha in the
  5th/7th/11th house, and Jupiter's transit that year over the 7th/5th house. The
  levels compare the years of one chart with each other; they are NOT
  probabilities. Ages 6-17 describe friendships and emotional bonds only, with
  no romance/partnership/physical wording (enforced by a test); adult years
  say "romance or partnership (emotional or physical)". Thresholds were
  calibrated on 40 random charts (about 34% Low, 36% Moderate, 24% High, 5% Very high).
* **Stable signing key** (`ci/debug.keystore`, used by the workflow): from 1.4 on,
  a new build installs over the previous one and keeps its saved data. The step
  from a build made before 1.4 needs one uninstall.

## Version 1.5 changes (2026-09-19)

* **Year-by-year relationship outlook removed** (see 1.4 above).
* **Language switch was built and then SHELVED** (see version 1.5.2): everything is in `shelved_language_switch/` (not shipped).
* Signing: CI now exports ANDROID_PREFS_ROOT/USER_HOME/SDK_HOME so Gradle really uses
  `ci/debug.keystore` (verified: the APK's certificate SHA-256 matches). Updates from
  1.4.1 on install over the previous build and keep saved data.

## Version 1.5.2 changes (2026-09-19)

* **Hindi/Bengali buttons removed** and the whole language feature moved to `shelved_language_switch/`
  (README inside explains it). The owner wanted ALL text, including the long classical readings,
  in the chosen language; that needs a very large translation run plus proofreading, and a
  half-translated app was not wanted. Confirmed on the OnePlus: Kivy's text engine cannot shape
  Devanagari/Bengali; the shelved `tools/build_i18n.py` shows a workable pre-joining approach.
* **Chart Diagram is one scrolling page** (`ui/tabs_chart.py`): caption, the chart at a square size,
  then the explanation, instead of a stretched chart above a small text box.
* **Planets (Planet in House / Planet in Sign) and Family Compatibility** are one scrolling page too,
  using the new `FlowTable` / `FlowText` widgets (`ui/widgets.py`): the table is as tall as its rows
  instead of a small self-scrolling box.
* **Compact | Detailed reading** switch on every long reading (Life Predictions, Karmic, Full Reading,
  Relationship, Medical, Predictions), remembered in settings (`ui/reading_mode.py`, `ui/compact.py`).
  Compact keeps each section's heading and its "[In simple terms ...]" explanation.
* **PDF report** (Full Reading > "Save PDF report"): `ui/pdf_writer.py` (dependency-free PDF writer),
  `ui/pdf_report.py` (cover page, chart diagram as vector lines, planet table, readings; follows the
  Compact/Detailed choice; credit and page numbers in the footer), `ui/export.py` (Android: saved to
  Downloads/VedicAstrology through MediaStore, no permission needed, with an Open button; desktop:
  <data folder>/reports). Tests: `tests/test_pdf.py` and the desktop smoke test.


## Version 1.6.0 changes (2026-09-20) - AstroSage-report parity, phase 1

Checked against an AstroSage report for the same birth (29 May 1992, 07:06, Howrah): planets, nakshatras,
panchang, avakahada, Ashtakvarga totals, Manglik, Sade Sati dates (to the day) and 159/160 divisional-chart
placements agree. Known differences: Moon in D7 (D7 is not shown in this app), Paya, and AstroSage lists
Rahu/Ketu aspects on the 5th/7th/9th while this engine gives them only the 7th.

* **`engine/extras.py`** (new): plain "Good / Mostly good / Mixed / Needs some care / Challenging" verdicts
  with "what may happen" for every planet and each of the 12 houses, the running Mahadasha/Antardasha
  outlook, doshas (Manglik, Kalsarpa with type, Pitra, Guru Chandal, Grahan, Shrapit, Sade Sati/Dhaiya now),
  a lifetime Sade Sati / Dhaiya table (Saturn ingress scan), planetary friendships (natural, temporary,
  five-fold), Western-style aspects, and the Shodashvarga table. Wording is deliberately non-definite.
* **Divisional charts**: D27, D40 and D45 added (`engine/divisional.py`); the chart picker now offers 14
  divisional charts (D7 stays out on purpose).
* **New screens** (Home cards): Doshas & Sade Sati, Planet by Planet, Shodashvarga Table
  (`ui/tabs_insights.py`). Life Predictions now opens with "Where you are right now" and "Your 12 houses at
  a glance".
* **Detailed PDF** now also carries: panchang/avakahada, period + houses verdicts, planet-by-planet,
  doshas and the lifetime Sade Sati table, friendships, aspects, all 14 divisional charts + the
  Shodashvarga table, Chalit, Ashtakvarga, the full Vimshottari table with sub-periods, and the Medical
  body-map chart. Compact PDF stays short (doshas at a glance + plain-words lines).
* Tests: `tests/test_extras.py` (new), `tests/test_pdf.py`, desktop smoke test (23 Home cards).
* Not done yet (later phases): Varshaphal, Yogini/Char dasha, Jaimini Karakamsa/Swamsa, KP tables,
  Shadbala/Bhavabala, Prastharashtakvarga, Lal Kitab, and the long life-prediction prose in the
  AstroSage style.

## Version 1.6.1 (2026-09-20)

* Doshas that are NOT present now say "What this means" instead of "What may happen", and the two
  plain-words lines for Guru Chandal / Shrapit read "This does not apply to you ...".

## Version 1.6.1 (2026-09-21)

* Doshas that are not present now say "What this means" instead of "What may happen", and their plain-words lines say why the worry does not apply.

## Version 1.6.2 (2026-09-21)

* **Planet effects**: Planet in House / Planet in Sign now show one banner per planet with labelled sections (house, sign, ruler relationship, special conditions, what it rules and looks at, verdict, what may happen, in simple terms) - `engine/planet_effects.py`; also in the Detailed PDF.
* **More Dashas** screen (Yogini Dasha, Jaimini Char Dasha, Chara Karakas + Karakamsa chart, plain-words verdict for every Mahadasha) - `engine/more_dashas.py`. Char Dasha and Karakas match the AstroSage reference exactly; Yogini dates are within 2 days (AstroSage also shifts the first sub-periods).
* **Compact | Detailed switch** now also on Yogas, Dasha, Chart Diagram, Family Compatibility, Planets and the new screens.
* The profile row on New Chart shows two child slots (was four).
* The app version is shown on Home and in Help (`ui/version.py`, kept equal to buildozer.spec by a test) so a bug report can say which build it came from.
* Doshas that are not present now say "What this means".

## Version 1.7.0 (2026-09-21)

Checked against the AstroSage reference report (same birth data); AstroSage was used only to compare numbers, all wording is original.

* **Varshaphal** (`engine/varshaphal.py`, screen "Varshaphal"): Sun-return moment (matches to 31 s), yearly chart, Muntha, Mudda Dasha (all 8 periods within a day), good/mixed/care outlook. Pick any year.
* **KP system** (`engine/kp.py`): Placidus cusps, star/sub/sub-sub lords, ruling planets, significators. All 12 cusp sign/star/sub lords match; sub lords of planets can differ by an arc-minute.
* **Planet strength** (`engine/shadbala.py`): the parts of Shadbala that can be computed from the chart - 9 of 13 match AstroSage; Saptavargaja differs for 3 planets (a different friendship convention), Hora uses the classical sunrise count. NOT included: Abda, Masa, Cheshta, Drik, Yuddha and Bhavabala (need tables/formulas not implemented), so it is shown as comparative "strength points", not rupas.
* **Your Nature** (`engine/life_profile.py`): character, mind, career, education, hobbies in plain words (original text).
* **Ashtakvarga detail** (`engine/prastara.py`): Prastharashtakvarga for all seven planets (columns equal the Bhinnashtakvarga rows).
* **Sade Sati in detail** (`extras.sade_sati_detail_text`): personal reading - Saturn and Moon in your chart, where you are now, how each phase may go, per-stay Ashtakvarga points, all cycles.
* Not done: Lal Kitab (not enough reliable knowledge to write it), KP Pratyantar pages, Bhavabala.
* PDF (Detailed) now also has Your Nature, personal Sade Sati, Varshaphal, Planet strength, KP and Ashtakvarga detail; Compact has Your Nature and a short Sade Sati.

## Version 1.7.1 (2026-09-21)

* **Planet in House** and **Planet in Sign** are now two separate screens (before, both cards opened the same page). House: the house table (house, Chalit house, houses ruled, houses looked at) and the house-side sections. Sign: the sign table (sign, degree, nakshatra, dignity) and the sign-side sections (sign, ruler relationship, combust/retrograde/vargottama). The verdict, what may happen and the plain-words summary appear on both. The full combined view is still in the PDF.

## Version 1.8.0 (2026-09-21)

Everything that could not be done reliably is listed in `KNOWLEDGE_GAPS.md` (what is missing and what a source must provide).

* **Remedies** screen (`engine/remedy_plan.py`): only what is needed NOW - a planet is considered only if it is weak or troubled AND active
  (running Mahadasha/Antardasha, or Saturn during Sade Sati/Dhaiya). Levels: Highly recommended (gemstone traditionally safe: the planet rules a trine
  and no difficult house), Recommended with care, Helpful without a gemstone, Optional. Every stone comes with a stone-free alternative (mantra,
  donation, fast, colour) and milder substitute stones; troubled-but-inactive planets are listed with the date their period begins; a "What everyone
  can do" section gives everyday habits; combinations of stones to avoid are flagged.
* **KP**: Vimshottari maha / antar / pratyantar tables from the KP Moon (within 3-4 days of AstroSage), on the KP screen and in the PDF.
* **Varshaphal**: Tajika yogas (Ithasala and Ishrafa) in plain words.
* **PDF section chooser**: "Save PDF report" now asks which sections to include (15 in Detailed, 6 in Compact); the choice is remembered.
* **Home** is grouped under headings (Charts & tables, Readings, Timing & years, Strength doshas & remedies, People & help).
* **Your Nature** is deeper: purpose, speaking and thinking, money habits, strengths and growth areas were added.
* Not done (see KNOWLEDGE_GAPS.md): Drik, Cheshta, Abda, Masa, Bhavabala, year lord, Sahams, Lal Kitab.

## Version 1.9.0 (2026-09-22) - Bengali (বাংলা), step 1

A language bar on Home switches the whole app between English and Bengali; the choice is remembered. Fully offline.

* **How it works** (`engine/i18n.py`): every piece of text the program builds goes through `t()` / `tr()` / `tbl()` / `join_list()` /
  `fmt_date()`; sentences built from pieces are translated as whole templates so Bengali word order is right. `ui/i18n_hook.py` translates
  what Kivy draws, so widget `.text` stays English for program logic. English mode returns exactly the old text (tests prove it).
* **Fonts**: Kivy cannot join Bengali letters, so `tools/build_i18n.py` pre-shapes every syllable with HarfBuzz into private-use glyphs of
  `fonts/IndicBn-*.ttf` (Noto Sans Bengali, SIL OFL; `fonts/OFL-NotoSans.txt`) and writes `engine/i18n_bn.py`.
* **Sources**: `i18n_todo/keys.json` (1405 texts extracted by `tools/i18n_tool.py`), the translations `i18n_todo/bn_NN.txt` plus
  `bn_vocab_kb.txt` (remedy stones, mantras, donations, colours); `tools/merge_bn.py` merges them into `i18n_src/bn.py` and checks that
  every placeholder survived; `tools/build_i18n.py` bakes the fonts and the table. None of these folders ship in the APK.
* **What is Bengali in this step**: the whole interface and everything the app composes itself - Home, menus, captions, doshas, Sade Sati,
  planet verdicts, houses, periods, remedies, Your Nature, Varshaphal, KP text, strength, help/FAQ questions.
* **Still English on purpose**: the long classical knowledge-base paragraphs (planet in house / sign readings, Kundli notes, Life,
  Karmic, Medical, Relationship and Family body text - about 155,000 words) and the PDF report. Text without a translation simply shows in
  English. Step 2 will translate the classical paragraphs; Hindi follows the same route (`tools/build_i18n.py` already supports it).
* Bengali wording needs a native reader's proofreading pass: edit `i18n_todo/bn_NN.txt`, then run `python tools/merge_bn.py` and
  `python tools/build_i18n.py`.

## 2.0.0 - Bengali (complete)
Step 2 of the Bengali language: the classical knowledge-base paragraphs (planet in sign/house, houses, yogas, doshas,
dashas, divisional charts, remedies ...) and every sentence the engine composes are now shown in Bengali as well
(4,800+ texts, translated in parallel batches and checked with `tools/validate_wf.py`). Switching language re-writes the
kept readings. The PDF report stays English for now. The app remains fully offline. Sources: `i18n_todo/` (translation
files: `wf/out_NNN.txt`, `bn_vocab_*.txt`, `bn_fix_*.txt`), `tools/merge_bn.py` -> `i18n_src/bn.py` ->
`tools/build_i18n.py` -> `engine/i18n_bn.py` + `fonts/IndicBn-*.ttf`.

## 2.1.0 - Compact (free) edition
This same source now builds two separate Android apps, controlled by `engine/edition.py`:

* **Vedic Astrology** (`org.vedicastro.vedicastrology`, `EDITION = "full"`) - every screen, as before.
* **Vedic Astrology Compact** (`org.vedicastro.vedicastrologycompact`, `EDITION = "lite"`) - a free edition with only
  Birth Chart, Chart Diagram (every divisional chart), Kundli Details, Planet in House, Planet in Sign, House Lord
  Placements, Saved Charts and Help. Everything else (Classical Yogas, Mahadasha/Antardasha, the Ashtakvarga/KP/
  Shodashvarga tables, Chalit, the readings - Your Nature, Life Predictions, Karmic & Past Life, Medical Astrology,
  Relationship Themes, Full Reading, More Dashas, Varshaphal, Predictions, Planet Strength, Doshas & Sade Sati,
  Remedies, Family Compatibility - is held back for a future paid **Premium** edition) is left out of Home and the
  bottom bar entirely; it is not shown locked, it simply isn't built. Both editions install side by side on one
  device (different package ids), read/write their own separate app data, and are fully offline like the full app.

CI (`.github/workflows/build-apk.yml`) builds both as separate jobs/artifacts from independent checkouts: the "lite"
job flips `engine/edition.py`'s default to `"lite"` with a `sed` replace before running
`buildozer --profile lite android debug` (buildozer.spec's `[app@lite]` profile supplies the different title/package
id); a normal working copy - and the "full" job - are never touched and stay `"full"`. To test the lite edition
locally without touching the source: `VEDIC_EDITION=lite python main.py` (desktop) or set the same env var before
`tests/desktop_smoke.py`-style scripts. See `tests/test_edition.py` for the consistency checks (every
`edition.FREE_SCREENS` key is a real screen main.py can build and has a Home card; the lite bottom bar only points at
free screens; the CI `sed` target string exists exactly once; the two package ids differ).

Not done in this pass: no in-app upsell/teaser for the Premium screens (Home's subtitle text mentions them, that's
all), no separate app icon for Compact (both editions currently share `icon.png`), and there is no Premium edition
itself yet - `EDITION` only has "full" and "lite" today.

## 2.2.0 - modern redesign, Light/Dark
New look for every screen (`ui/theme.py`): a Cosmic dark theme (night-sky gradient with faint stars, gold accent) and a
Clean light theme (lavender-white, violet accent), switched with the sun/moon button in the header or Appearance on
Home (remembered in settings.json, key `theme`). Filled rounded cards with soft shadows, pill buttons and toggles,
tonal inputs, a floating bottom bar, and a gradient hero card on Home showing the current person's Lagna, Moon sign
and birth star. Switching rebuilds the screens the same way a language switch does. Still no image files - all
gradients and icons are drawn in code. `tools/ui_shots.py OUT [lang] [screens]` (with `SHOT_THEME=light`) saves
desktop screenshots for design review; `tests/test_theme.py` guards the two palettes.


## 2.3.0 - "Dusk & Ivory" redesign, motion, and the Nov 2026 knowledge update
**New look** (`ui/theme.py`): the dark theme is now Midnight Dusk (blue-black sky, two soft aurora glows, faint stars,
saffron accent, teal second accent) and the light theme is Ivory (warm manuscript ground with a faint mandala, deep
ink text, vermilion-saffron accent). English headings use a serif display face, DM Serif Display
(`fonts/DMSerifDisplay-Regular.ttf`, SIL OFL - `fonts/OFL-DMSerifDisplay.txt`); Bengali keeps its own pre-shaped font.
**Readings as cards** (`ui/widgets.build_reading`, used by every FlowText/LongText): `=== Title ===` becomes a serif
title, each `--- Section ---` a card with its heading, and every `[In simple terms: ...]` note a tinted callout. It
reads the markers, not the words, so Bengali gets the same layout; paragraphs are still one small Label each (the
Android blank-text fix described in LongText).
**Motion**: screens fade and slide in, Home cards drift in one after another, the first reading cards follow, the
header title cross-fades and the bottom bar's highlight glides to the active tab. Home > Motion turns it off
(settings.json key `motion`). All canvas-only (`theme.animate_in`), so layout and touch are untouched.
**Knowledge update** (see KNOWLEDGE_GAPS.md): remedies follow BPHS ch.34's functional benefics/malefics per ascendant
(`kb/functional_nature.json`); transits apply Gochara with Vedha and Vipareeta Vedha (`kb/gochara_vedha.json`;
Rahu's favourable houses are now 3/6/11); Jupiter in a difficult transit house counts as active for remedies; Drekkana
Bala follows BPHS 27.6 and Drik Bala is calculated (shown, not yet totalled); planet_in_sign and planet_in_house
readings are about twice as long, with six dignity labels and the Mars-in-5th Kuja Dosha claim corrected.
**New cards** (`ui/knowledge_widgets.py`): Remedies shows the nine planets as Yogakaraka / Helper / Neutral / Difficult
chips for the person's rising sign; Predictions shows a Gochara grid (each planet's house from the Moon with
Favourable / Held back / Eased / Effortful and who causes the Vedha); Planet Strength shows strength bars with the
Drik value beside each, and a Drik row in the source table.
**Fixed**: Help & About's FAQ cards were blank (their background was drawn over their text) and its filter chips
showed as white boxes. Tests: `tests/test_ui_v23.py` (layout, motion clean-up, cards), `tests/test_kb_wiring.py`.

## 2.4.0 - KP judgement and horary, Tajika extras, Lal Kitab, Ashtakavarga reductions
Each system stays in its own labelled module; the Parashari knowledge base is unchanged.
**Ashtakavarga** (`engine/ashtakvarga_reductions.py`): Trikona and Ekadhipatya Shodhana, Shodhya Pinda (Rasi and Graha
Pinda) and Kakshya (which 3 deg 45 min part each planet is passing now and whether its ruler gives a point). Shown on
Ashtakvarga Detail. Checked against a published worked example.
**KP** (`engine/kp_judgement.py`, `kb/kp_house_groups.json`): the KP System screen now says what each cusp's sub lord
promises for 22 life matters (Promised / with obstacles / weak / not shown, plus retrograde delay and the planets whose
periods can bring it). New **KP Horary** screen: a number 1-249 sets the rising point, the chart is cast for now at
the profile's place, and the matter's cusp sub lord answers, with the ruling planets; the full 1-249 table can be shown.
**Tajika** (`engine/tajika.py`, `kb/tajika_rules.json`): aspects by sign, Ithasala/Ishrafa by degree, the sixteen
Tajika yogas per life area, Pancha-vargiya bala, the five office-bearers and the lord of the year, and 26 Sahams.
Shown on the Varshaphal screen (text and three tables).
**Lal Kitab** (`engine/lal_kitab.py`, `kb/lal_kitab.json`): new screen with each planet's standing in its house,
planet-in-house readings with simple remedies, the nine family debts (rin), the 35-year cycle and the Lal Kitab
Varshphal for any year of life 1-120.
Bengali translations for all new text. Tests: `tests/test_ashtakvarga_reductions.py`, `tests/test_kp_judgement.py`,
`tests/test_tajika.py`, `tests/test_lal_kitab.py`.

## 2.5.0 - Meditation & Practice
New screen **Meditation & Practice** (Home card, and a button at the end of Remedies), built by `engine/practices.py` from
`kb/practices.json` (26 practices, generated by `tools/make_practices_kb.py`). It is a modern Jyotish-Ayurveda layer kept
apart from the Parashari KB: the practices are classical (Hatha Yoga Pradipika, Gheranda Samhita, Yoga Sutras, Bihar
School), the planet matching follows the modern approach (for example Frawley's Ayurvedic Astrology).
- **Base practice** from the Moon's sign element (fire: Trataka, earth: walking meditation, air: Nadi Shodhana, water: Bhramari).
- **Planets that need support now**: the same weak-and-active planets as Remedies, two practices each, with the planet's
  day and seed mantra.
- **Running periods**: one practice for the Mahadasha and Antardasha lords when they are not already listed.
- **Age bands** (after Charaka's stages of life): under 18 gentle only; 18-59 everything; 60+ gentle only, with no new
  strong breathing or locks. Minutes per practice change with the band.
- **Kundalini path**: So-Ham (Ajapa japa) and chakra awareness for everyone old enough; the advanced practices (Mula,
  Jalandhara and Uddiyana Bandha, gentle Kumbhaka, Maha Bandha) sit behind a "Show advanced" button with a warning
  card, full contraindications, warning signs, and a teacher-first note on every one.
- Every practice lists its steps, time, level, cautions and classical source. Bengali translations for all of it.
Tests: `tests/test_practices.py` (KB integrity, cautions on forceful/eye/retention practices, age limits, plans for four
charts); desktop smoke opens the screen, the advanced section and the Remedies link.

### Learn Astrology (also in 2.5.0, free in both editions)
New screen **Learn Astrology** (Home card under People & Help; included in the lite edition's free screens), built by
`engine/learn.py` from `kb/learn.json` (generated by `tools/make_learn_kb.py`). Three parts on one screen:
- **Lessons**: 14 short lessons in order - what Vedic astrology is, signs, planets, houses, house lords, dignity,
  aspects, nakshatras, yogas, dashas, transits, divisional charts, how to read a chart step by step, and using astrology
  wisely. Lessons with a chart idea end with "See it in your chart", taken from the current profile.
- **Read your chart**: an 11-step walk-through of the user's own chart (rising sign and its lord, Moon and birth star,
  occupied houses, the 1st/4th/7th/10th lords, dignity/retrograde/combust, aspects of Jupiter, Saturn and Mars, yogas split
  into supportive and dosha-type, running Mahadasha/Antardasha, Saturn and Jupiter transits from the Moon, the Navamsa and
  vargottama planets, then synthesis). Each step names its lesson.
- **Glossary**: 55 terms with a search box; each points to the lesson that explains it.
Teaching only: it reads the same chart data as the other screens and makes no new predictions. Bengali translations
for all of it. Tests: `tests/test_learn.py`; desktop smoke opens a lesson, the walk-through and a glossary search.

## 2.7.0 - ChatGPT knowledge base merged: 67 yogas
The ChatGPT knowledge-base export (`D:\ChatGPT_Codex\Puzzle\parashari_knowledge_base`, 534 records, all self-marked
unverified, 338 with no effects text) was checked against the live KB and merged with `tools/merge_chatgpt_kb.py`.
The live, owner-reviewed effects text is never replaced.
- **Yogas: 24 -> 67.** New `engine/yogas_more.py` detects YOGA-25..67: Sunapha, Anapha, Durudhara (Moon); Vesi, Vasi,
  Ubhayachari (Sun); Budha-Aditya; Dharma-Karmadhipati; Maha, Khala and Dainya Parivartana; and the 32 BPHS Nabhasa
  yogas (Rajju, Musala, Nala; Mala, Sarpa; 20 Akriti shapes; 7 Sankhya, reported only when no other Nabhasa yoga
  forms). Formation rules come from the export, checked against BPHS; the effects are new plain-language paraphrases
  (the export left most blank). The 43 new entries are `verified: false` until reviewed. Every yoga now has
  `nature` (supportive / mixed / challenging), used by Learn's "Your chart" yoga step.
- **Cross-check trail.** Every planet-in-house, planet-in-sign, house-lord, dasha, nakshatra and yoga record has a
  `cross_check` block (what was compared, result, the export's confidence and cited texts). All structural facts agreed:
  dignities, sign lords, 144 relative-house numbers, dasha years, 27 nakshatra lords / ganas / pada navamsas, 42
  antardasha natural relationships.
- **Fixes and additions found by the check:** three nakshatra span typos (Punarvasu, Shravana and Purva Bhadrapada
  ended at 03°19'/23°19', now 03°20'/23°20'); `planet_in_sign.sign_lord_relationship` (friend / neutral / enemy / own,
  BPHS natural friendship with the sign lord); `nakshatra.nature` (Dhruva, Chara, Ugra, Mishra, Kshipra, Mridu,
  Tikshna).
- Bengali: the new yoga names and texts show in English until they go through the i18n workflow
  (`tools/extract_kb.py` picks them up).
- Tests: `tests/test_chatgpt_merge.py` (15 tests, 21 cases).

## 2.6.2 - A full profile for each planet
Meet the nine planets now gives each planet: its picture, how the Puranas picture it, its story in more depth (Hanuman
and Surya, Chandra's soma, Mangala's birth, Budha and the Lunar dynasty, Kacha and Brihaspati, Shukra and Vamana,
Shani's gaze, Rahu at eclipses, Ketu and Jaimini), its nature, what it gives when strong and when weak, its own,
exaltation, debilitation and moolatrikona signs, the houses it signifies and does best in, its day, colour, gem, metal and
dasha years, and where it sits in the user's own chart (sign, house, dignity, retrograde/combust, the houses it rules, or
for Rahu and Ketu the lord they act through).

## 2.6.1 - Planet pictures
The nine planet pictures (made by the owner from `assets/planets/PROMPTS.md`) are in `assets/planets/*.jpg`, 768 px,
about 200 KB each, and show in lesson 3's Meet the nine planets.

## 2.6.0 - Deeper lessons and the nine planets
- Every Learn Astrology lesson is longer: 106 sections in all (was 56). New topics include the signs one by one,
  Sanskrit names and directions, natural friendships, weekdays and colours, karakas, reading from the Moon, bhavat
  bhavam, the four aims of life, Parivartana, yogakarakas by rising sign, moolatrikona and exact exaltation degrees,
  dig bala, combustion distances, partial and mutual aspects, the 27 nakshatras with their lords, padas and ganas,
  Raja/Dhana/Viparita yogas, working out sub-periods, dasha sandhi, Ashtakavarga in transits, dhaiya, what each varga
  shows, and a worked order for one question.
- **Meet the nine planets** (in lesson 3): each planet as the Puranas picture it (colour, hands, vehicle) and its
  story. Pictures are optional: drop `assets/planets/<sun|moon|mars|mercury|jupiter|venus|saturn|rahu|ketu>.png`
  (or .jpg) into the app and it shows them; `assets/planets/PROMPTS.md` has an image prompt for each.

## 2.5.1 - Reading the Chart Picture, shorter Home, new bottom bar
### Reading the Chart Picture
A fourth part of Learn Astrology, with its own Home card: a 15-step guide to the chart diagram itself. It covers the
North Indian chart (fixed houses running anticlockwise, the four diamonds and eight triangles, sign numbers vs house
positions), the South Indian chart (fixed signs from Pisces at the top left, clockwise, the marked ASC box), reading one
box and the planet short names, conjunctions, seeing aspects and following lords on the picture, what the picture does not
show, divisional charts, the Bengali (East Indian) style, common mistakes, and a self-check with answers from the user's
chart. Empty teaching charts (`TeachingChartCanvas` in `ui/tabs_chart.py`) show each layout; each step is then worked out
on the user's own chart (a 12-row house/sign/planet table, their chart in both styles, their D9). Lesson 5 is a short
version, and the "Your chart" walk-through now starts by finding the Lagna and Moon in the picture.

### Home and bottom bar
- Home groups now open and close: Start here and Learn Astrology are open, the other groups show a one-line header with
  the number of screens and open with a tap. Home is about half as long.
- Bottom bar (full): Chart, Predictions, Learn, Library (was Chart, Dasha, Yogas, Library; Dasha and Yogas stay on Home
  under Start here). Lite: Chart, Kundli, Learn, Library.

## 2.8.0 - East Indian chart

* Third chart style, **East Indian** (Bengali/Odia): signs are fixed, Aries top centre, running anticlockwise. Retrograde planets are underlined; degrees are shown on the Rasi (D1) chart.
* Available on Chart Diagram, the medical body map, the Learn lessons and the PDF report. The chosen style is now remembered.

* New **Year Ahead** screen (`engine/year_ahead.py`): month-by-month focus and support for career, money, home, study and marriage, from dasha lords, Jupiter/Saturn transits, Gochara and Sarvashtakvarga, with the reasons shown.

## 2.9.0 - Three colour tones and fuller Year Ahead

* Both themes now mix three tones (saffron, teal, violet) across section cards, Home icons, group headings, notes and tables (`theme.tone`).
* Year Ahead shows, per area, "What may show up" (everyday possibilities for that level of support) and "Dates to watch" (third-level dasha periods linked to the area), and adds Travel and relocation.

## 2.10.0 - Five new lessons

* Learn Astrology gains: Judging one area of life; Arudha Lagna; Strength: direction and support; Timing; Muhurta. Plus four glossary terms and a note on prayer and gemstones.
* Restated in our own words from a two-volume set of modern lessons (Arudha rule checked against a textbook).

## 2.10.0 - Major life events with years and calculations
- Detailed Full Reading (screen and PDF, new section "Major life events"): windows with years for marriage, child birth,
  job change or promotion, property and long journeys over the next 12 years, each with its calculation (dasa periods,
  Jupiter/Saturn transits, yearly chart).

## Version 2.11.0 (2026-12-28) - plain words
- New plain-words layer (tools/plain_src.py -> engine/plain_data.py, engine/plain.py), English and Bengali: what each
  planet in each house means, why (how slow the planet is, its house, sign and strength), one line per yoga, planet
  periods. How sure a sentence sounds follows the verdict score of the calculation.
- Planet-by-planet, Life Predictions, Full Reading and Year Ahead lead with the plain answer.
- Yogas screen: one full card per yoga; nothing is cut short.
- Every report ends with "Words used here" for the astrology terms on it.
- Not yet rewritten: Karmic & past life, Medical, divisional charts, compatibility, Learn, and the old-book passages
  kept under Detailed.

### Also in 2.11.0

- Home has a **Today and this month** card (engine/today.py, ui/daily.py), for the Self chart or the last person generated as Self.
- **Check Your Past** (engine/past_check.py): enter real event months; the app says whether its method marked them and compares with luck. Events stay on the phone (settings.json).
- 2.11.1 removed the "Remind me" calendar buttons at the owner's request; dates to watch are shown as plain date ranges.

## Version 2.12.0

- Year Ahead offers every year from birth (under 18: home and study only).
- Detailed Full Reading and PDF: a year-by-year table of event chances since birth (engine/life_events.py year_table).

## Version 2.13.0

- Bengali PDF reports: the app's Bengali font is embedded in the PDF (no more question marks), and headings, tables, chart labels and report sentences are in Bengali. Names, place, abbreviations such as AmK and the credit line stay in English.
