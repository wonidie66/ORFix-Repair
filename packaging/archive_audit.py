"""Inspect the completed PyInstaller EXE, without running it."""
import sys
from pathlib import Path
from qml_policy import forbidden, COMPAT_DLLS, parts, keep_translation, software_gl


def main():
    from PyInstaller.archive.readers import CArchiveReader
    exe = Path(sys.argv[1])
    report = Path(sys.argv[2])
    profile = sys.argv[3] if len(sys.argv) > 3 else 'slim2'
    if profile not in {'slim2','ultra'}: raise ValueError('unknown build profile')
    toc = CArchiveReader(str(exe)).toc
    lines = [f'EXE: {exe.name}', f'File size: {exe.stat().st_size / 1048576:.2f} MiB ({exe.stat().st_size} bytes)', f'Archive entries: {len(toc)}', 'Stored size / entry:']
    lines += [f'{v[1]/1048576:8.2f} MiB  {k}' for k,v in sorted(toc.items(),key=lambda kv:kv[1][1],reverse=True)]
    allowed = sorted(k for k in toc if parts(k) and parts(k)[-1] in COMPAT_DLLS and not forbidden(k))
    lines += ['', 'Allowed compatibility utility (not full 3D renderer):', *(allowed or ['None'])]
    bad = sorted(k for k in toc if forbidden(k) or not keep_translation(k) or (profile == 'ultra' and software_gl(k)))
    present = {'/'.join(parts(k)) for k in toc}
    required = {'ui/main.qml','ui/glassbutton.qml','ui/liquidglass.qml','ui/shaders/liquidglass.frag.qsb','knowledge/rules.json'}
    required |= {'pyside6/plugins/platforms/qwindows.dll','pyside6/plugins/platforms/qoffscreen.dll','pyside6/qml/qtquick/controls/basic/qmldir'}
    bad += ['Missing required entry: '+k for k in sorted(required-present)]
    if profile == 'slim2' and not any(software_gl(k) for k in toc):
        bad.append('Missing software OpenGL fallback in standard build')
    lines += ['', 'Build profile: '+profile]
    lines += ['', 'Forbidden component audit: '+('FAILED' if bad else 'PASS'), *bad]
    report.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(lines[1]); print(f'Archive report: {report}')
    if bad:
        print('\n'.join(bad)); return 2
    return 0

if __name__ == '__main__':
    sys.exit(main())
