"""Self-test of check_move.py: put one fault at a time into the new pages or the ledger, run the checker with
the ledger's hash of the new lines switched off (so that the deeper checks must find it), and put the file back.
Every fault must be caught. Run after move.py and convert_images.py: python3 -I test_check_move.py
"""
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
os.chdir(ROOT)
missed = 0
D=Path('website/src/content/docs'); L=Path('artifact/topics/manual-website/results/stage1-ledger/ledger/ledger.tsv')
def run():
    r=subprocess.run(['python3','-I','artifact/topics/manual-website/results/stage1-ledger/tools/check_move.py'],capture_output=True,text=True,env={**os.environ,'CHECK_MOVE_SKIP_NEW_SHA':'1'})
    out=r.stdout
    if 'Traceback' in r.stderr: return ['CRASH '+r.stderr.strip().splitlines()[-1]]
    return [l for l in out.splitlines() if l.startswith('PROBLEM') and 'not in website/public' not in l]
def mut(name, path, fn=None, more=()):
    """Apply each (path, fn) together; fn returns the new text, or None to delete the file."""
    pairs=([(path, fn)] if fn else [])+list(more)
    origs={q: q.read_text(encoding='utf-8') for q,_ in pairs}
    try:
        for q,f in pairs:
            n=f(q.read_text(encoding='utf-8'))
            if n is None: q.unlink(); continue
            assert n!=origs[q], name
            q.write_text(n,encoding='utf-8')
        ps=run()
    finally:
        for q,o in origs.items(): q.write_text(o,encoding='utf-8')
    global missed
    missed += 0 if ps and not ps[0].startswith('CRASH') else 1
    print(f"{'CAUGHT' if ps and not ps[0].startswith('CRASH') else 'MISSED'} {name}: {len(ps)} {ps[0][:140] if ps else ''}")
en=D/'guide/ios/clipboard.md'; ja=D/'ja/guide/ios/clipboard.md'; ov=D/'index.md'
def first(pat, repl, count=1):
    return lambda t: re.sub(pat, repl, t, count=count, flags=re.M)
mut('delete one paragraph line', en, lambda t: t.replace('\n'+[l for l in t.split('\n') if l and l[0].isalpha()][3]+'\n','\n',1))
mut('change a word in ja', ja, first(r'します。', 'しません。'))
mut('link to another id', en, first(r'\]\(#([a-z0-9-]+)\)', '](#copy)'))
mut('wrong src hash', ja, first(r'src: [0-9a-f]{8}', 'src: 00000000'))
mut('extra stray line', en, lambda t: t.replace('\n## ', '\nstray text\n\n## ',1))
mut('heading level changed', en, first(r'^### ', '#### '))
mut('mark on prose 2.0.0', en, lambda t: t.replace('2.0.0', '{{lib.ios}}',1) if '2.0.0' in t else t+'x')
mut('literal version left', ov, lambda t: t.replace('dist/{{release}}/', 'dist/1.15.0/',1))
mut('wrong OS mark', ov, lambda t: t.replace('mac-native-toolkit-{{lib.macos}}','mac-native-toolkit-{{lib.ios}}',1))
mut('drop a ledger row', L, lambda t: '\n'.join(l for i,l in enumerate(t.split('\n')) if i!=500))
mut('duplicate a ledger row', L, lambda t: t+t.split('\n')[600]+'\n')
mut('swap two ja paragraphs', ja, lambda t: (lambda ps: t.replace(ps[0]+'\n\n'+ps[1], ps[1]+'\n\n'+ps[0],1))(re.findall(r'(?m)^(?=[^\s#<|`-])[^\n]+$\n\n^(?=[^\s#<|`-])[^\n]+$', t)[0].split('\n\n')))
mut('title changed', en, first(r'^title: .*$', 'title: "Other"'))
mut('id renamed in en', en, first(r'<!-- id: copy -->', '<!-- id: copy2 -->'))
mut('id comment detached', en, lambda t: t.replace('<!-- id: copy -->\n', '<!-- id: copy -->\n\n',1))
mut('page-top link to wrong page', en, lambda t: re.sub(r'\]\(\.\./\.\./guide|\]\(migrate-2\.0\.md\)', '](index.md)', t, count=1) if re.search(r'\]\(migrate-2\.0\.md\)', t) else t.replace('](#','](../android/clipboard.md#',1))
mut('image path changed', en, first(r'/images/ios/clipboard/', '/images/ios/share/'))
mut('spec page not draft', D/'spec/share.md', first(r'^draft: true$', 'draft: false'))
mut('intro hash wrong', ja, first(r'intro: "[0-9a-f]{8}"', 'intro: "00000000"'))

# Faults from the 1c reviews. Where a fault moves lines, the ledger's line numbers are moved with it, so that
# only the rule under test can catch it.
def ledger(fn):
    def edit(t):
        out=[]
        for l in t.split('\n'):
            c=l.split('\t')
            out.append('\t'.join(fn(c)) if len(c)==10 and c[0]!='lang' and not l.startswith('#') else l)
        return '\n'.join(out)
    return edit
def shift(page, start, delta):
    def f(c):
        if c[5]==page and c[6][:1].isdigit():
            a,b=map(int,c[6].split('-'))
            if a>=start: c[6]=f"{a+delta}-{b+delta}"
        return c
    return ledger(f)
def lines(fn):
    return lambda t: '\n'.join(fn(t.split('\n')))
IOS='guide/ios/clipboard.md'; AND='guide/android/clipboard.md'
ko=D/'ko/guide/ios/clipboard.md'; an=D/AND; spec=D/'spec/share.md'
mut('page deleted', D/'ko/guide/ios/dialog.md', lambda t: None)
mut('ja and ko pages swapped', ja, lambda t: ko.read_text(encoding='utf-8'), [(ko, (lambda j: lambda t: j)(ja.read_text(encoding='utf-8')))])
def swap_pages(c):
    if c[5] in (IOS, AND): c[5]=AND if c[5]==IOS else IOS
    return c
mut('iOS and Android pages swapped, titles and ledger too', en,
    (lambda a: lambda t: a.replace('(Android)', '(iOS)'))(an.read_text(encoding='utf-8')),
    [(an, (lambda i: lambda t: i.replace('(iOS)', '(Android)'))(en.read_text(encoding='utf-8'))), (L, ledger(swap_pages))])
def renum(page, pairs):
    def f(c):
        if c[5]==page and c[6] in pairs: c[6]=pairs[c[6]]
        return c
    return ledger(f)
def swap_lines(a, b):
    def f(ls):
        ls[a-1], ls[b-1] = ls[b-1], ls[a-1]
        return ls
    return lines(f)
mut('two lines reordered, ledger too', en, swap_lines(15, 16), [(L, renum(IOS, {'15-15': '16-16', '16-16': '15-15'}))])
# iOS and macOS both have an Error handling section with the same title, so only the OS tells them apart.
mut('link to the same section on another OS', D/'guide/ios/share.md', lambda t: t.replace('](#error-handling)', '](../macos/share.md#error-handling)', 1))
def after_table(t):
    ls=t.split('\n'); i=next(i for i in range(len(ls)-2) if ls[i].startswith('|') and ls[i+1]=='' and ls[i+2] and not ls[i+2].startswith('|'))
    return i+2  # 1-based line of the blank
bl=after_table(en.read_text(encoding='utf-8'))
mut('blank line after a table removed, ledger too', en, lines(lambda ls: ls[:bl-1]+ls[bl:]), [(L, shift(IOS, bl+1, -1))])
mut('blank line added inside a table, ledger too', en, lines(lambda ls: ls[:11]+['']+ls[11:]), [(L, shift(IOS, 12, 1))])
mut('extra front matter key', en, first(r'^(title: .*)$', r'\1\nslug: "x"'))
mut('spec marker removed', spec, lambda t: __import__('re').sub(r'<!-- spec-todo: [^>]*-->\n\n', '', t, count=1))
mut('spec frame text changed', spec, lambda t: t.replace('## OS contracts', '## OS contract', 1))
def drop_as_toc(c):
    if c[5]==IOS and c[6]=='19-19': c[4:10]=['dropped','','','','','toc']
    return c
mut('body paragraph dropped as toc, ledger too', en, lines(lambda ls: ls[:18]+ls[20:]), [(L, ledger(drop_as_toc)), (L, shift(IOS, 21, -2))])
print(f"missed {missed}")
sys.exit(1 if missed else 0)
