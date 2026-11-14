import re, html, sys, subprocess
src, dst = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read()
if b[:4] == b'%PDF':
    out = subprocess.run([sys.executable, '-I', '/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad/pdf_text.py', src], capture_output=True, text=True).stdout
    open(dst + '.lines', 'w').write(out)
    t = ' '.join(l.split('\t', 3)[-1] for l in out.splitlines())
    open(dst, 'w').write(re.sub(r'\s+', ' ', t))
    sys.exit()
t = b.decode('utf-8', 'replace')
if not re.search(r'(?i)<html|<!doctype', t[:2000]):
    # plain text (e.g. RFC .txt, CSV, Markdown): do not strip '<...>' spans
    open(dst, 'w').write(re.sub(r'\s+', ' ', t)); sys.exit()
t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', t, flags=re.S | re.I)
t = html.unescape(re.sub(r'<[^>]+>', ' ', t))
t = re.sub(r'\s+', ' ', t)
open(dst, 'w').write(t)
