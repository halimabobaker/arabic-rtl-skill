# Arabic search

Users type the same word many ways: «أحمد» / «احمد», «مدرسة» / «مدرسه», «مستشفى» / «مستشفي», with or without diacritics, with tatweel («مـــرحبا»), with Eastern or Western digits, or on a Persian keyboard (ی، ک). Exact matching fails on all of these.

Normalize **both** the stored/indexed text and the query with the same function. Never show normalized text to users — keep the original for display.

## Normalization

| Step | From | To |
|---|---|---|
| Remove diacritics (tashkeel) | ً ٌ ٍ َ ُ ِ ّ ْ ٰ and Quranic marks | — |
| Remove tatweel | ـ | — |
| Unify alef | أ إ آ ٱ | ا |
| Alef maqsura | ى | ي |
| Ta marbuta | ة | ه |
| Persian/Urdu letters | ی ک | ي ك |
| Digits | ٠-٩ ۰-۹ | 0-9 |
| Optional, aggressive | ؤ → و، ئ → ي | |

The optional step increases recall but merges some distinct words; enable it for names and fuzzy search, not for exact lookups.

```js
const DIACRITICS = /[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06DC\u06DF-\u06E8\u06EA-\u06ED]/g;

export function normalizeArabic(text, { aggressive = false } = {}) {
  let s = text
    .normalize('NFC')
    .replace(DIACRITICS, '')
    .replace(/\u0640/g, '')
    .replace(/[\u0622\u0623\u0625\u0671]/g, '\u0627')
    .replace(/\u0649/g, '\u064A')
    .replace(/\u0629/g, '\u0647')
    .replace(/\u06CC/g, '\u064A')
    .replace(/\u06A9/g, '\u0643')
    .replace(/[\u0660-\u0669]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .replace(/[\u06F0-\u06F9]/g, (d) => String(d.charCodeAt(0) - 0x06F0));
  if (aggressive) s = s.replace(/\u0624/g, '\u0648').replace(/\u0626/g, '\u064A');
  return s.toLowerCase().replace(/\s+/g, ' ').trim();
}
```

```dart
final _diacritics = RegExp('[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06DC\u06DF-\u06E8\u06EA-\u06ED]');

String normalizeArabic(String text, {bool aggressive = false}) {
  var s = text
      .replaceAll(_diacritics, '')
      .replaceAll('\u0640', '')
      .replaceAll(RegExp('[\u0622\u0623\u0625\u0671]'), '\u0627')
      .replaceAll('\u0649', '\u064A')
      .replaceAll('\u0629', '\u0647')
      .replaceAll('\u06CC', '\u064A')
      .replaceAll('\u06A9', '\u0643')
      .replaceAllMapped(RegExp('[\u0660-\u0669]'), (m) => '${m[0]!.codeUnitAt(0) - 0x0660}')
      .replaceAllMapped(RegExp('[\u06F0-\u06F9]'), (m) => '${m[0]!.codeUnitAt(0) - 0x06F0}');
  if (aggressive) s = s.replaceAll('\u0624', '\u0648').replaceAll('\u0626', '\u064A');
  return s.toLowerCase().replaceAll(RegExp(r'\s+'), ' ').trim();
}
```

## Beyond normalization

- **Definite article:** «المدرسة» vs «مدرسة». For prefix/contains search on short fields, also match the query with a leading «ال» stripped (and attached prefixes «و»، «ب»، «ل» for longer text) — or use a stemmer.
- **Databases:**
  - PostgreSQL: store a normalized column (generated column or trigger) and index it; `pg_trgm` on that column for fuzzy matching. Built-in full-text search has no Arabic stemmer.
  - Elasticsearch/OpenSearch: the built-in `arabic` analyzer (`arabic_normalization` + `arabic_stem`) covers most of the above.
  - SQLite FTS5 / MySQL: store and query a normalized column.
  - Firestore: no text search — store a normalized field (or token array) and query on it, or use an external index.
- **Highlighting:** match on normalized text but highlight in the original; build an index map between the two strings since diacritics removal changes offsets.
- **Sorting:** use `Intl.Collator('ar')` / locale-aware collation, not code-point order.
