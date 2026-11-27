import re, sys
# 사용: python3 build.py <tokens.py css 결과 폴더(light.css, dark.css)> <저장소 루트>
# light.css·dark.css는 tokens.py css (--input theme=dark) 로 만듭니다. 원천은 design/mockup/src.html.
SP, REPO = sys.argv[1], sys.argv[2]
src = open(f'{REPO}/design/mockup/src.html', encoding='utf-8').read()
def parse(path):
    d = {}
    for m in re.finditer(r'^\s*--([a-z0-9-]+):\s*(.+?);\s*$', open(path, encoding='utf-8').read(), re.M): d[m.group(1)] = m.group(2)
    return d
L, D = parse(f'{SP}/light.css'), parse(f'{SP}/dark.css')
used = set(re.findall(r'var\(--([a-z0-9-]+)', src)) | set(re.findall(r"'--([a-z0-9-]+)'", src))
need, todo = set(), list(used)
while todo:
    n = todo.pop()
    if n in need or n not in L: continue
    need.add(n); todo += re.findall(r'var\(--([a-z0-9-]+)', L[n] + D.get(n, ''))
need = sorted(need)
missing = sorted(u for u in used if u not in L and u not in ('font-sans','font-mono','r-box','r-panel','r-pill','tab-h'))
light = '\n'.join(f'  --{n}: {L[n]};' for n in need)
darkn = [n for n in need if D.get(n) != L[n]]
dark = '\n'.join(f'  --{n}: {D[n]};' for n in darkn)
tok = (f"/* tokens.py css 결과에서 이 페이지가 쓰는 것만 옮김 (light {len(need)}개, dark에서 바뀌는 {len(darkn)}개) */\n"
       f":root {{\n{light}\n}}\n@media (prefers-color-scheme: dark) {{ :root:not([data-theme=\"light\"]) {{\n{dark}\n  color-scheme: dark;\n}} }}\n"
       f":root[data-theme=\"dark\"] {{\n{dark}\n  color-scheme: dark;\n}}")
out = src.replace('/*TOKENS*/', tok)
open(f'{SP}/seoul-dashboard-mockup.html', 'w', encoding='utf-8').write(out)  # 아티팩트로 올리는 본문
title = re.search(r'<title>.*?</title>', out).group(0)
body = out.replace(title, '', 1)
full = ('<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        + title + '\n<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}[hidden]{display:none!important}img{max-width:100%}</style>\n'
        + '</head>\n<body>\n<!-- 09단계 목업. 원천: 이 파일. 색은 design/tokens.resolver.json에서 생성(build 스크립트), 예시 값만 담음 -->\n' + body + '\n</body>\n</html>\n')
open(f'{REPO}/design/mockup/index.html', 'w', encoding='utf-8').write(full)
print('tokens', len(need), 'dark', len(darkn), 'missing', missing)
