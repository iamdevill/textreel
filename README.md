# TextReel 🎬

**Script likho, vertical reel ready.**

TextReel turns a plain-text script into a 1080×1920 MP4 reel with big
bold text, word-by-word pop animation, style presets and a progress
bar. No watermark, no account, no paid tools — it runs on your own
computer with free software.

Built for Hinglish creators: Roman Hindi and Devanagari both render
with a proper bold font.

## Install

You need Python 3.9+, Pillow and ffmpeg.

```bash
git clone https://github.com/iamdevill/textreel.git
cd textreel
pip install Pillow
# ffmpeg: https://ffmpeg.org/download.html
```

## Usage

Write a script. Scenes are separated by a blank line; an optional
`[LABEL]` at the start of a scene becomes a pill at the top.

```text
[ROZ KA SCENE] Alarm 6 baje ka tha
maine bola bas 5 minute aur

[9 BAJE] Aankh khuli toh
9 baj chuke the

[CTA] Aise dost ko tag karo
jo snooze champion hai
```

Then render:

```bash
python3 textreel.py examples/script.txt --style comedy --out reel.mp4
python3 textreel.py script.txt --style creator --audio voice.mp3
python3 textreel.py --demo
```

Scene timing is automatic (based on word count). Add `--cover cover.jpg`
to also save a cover image.

## Styles

| Style | Look |
|---|---|
| `comedy` | Yellow/black, big relatable-comedy energy |
| `creator` | Dark studio blue/magenta |
| `minimal` | Clean white/black |
| `facts` | Deep teal with mint highlight |
| `quiz` | Midnight blue with amber highlights and muted teal accents |

## Roadmap

- [ ] Background photo/video per scene
- [ ] Word timing from a voice file (forced alignment)
- [ ] More presets: news, shayari
- [ ] Web version: paste script, download reel

## Contributing

First open-source contribution? Perfect place to start. See
[CONTRIBUTING.md](CONTRIBUTING.md) and the
[good first issues](https://github.com/iamdevill/textreel/labels/good%20first%20issue).

## License

MIT — see [LICENSE](LICENSE).
