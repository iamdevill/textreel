# Contributing to TextReel

Welcome! This project is deliberately beginner-friendly. If this is
your first open-source contribution, you are exactly who we built it
for.

## Quick start

```bash
git clone https://github.com/iamdevill/textreel.git
cd textreel
python3 textreel.py --demo --out demo.mp4
python3 -m unittest discover tests
```

Only two dependencies: Pillow and ffmpeg. Keep it that way.

## Good first contributions

- Add a new check (for example: homepage/demo link, pinned issues,
  stale branches)
- Improve a fix suggestion so it is clearer for beginners
- Add a translation of the report output
- Add tests for edge cases you find

Pick an issue labelled
[`good first issue`](https://github.com/iamdevill/textreel/labels/good%20first%20issue),
comment that you are taking it, and open a pull request.

## Pull request rules

1. One change per pull request, with a clear title.
2. Tests must pass: `python3 -m unittest discover tests`
3. New behaviour needs a test.
4. Keep dependencies minimal and code readable — beginners read this code.

## Code of conduct

Be kind. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
