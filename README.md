# wordbatch-site

Public Privacy Policy and Support pages for the Word Batch iOS app, hosted via GitHub Pages for
App Store Connect submission.

- `index.html` — landing page (text in `index.md`)
- `privacy-policy.html` — privacy policy (text in `privacy-policy.md`)
- `support.html` — support page (text in `support.md`)
- `i18n/<lang>/` — the same three texts in es, fr, de, pt-BR, ja and ko (AI-drafted and AI-proofread)

The three HTML files are built from the `.md` files and hold every language; each shows the visitor's
language, or `?lang=xx`. Don't edit them by hand. After a text change, make the same change in all six
translations, then:

```bash
python3 build.py
```

```bash
python3 build.py --check
```

- `french-words.html` and `french-words/` — the French word list, its source subset and the MPL 2.0
  text. The app's Credits screen links here, so keep the address. The files are copies from the app
  repo: update them whenever the app's French list changes.

Live at: https://drewan50.github.io/wordbatch-site/
