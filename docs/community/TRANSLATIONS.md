# Internationalization status

## What exists today

- Dependency-free i18n layer: `offline_platform/frontend/src/i18n.tsx`.
  - English is the default and the source of truth for keys; untranslated keys fall back to
    English.
  - Locale detection: saved preference (`localStorage` key `oc-locale`) → browser language
    (`navigator.language`), normalized (`zh-CN`/`zh-SG`/`zh-Hans*` → `zh-CN`, plain `zh` →
    `zh-CN`, `zh-TW`/`zh-HK`/`zh-Hant*` → `zh-TW`, `es-*` → `es`, `pt-*` → `pt`, `fr-*` → `fr`,
    everything else → `en`).
  - A `<LocaleSwitcher>` select is shown in the desktop sidebar and mobile header; switching
    updates `document.documentElement.lang` and persists for the browser.
- Translated locales for the navigation/account shell (25 keys): English, Simplified Chinese
  (`zh-CN`), Traditional Chinese (`zh-TW`), Spanish (`es`), Portuguese (`pt`), French (`fr`).
- Unit tests: `offline_platform/frontend/src/i18n.test.tsx` (normalization, detection,
  fallback, placeholder interpolation, provider switching and persistence).

## What is not translated yet

All page bodies outside the shell remain hardcoded English: `LibraryPage`, `MyCoursesPage`,
`CurrentLearningPage`, `CoursePage`, `ProgramPage`, `LearnPage`, `LessonView`, `QuizView`,
`DownloadsPage`, `LoginPage`, `SettingsPage`, `SlugDownloadPage`, player controls, error
banners and date/relative-time labels. This is documented as a roadmap item, not claimed as
complete.

## How to add or translate strings

1. Add an English key to `en` in `i18n.tsx` and use `const { t } = useI18n()` with `t('key')`
   in the component. Keep existing English wording identical when extracting a string so
   existing tests continue to pass.
2. Add the translation to each locale object you can validate. Placeholders use `{name}` and
   are filled with `translate(locale, key, { name: value })`.
3. For content with dynamic values inside the shell, prefer the `translate(..., values)` helper
   over string concatenation.
4. Update `i18n.test.tsx` if you introduce normalization rules, and keep
   `npm test && npm run build` green.
5. Update this document's "What is not translated yet" list.

## Community review needed

The 25 shell strings in Spanish, Portuguese, French and both Chinese variants were authored
during release preparation. Native-speaker proofreading is welcome (see
[GOOD_FIRST_ISSUES.md](GOOD_FIRST_ISSUES.md) item 10). Do not add machine-translated page
bodies without review; inaccurate translations are worse than English fallback.
