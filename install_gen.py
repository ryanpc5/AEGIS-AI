from pathlib import Path
import shutil
p=Path('app.py'); t=Path('templates/index.html'); code=p.read_text(); html=t.read_text(); marker='if __name__ == "__main__":'
if 'register_problem_routes(' not in code or marker not in code or '</nav>' not in html: raise SystemExit('Expected Step 16 layout not found; no changes made.')
if 'register_generative_routes(' not in code:
    shutil.copy2(p,'app.py.gen-backup'); p.write_text(code.replace(marker,'from core.generative_web import register_generative_routes\nregister_generative_routes(app, authenticated, operation_lock)\n\n'+marker,1))
if 'href="/generative"' not in html:
    shutil.copy2(t,'templates/index.html.gen-backup'); t.write_text(html.replace('</nav>','<a href="/generative">Generative Intelligence</a>\n</nav>',1))
g=Path('.gitignore'); old=g.read_text() if g.exists() else ''
if 'data/generative/' not in old: g.write_text(old+'\n# Private generative data\ndata/generative/\n*.gen-backup\n')
print('Integration installed.')
