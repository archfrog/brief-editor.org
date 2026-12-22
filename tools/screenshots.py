#!/usr/bin/env python3
"""
Takes the site's screenshots of Blite: runs the real editor on a copy of its own source code, reads the screen with pyte, and
draws every cell with its colors as a PNG file in assets/img/.

    source ~/Projects/Blite/.venv/bin/activate
    tools/screenshots.py [name ...]

Needs bubblewrap (bwrap), a Chromium-type browser (BROWSER_BIN, default brave) and Blite's repository (BLITE_REPO, default
~/Projects/Blite) with a built `blite`. Blite runs in a sandbox without the user's home folder, so nothing private can be shown.
"""
import html, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.expanduser(os.environ.get('BLITE_REPO', '~/Projects/Blite')))
OUT = os.path.join(HERE, '..', 'assets', 'img')
sys.path[:0] = [HERE, os.path.join(REPO, 'tests')]
from browser import Browser
from harness import Ed, alt, ctrl

CELL_WIDTH, CELL_HEIGHT = 10, 19  # 19: the lines of the borders meet
FONT = "16.61px/19px 'DejaVu Sans Mono'"  # its characters are 0.602 em wide: 10 pixels
BASIC = {'black': '000000', 'red': 'cd0000', 'green': '00cd00', 'brown': 'cdcd00', 'blue': '0000ee', 'magenta': 'cd00cd',
         'cyan': '00cdcd', 'white': 'e5e5e5', 'brightblack': '7f7f7f', 'brightred': 'ff5f5f', 'brightgreen': '5fff5f',
         'brightbrown': 'ffff5f', 'brightyellow': 'ffff5f', 'brightblue': '7f7fff', 'brightmagenta': 'ff5fff',
         'bfightmagenta': 'ff5fff',  # as pyte spells it
         'brightcyan': '5fffff', 'brightwhite': 'ffffff'}


def start(work, arguments, cols, rows, options='--borders'):
    wrapper = os.path.join(work, 'run')
    with open(wrapper, 'w') as file:
        file.write('#!/bin/sh\nexec bwrap --die-with-parent --ro-bind / / --dev /dev --proc /proc --tmpfs /home --tmpfs /tmp '
                   '--bind "%s/blite" /home/me/blite --ro-bind "%s/blite" /tmp/blite --setenv HOME /home/me '
                   '--chdir /home/me/blite /tmp/blite "$@"\n' % (work, REPO))
    os.chmod(wrapper, 0o755)
    os.environ['BL_BIN'] = wrapper
    return Ed(arguments, cols=cols, rows=rows, options=options)


def color(name, default):
    value = default if name == 'default' else BASIC.get(name, name)
    int(value, 16)  # an unknown color name must not go unnoticed
    return '#' + value


def page_of(screen, cursor=True):
    """The screen as HTML: a box for every run of cells that look the same."""
    parts = []
    for y in range(screen.lines):
        x = 0
        while x < screen.columns:
            def look(column):
                cell = screen.buffer[y][column]
                pair = color(cell.fg, 'cccccc'), color(cell.bg, '0c0c0c')
                return (pair[::-1] if cell.reverse else pair) + (cell.bold, cell.underscore)
            first, begin, text = look(x), x, ''
            while x < screen.columns and look(x) == first:
                text += screen.buffer[y][x].data
                x += 1
            parts.append('<i style="left:%dpx;top:%dpx;width:%dpx;color:%s;background:%s;%s%s">%s</i>' % (
                begin * CELL_WIDTH, y * CELL_HEIGHT, (x - begin) * CELL_WIDTH, first[0], first[1],
                'font-weight:bold;' if first[2] else '', 'text-decoration:underline;' if first[3] else '', html.escape(text)))
    if cursor:
        background = screen.buffer[screen.cursor.y][screen.cursor.x].bg
        background = BASIC.get(background, '000000' if background == 'default' else background)
        is_light = sum(int(background[i:i + 2], 16) for i in (0, 2, 4)) > 3 * 128
        parts.append('<i style="left:%dpx;top:%dpx;width:%dpx;height:4px;background:#%s"></i>' % (
            screen.cursor.x * CELL_WIDTH, screen.cursor.y * CELL_HEIGHT + CELL_HEIGHT - 4, CELL_WIDTH, '000' if is_light else 'fff'))
    return ('<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#000}i{position:absolute;height:%dpx;'
            'white-space:pre;font:%s;overflow:hidden;font-variant-ligatures:none}</style>%s' % (CELL_HEIGHT, FONT, ''.join(parts)))


def hero(work):
    e = start(work, ['src/editing/word_stops.c', 'src/editing/word_stops.h'], 120, 34)
    e.send('f3', 'right', alt('n'))
    e.send('f1', 'left')
    e.send(*['down'] * 28, *['right'] * 4)
    return e, True


def navigator(work):
    e = start(work, ['src/main.c'], 80, 22)
    e.send(alt('e'))
    e.type('src/')
    e.send('tab', 'down', 'down', 'down')
    return e, False


def columns(work):
    e = start(work, ['planets.txt'], 72, 18)
    e.send('down', 'down', *['right'] * 11, alt('c'), *['down'] * 7, *['right'] * 9)
    return e, True


def routines(work):
    e = start(work, ['src/foundation/string_builder.c'], 90, 24)
    e.send(ctrl('g'), *['down'] * 4)
    return e, False


def help_menu(work):
    e = start(work, ['src/editing/word_stops.c'], 90, 24)
    e.send(alt('h'))
    return e, False


def theme(name):
    def take(work):
        e = start(work, ['--theme', name, 'src/editing/word_stops.c'], 72, 18)
        e.send(*['down'] * 8)
        return e, True
    return take


SHOTS = {'hero': hero, 'navigator': navigator, 'columns': columns, 'routines': routines, 'help': help_menu}
SHOTS.update({'theme-' + name: theme(name) for name in ('brief', 'dark', 'light', 'mono')})

COLUMNS_TEXT = """\
Planet     Diameter    From the Sun
---------  ----------  ------------
Mercury      4,879 km       0.39 AU
Venus       12,104 km       0.72 AU
Earth       12,756 km       1.00 AU
Mars         6,792 km       1.52 AU
Jupiter    142,984 km       5.20 AU
Saturn     120,536 km       9.54 AU
Uranus      51,118 km      19.19 AU
Neptune     49,528 km      30.07 AU
"""


def main():
    names = sys.argv[1:] or list(SHOTS)
    with tempfile.TemporaryDirectory(prefix='site-shots-') as work:
        os.mkdir(work + '/blite')
        archive = subprocess.Popen(['git', '-C', REPO, 'archive', 'HEAD'], stdout=subprocess.PIPE)
        subprocess.run(['tar', '-x', '-C', work + '/blite'], stdin=archive.stdout, check=True)
        with open(work + '/blite/planets.txt', 'w') as file:
            file.write(COLUMNS_TEXT)
        browser = Browser()
        try:
            for name in names:
                e, cursor = SHOTS[name](work)
                assert not e.ended, e.text()
                page = os.path.join(work, name + '.html')
                with open(page, 'w') as file:
                    file.write(page_of(e.screen, cursor))
                browser.open('file://' + page, e.cols * CELL_WIDTH, e.rows * CELL_HEIGHT, scale=2)
                browser.picture(os.path.join(OUT, name + '.png'))
                e.close()
                print(name, '%dx%d' % (e.cols, e.rows))
        finally:
            browser.close()


main()
