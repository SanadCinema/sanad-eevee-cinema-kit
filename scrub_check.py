"""Pre-publish privacy and secret scan. Exit code 1 (BLOCK) on any finding.
Generic patterns only, so the scanner itself never contains anyone's private details."""
import os
import re
import sys

SKIP_DIRS = {'.git', '__pycache__', 'fonts', 'node_modules', '.venv'}
BINARY = ('.gif', '.png', '.jpg', '.jpeg', '.mp4', '.ttf', '.otf', '.blend', '.hdr', '.exr', '.zip')
RULES = [
    ('personal email address', re.compile(r'[A-Za-z0-9._%+-]+@(?!example\.(?:com|org)|users\.noreply\.github\.com)[A-Za-z0-9-]+\.[A-Za-z.]{2,}')),
    ('local Windows user path', re.compile(r'[A-Za-z]:[\\/]+Users[\\/]+(?!Public[\\/]|<|\{|%)[^\\/\s"\'<>]+', re.I)),
    ('local home path', re.compile(r'/(?:home|Users)/(?!runner/|user/|you/|<)[a-z0-9_.-]+/', re.I)),
    ('private key block', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('API key or token', re.compile(r'\b(?:sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|xox[abp]-[A-Za-z0-9-]{10,}|hf_[A-Za-z0-9]{30,})')),
    ('password assignment', re.compile(r'(?i)\b(?:password|passwd|secret|api_key|apikey|token)\s*[:=]\s*["\'][^"\']{4,}["\']')),
]


def scan(root):
    findings = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            path = os.path.join(dp, fn)
            rel = os.path.relpath(path, root)
            if fn.lower().endswith(BINARY):
                continue
            try:
                text = open(path, encoding='utf-8').read()
            except (UnicodeDecodeError, OSError):
                findings.append((rel, 0, 'unreadable or binary file without an allowed extension', ''))
                continue
            for i, line in enumerate(text.splitlines(), 1):
                for label, rx in RULES:
                    m = rx.search(line)
                    if m:
                        findings.append((rel, i, label, m.group(0)[:60]))
    return findings


if __name__ == '__main__':
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    found = scan(root)
    for rel, line, label, hit in found:
        print('BLOCK %s:%d  %s  [%s]' % (rel, line, label, hit))
    print('scrub_check: %s (%d finding%s)' % ('BLOCK' if found else 'PASS', len(found), '' if len(found) == 1 else 's'))
    sys.exit(1 if found else 0)
