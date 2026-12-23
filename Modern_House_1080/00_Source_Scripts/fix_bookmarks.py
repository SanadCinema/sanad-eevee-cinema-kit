import re,sys,zipfile,shutil
f=sys.argv[1]; z=zipfile.ZipFile(f); L=[(i,z.read(i)) for i in z.infolist() if not i.filename.endswith('/')]; z.close()
with zipfile.ZipFile(f+'.t','w',zipfile.ZIP_DEFLATED) as o:
    for i,b in L:
        if i.filename=='word/document.xml':
            s=b.decode(); n=[0,0]
            def r(k):
                def g(m): n[k]+=1; return re.sub(r'w:id="[^"]*"',f'w:id="{100+n[k]}"',m.group(0))
                return g
            s=re.sub(r'<w:bookmarkStart[^>]*>',r(0),s); s=re.sub(r'<w:bookmarkEnd[^>]*>',r(1),s); b=s.encode()
        o.writestr(i.filename,b)
shutil.move(f+'.t',f)
