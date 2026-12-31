"""Create reviewable submission artifacts, validate them, and assemble a source ZIP."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from news_crossword.validation import validate
from news_crossword.runner import one_page

def package(out='output'):
    out=ROOT/out; target=ROOT/'submission'; target.mkdir(exist_ok=True)
    report=json.loads((out/'evaluation.json').read_text(encoding='utf-8'))
    copied=[]
    for i in range(1,4):
        source=out/'final'/f'final-{i}.json'
        validate(json.loads(source.read_text(encoding='utf-8')))
        shutil.copy2(source,target/source.name); copied.append(source.name)
    for name in ('improvement_log.json','improvement_log.md','evaluation.json','creator_state.json'):
        shutil.copy2(out/name,target/name); copied.append(name)
    for name in ('run_configuration.json','robustness_report.json','robustness_report.md'):
        if (out/name).exists(): shutil.copy2(out/name,target/name); copied.append(name)
    robustness=json.loads((out/'robustness_report.json').read_text(encoding='utf-8')) if (out/'robustness_report.json').exists() else None
    (target/'one_page.md').write_text(one_page(report,robustness),encoding='utf-8'); copied.append('one_page.md')
    for folder in ('training','baseline','checkpoints','audit'):
        dest=target/folder; dest.mkdir(exist_ok=True)
        for source in (out/folder).glob('*.json'): shutil.copy2(source,dest/source.name)
    # The audited sentence is fingerprinted; avoid duplicating publisher text in evidence logs.
    for path in (target/'audit').glob('*.json'):
        data=json.loads(path.read_text(encoding='utf-8'))
        for info in data.get('words',{}).values():
            evidence=info.pop('evidence',None)
            if evidence is not None: info['evidence_sha256']=hashlib.sha256(evidence.encode()).hexdigest()
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    from render_report import render
    try:
        render(target/'one_page.md',target/'one_page.pdf'); copied.append('one_page.pdf')
    except ImportError:
        print('Optional PDF skipped: install reportlab; one_page.md is available.')
    checks={p.relative_to(target).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in target.rglob('*') if p.is_file() and p.name not in {'SHA256SUMS.json','README.md'}}
    (target/'SHA256SUMS.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf-8')
    (target/'README.md').write_text(f'''# Submission files

Prepared for **Karishma Jethwani**. Final news dates: {', '.join(report['final_dates'])}.

This run checked the previous-day rule for **{report['submission_date']}**. On a later submission date, regenerate final puzzles with that date's previous-day news.

Attach `final-1.json`, `final-2.json`, `final-3.json`, `improvement_log.json`, and `one_page.pdf`. Include the published GitHub repository URL in the email. Draft and checklist are in `docs/`.

`training/`, `baseline/`, `audit/`, `checkpoints/`, and `evaluation.json` provide supporting evidence. `creator_state.json` is the frozen round-5 creator. Raw publisher article text is excluded; collection URLs are in the repository's source manifest. Source evidence in packaged audits is fingerprinted to avoid redistributing article bodies. All puzzle JSON files include actual plays.
''',encoding='utf-8')
    archive=ROOT/'dubdub-crossword-Karishma-Jethwani.zip'
    attachments=ROOT/'submission-attachments-Karishma-Jethwani.zip'
    required=['final-1.json','final-2.json','final-3.json','improvement_log.json','one_page.pdf']
    with zipfile.ZipFile(attachments,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name in required:
            if not (target/name).exists(): raise ValueError('Missing required attachment: '+name)
            z.write(target/name,name)
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for folder in ('news_crossword','scripts','tests','data','assignment','docs','submission','.github','demo'):
            directory=ROOT/folder
            if directory.exists():
                for path in sorted(directory.rglob('*')):
                    if path.is_file() and '__pycache__' not in path.parts: z.write(path,path.relative_to(ROOT))
        for name in ('README.md','.gitignore','.gitattributes','pyproject.toml','requirements-report.txt','demo.py'):
            if (ROOT/name).exists(): z.write(ROOT/name,name)
    print('Validated submission:',', '.join(copied))
    print('Source + deliverables:',archive)
    print('Five required email attachments:',attachments)

if __name__=='__main__': package(sys.argv[1] if len(sys.argv)>1 else 'output')
