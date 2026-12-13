"""Open a .docx in headless LibreOffice, update all indexes (TOC, lists of figures/tables) and fields, export PDF.
Run with LibreOffice's own Python (it ships the uno module):
  <LibreOffice>/program/python.exe docs/final_report/to_pdf.py docs/final_report/Team01_FinalReport.docx \
      docs/final_report/Team01_FinalReport.pdf
A temporary LibreOffice profile is created next to this script (lo_profile/, git-ignored)."""
import os
import subprocess
import sys
import time

import uno
from com.sun.star.beans import PropertyValue

src, dst = (os.path.abspath(a) for a in sys.argv[1:3])
soffice = os.path.join(os.path.dirname(sys.executable), "soffice.exe")
profile = "file:///" + os.path.join(os.path.dirname(os.path.abspath(__file__)), "lo_profile").replace("\\", "/")
proc = subprocess.Popen([soffice, "--headless", "--invisible", "--norestore", f"-env:UserInstallation={profile}",
                         "--accept=socket,host=127.0.0.1,port=2083;urp;"])


def prop(n, v):
    p = PropertyValue(); p.Name, p.Value = n, v
    return p


ctx = uno.getComponentContext()
resolver = ctx.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", ctx)
for _ in range(60):
    try:
        remote = resolver.resolve("uno:socket,host=127.0.0.1,port=2083;urp;StarOffice.ComponentContext")
        break
    except Exception:
        time.sleep(1)
desktop = remote.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", remote)
doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(src), "_blank", 0, (prop("Hidden", True),))
doc.getTextFields().refresh()
for _ in range(2):  # second pass: page numbers settle after the indexes have their final length
    idx = doc.getDocumentIndexes()
    for i in range(idx.getCount()):
        idx.getByIndex(i).update()
    doc.refresh()
# Lists of figures and tables: no extra space between entries, 95% line height (keeps each list on as few pages as possible)
styles = {}
enum = doc.getText().createEnumeration()
while enum.hasMoreElements():
    par = enum.nextElement()
    if not par.supportsService("com.sun.star.text.Paragraph"):
        continue
    name = par.ParaStyleName
    if any(k in name.lower() for k in ("figure index", "table index", "illustration index", "table of figures")):
        par.ParaTopMargin, par.ParaBottomMargin = 0, 0
        ls = par.ParaLineSpacing
        ls.Mode, ls.Height = 0, 95  # proportional, 95%
        par.ParaLineSpacing = ls
        styles[name] = styles.get(name, 0) + 1
print("compacted list entries:", styles)
doc.refresh()
doc.storeToURL(uno.systemPathToFileUrl(dst), (prop("FilterName", "writer_pdf_Export"),))
doc.close(True)
try:
    desktop.terminate()
except Exception:
    pass
proc.wait(timeout=60)
print("saved", dst)
