"""The customs logo: [▮], a cursor held in brackets, beside the word "customs".

Run `python docs/brand/logo.py` to rebuild every logo file in this folder.

Geometry, in units of a 24 x 32 mark: bracket stroke 4, arms 8, outer corners
rounded by 1; the cursor is 8 x 16 (one terminal cell), corners rounded by 1, and sits
4 inside each bracket. The terminal draws the same mark at one cell per 4 units
(LOGO in customs.py). The word is Geist Bold by Vercel (SIL Open Font License 1.1),
converted to outlines and scaled so its x-height equals the cursor: the cursor sits on
the baseline, one letter tall. Mark-to-word gap: 8 (the cursor's width). Letter
spacing: -4 percent of the x-height for display sizes, Geist's own for small sizes.

Colour: ink #0A0A0A on light, #FFFFFF on dark. Red is the logo's only colour
(#E5372B light, #FF4D3D dark) and in the product means caught. Green
(#16A34A / #22C55E) means cleared and appears only in the product, never in the logo.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
INK, PAPER = {"light": "#0A0A0A", "dark": "#FFFFFF"}, {"light": "#FFFFFF", "dark": "#0A0A0A"}
RED = {"light": "#E5372B", "dark": "#FF4D3D"}
BRACKETS = ('M0 1Q0 0 1 0L7 0Q8 0 8 1L8 3Q8 4 7 4L4 4L4 28L7 28Q8 28 8 29L8 31Q8 32 7 32L1 32Q0 32 0 31Z', 'M24 1Q24 0 23 0L17 0Q16 0 16 1L16 3Q16 4 17 4L20 4L20 28L17 28Q16 28 16 29L16 31Q16 32 17 32L23 32Q24 32 24 31Z')
CURSOR = '<rect x="8" y="8" width="8" height="16" rx="1" fill="{}"/>'
WORDS = {
    "display": {
        "left": 1.1,
        "right": 123.65,
        "d": "M9.22 24.36Q6.78 24.36 4.94 23.31Q3.1 22.27 2.1 20.4Q1.1 18.54 1.1 16Q1.1 13.49 2.1 11.61Q3.1 9.73 4.94 8.69Q6.78 7.64 9.22 7.64Q11.34 7.64 13.03 8.39Q14.72 9.13 15.76 10.54Q16.81 11.94 17.04 13.91L12.42 14.12Q12.21 12.63 11.36 11.87Q10.51 11.1 9.22 11.1Q7.55 11.1 6.63 12.39Q5.7 13.67 5.7 16Q5.7 18.33 6.63 19.63Q7.55 20.93 9.22 20.93Q10.51 20.93 11.37 20.13Q12.24 19.34 12.42 17.73L17.04 17.91Q16.84 19.88 15.81 21.33Q14.78 22.78 13.09 23.57Q11.4 24.36 9.22 24.36Z M24.43 24.36Q21.96 24.36 20.57 22.76Q19.18 21.16 19.18 18.3V8H23.66V17.25Q23.66 19.1 24.23 19.96Q24.79 20.81 26.02 20.81Q27.39 20.81 28.15 19.87Q28.91 18.93 28.91 17.04V8H33.39V24H29.3L29.24 21.4Q28.02 24.36 24.43 24.36Z M43.5 24.36Q39.62 24.36 37.79 22.84Q35.97 21.31 35.79 18.96L40.33 18.81Q40.54 19.94 41.26 20.57Q41.97 21.19 43.5 21.19Q45.97 21.19 45.97 19.58Q45.97 19.07 45.73 18.75Q45.5 18.42 44.81 18.16Q44.12 17.91 42.78 17.7Q40.27 17.25 38.85 16.64Q37.44 16.03 36.85 15.09Q36.27 14.15 36.27 12.78Q36.27 10.48 38.06 9.06Q39.85 7.64 43.41 7.64Q45.79 7.64 47.35 8.36Q48.9 9.07 49.69 10.33Q50.48 11.58 50.6 13.13L46.12 13.31Q46.06 12.21 45.39 11.51Q44.72 10.81 43.35 10.81Q42.15 10.81 41.53 11.3Q40.9 11.79 40.9 12.6Q40.9 13.46 41.51 13.9Q42.12 14.33 43.76 14.57Q46.3 14.96 47.79 15.58Q49.29 16.21 49.93 17.16Q50.57 18.12 50.57 19.52Q50.57 21.85 48.66 23.1Q46.75 24.36 43.5 24.36Z M59.66 24Q57.18 24 56.02 22.85Q54.86 21.7 54.86 19.19V11.34H52.29V8H54.86V4.24H59.33V8H63.54V11.34H59.33V18.66Q59.33 19.82 59.83 20.24Q60.32 20.66 61.3 20.66H63.54V24Z M72.93 24.36Q70.48 24.36 68.66 23.33Q66.84 22.3 65.83 20.42Q64.81 18.54 64.81 16Q64.81 13.46 65.83 11.6Q66.84 9.73 68.66 8.69Q70.48 7.64 72.93 7.64Q75.38 7.64 77.22 8.69Q79.05 9.73 80.05 11.6Q81.05 13.46 81.05 16Q81.05 18.54 80.05 20.42Q79.05 22.3 77.22 23.33Q75.38 24.36 72.93 24.36ZM72.93 20.93Q74.6 20.93 75.53 19.63Q76.45 18.33 76.45 16Q76.45 13.67 75.53 12.37Q74.6 11.07 72.93 11.07Q71.26 11.07 70.34 12.37Q69.41 13.67 69.41 16Q69.41 18.33 70.34 19.63Q71.26 20.93 72.93 20.93Z M83.49 24V8H87.52L87.61 10.6Q88.2 9.19 89.35 8.42Q90.5 7.64 91.96 7.64Q93.7 7.64 94.86 8.52Q96.02 9.4 96.53 10.9Q97.1 9.31 98.28 8.48Q99.46 7.64 101.04 7.64Q103.49 7.64 104.95 9.19Q106.41 10.75 106.41 13.7V24H101.93V14.96Q101.93 11.19 99.52 11.19Q98.29 11.19 97.62 12.19Q96.95 13.19 96.95 15.01V24H92.92V15.01Q92.92 13.16 92.38 12.18Q91.84 11.19 90.53 11.19Q89.31 11.19 88.64 12.21Q87.96 13.22 87.96 15.01V24Z M116.55 24.36Q112.67 24.36 110.85 22.84Q109.03 21.31 108.85 18.96L113.38 18.81Q113.59 19.94 114.31 20.57Q115.03 21.19 116.55 21.19Q119.03 21.19 119.03 19.58Q119.03 19.07 118.79 18.75Q118.55 18.42 117.86 18.16Q117.17 17.91 115.83 17.7Q113.32 17.25 111.91 16.64Q110.49 16.03 109.91 15.09Q109.32 14.15 109.32 12.78Q109.32 10.48 111.12 9.06Q112.91 7.64 116.46 7.64Q118.85 7.64 120.4 8.36Q121.95 9.07 122.74 10.33Q123.53 11.58 123.65 13.13L119.17 13.31Q119.12 12.21 118.44 11.51Q117.77 10.81 116.4 10.81Q115.2 10.81 114.58 11.3Q113.95 11.79 113.95 12.6Q113.95 13.46 114.56 13.9Q115.17 14.33 116.82 14.57Q119.35 14.96 120.85 15.58Q122.34 16.21 122.98 17.16Q123.62 18.12 123.62 19.52Q123.62 21.85 121.71 23.1Q119.8 24.36 116.55 24.36Z"
    },
    "text": {
        "left": 1.1,
        "right": 127.49,
        "d": "M9.22 24.36Q6.78 24.36 4.94 23.31Q3.1 22.27 2.1 20.4Q1.1 18.54 1.1 16Q1.1 13.49 2.1 11.61Q3.1 9.73 4.94 8.69Q6.78 7.64 9.22 7.64Q11.34 7.64 13.03 8.39Q14.72 9.13 15.76 10.54Q16.81 11.94 17.04 13.91L12.42 14.12Q12.21 12.63 11.36 11.87Q10.51 11.1 9.22 11.1Q7.55 11.1 6.63 12.39Q5.7 13.67 5.7 16Q5.7 18.33 6.63 19.63Q7.55 20.93 9.22 20.93Q10.51 20.93 11.37 20.13Q12.24 19.34 12.42 17.73L17.04 17.91Q16.84 19.88 15.81 21.33Q14.78 22.78 13.09 23.57Q11.4 24.36 9.22 24.36Z M25.07 24.36Q22.6 24.36 21.21 22.76Q19.82 21.16 19.82 18.3V8H24.3V17.25Q24.3 19.1 24.87 19.96Q25.43 20.81 26.66 20.81Q28.03 20.81 28.79 19.87Q29.55 18.93 29.55 17.04V8H34.03V24H29.94L29.88 21.4Q28.66 24.36 25.07 24.36Z M44.78 24.36Q40.9 24.36 39.07 22.84Q37.25 21.31 37.07 18.96L41.61 18.81Q41.82 19.94 42.54 20.57Q43.25 21.19 44.78 21.19Q47.25 21.19 47.25 19.58Q47.25 19.07 47.01 18.75Q46.78 18.42 46.09 18.16Q45.4 17.91 44.06 17.7Q41.55 17.25 40.13 16.64Q38.72 16.03 38.13 15.09Q37.55 14.15 37.55 12.78Q37.55 10.48 39.34 9.06Q41.13 7.64 44.69 7.64Q47.07 7.64 48.63 8.36Q50.18 9.07 50.97 10.33Q51.76 11.58 51.88 13.13L47.4 13.31Q47.34 12.21 46.67 11.51Q46 10.81 44.63 10.81Q43.43 10.81 42.81 11.3Q42.18 11.79 42.18 12.6Q42.18 13.46 42.79 13.9Q43.4 14.33 45.04 14.57Q47.58 14.96 49.07 15.58Q50.57 16.21 51.21 17.16Q51.85 18.12 51.85 19.52Q51.85 21.85 49.94 23.1Q48.03 24.36 44.78 24.36Z M61.58 24Q59.1 24 57.94 22.85Q56.78 21.7 56.78 19.19V11.34H54.21V8H56.78V4.24H61.25V8H65.46V11.34H61.25V18.66Q61.25 19.82 61.75 20.24Q62.24 20.66 63.22 20.66H65.46V24Z M75.49 24.36Q73.04 24.36 71.22 23.33Q69.4 22.3 68.39 20.42Q67.37 18.54 67.37 16Q67.37 13.46 68.39 11.6Q69.4 9.73 71.22 8.69Q73.04 7.64 75.49 7.64Q77.94 7.64 79.78 8.69Q81.61 9.73 82.61 11.6Q83.61 13.46 83.61 16Q83.61 18.54 82.61 20.42Q81.61 22.3 79.78 23.33Q77.94 24.36 75.49 24.36ZM75.49 20.93Q77.16 20.93 78.09 19.63Q79.01 18.33 79.01 16Q79.01 13.67 78.09 12.37Q77.16 11.07 75.49 11.07Q73.82 11.07 72.9 12.37Q71.97 13.67 71.97 16Q71.97 18.33 72.9 19.63Q73.82 20.93 75.49 20.93Z M86.69 24V8H90.72L90.81 10.6Q91.4 9.19 92.55 8.42Q93.7 7.64 95.16 7.64Q96.9 7.64 98.06 8.52Q99.22 9.4 99.73 10.9Q100.3 9.31 101.48 8.48Q102.66 7.64 104.24 7.64Q106.69 7.64 108.15 9.19Q109.61 10.75 109.61 13.7V24H105.13V14.96Q105.13 11.19 102.72 11.19Q101.49 11.19 100.82 12.19Q100.15 13.19 100.15 15.01V24H96.12V15.01Q96.12 13.16 95.58 12.18Q95.04 11.19 93.73 11.19Q92.51 11.19 91.84 12.21Q91.16 13.22 91.16 15.01V24Z M120.39 24.36Q116.51 24.36 114.69 22.84Q112.87 21.31 112.69 18.96L117.22 18.81Q117.43 19.94 118.15 20.57Q118.87 21.19 120.39 21.19Q122.87 21.19 122.87 19.58Q122.87 19.07 122.63 18.75Q122.39 18.42 121.7 18.16Q121.01 17.91 119.67 17.7Q117.16 17.25 115.75 16.64Q114.33 16.03 113.75 15.09Q113.16 14.15 113.16 12.78Q113.16 10.48 114.96 9.06Q116.75 7.64 120.3 7.64Q122.69 7.64 124.24 8.36Q125.79 9.07 126.58 10.33Q127.37 11.58 127.49 13.13L123.01 13.31Q122.96 12.21 122.28 11.51Q121.61 10.81 120.24 10.81Q119.04 10.81 118.42 11.3Q117.79 11.79 117.79 12.6Q117.79 13.46 118.4 13.9Q119.01 14.33 120.66 14.57Q123.19 14.96 124.69 15.58Q126.18 16.21 126.82 17.16Q127.46 18.12 127.46 19.52Q127.46 21.85 125.55 23.1Q123.64 24.36 120.39 24.36Z"
    }
}  # Geist Bold outlines, baseline y=24, x-height 16


def mark(ink, red):
    return ('<path fill="{0}" d="{1}"/><path fill="{0}" d="{2}"/>'.format(ink, *BRACKETS)
            + CURSOR.format(red))


def svg(w, h, body, title="customs", vb=None):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="{0}" height="{1}" viewBox="{2}" role="img" '
            'aria-label="{3}"><title>{3}</title>{4}</svg>\n').format(w, h, vb or "0 0 {} {}".format(w, h), title, body)


def word(ink, cut):
    w = WORDS[cut]
    return '<path fill="{}" transform="translate({:.2f} 0)" d="{}"/>'.format(ink, 32 - w["left"], w["d"]), \
        round(w["right"] + 32 - w["left"], 2)


def lockup(theme, cut="display", h=32):
    body, right = word(INK[theme], cut)
    return svg(round(right * h / 32, 1), h, mark(INK[theme], RED[theme]) + body, vb="0 0 {} 32".format(right))


def banner(theme):
    """README banner: the lockup centred on a band three times the mark's height. No background of its
    own, so it sits on GitHub's light or dark page without a visible box."""
    body, right = word(INK[theme], "display")
    W, H, s = 1200, 360, 3.75  # the mark is 120 px tall on a 360 px band
    x, y = (W - right * s) / 2, (H - 32 * s) / 2
    return svg(W, H, '<g transform="translate({:.1f} {:.1f}) scale({})">{}{}</g>'.format(
        x, y, s, mark(INK[theme], RED[theme]), body),
        "customs: catches guesses in your AI agent's web searches")


def icon(rounded=True):
    """App icon and avatar: white mark on ink, cursor red, safe inside a circle crop."""
    return svg(512, 512, '<rect width="512" height="512" rx="{}" fill="#0A0A0A"/><g transform="translate(128 85.33) scale(10.667)">{}</g>'.format(
        112 if rounded else 0, mark("#FFFFFF", RED["dark"])))


# 16 px grid, whole pixels: 2 px brackets, a 2 x 6 px cursor.
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 16 16" shape-rendering="crispEdges">'
           '<title>customs</title><rect width="16" height="16" rx="3" fill="#0A0A0A"/>'
           '<path fill="#FFFFFF" d="M3 2h4v2H5v8h2v2H3zM13 2H9v2h2v8H9v2h4z"/>'
           '<rect x="7" y="5" width="2" height="6" fill="#FF4D3D"/></svg>\n')


def build():
    files = {
        "customs-mark.svg": svg(24, 32, mark(INK["light"], RED["light"])),
        "customs-mark-white.svg": svg(24, 32, mark(INK["dark"], RED["dark"])),
        "customs-lockup-light.svg": lockup("light"),
        "customs-lockup-dark.svg": lockup("dark"),
        "customs-lockup-small-light.svg": lockup("light", "text", 24),
        "customs-lockup-small-dark.svg": lockup("dark", "text", 24),
        "customs-banner-light.svg": banner("light"),
        "customs-banner-dark.svg": banner("dark"),
        "customs-icon.svg": icon(True),
        "customs-avatar.svg": icon(False),
        "favicon.svg": FAVICON,
    }
    for name, text in files.items():
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return sorted(files)


if __name__ == "__main__":
    for n in build():
        print(n)
