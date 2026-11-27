import nbformat, time, sys
from nbclient import NotebookClient
src, dst = sys.argv[1], sys.argv[2]
nb=nbformat.read(src,as_version=4); t=time.time()
c=NotebookClient(nb,timeout=600,kernel_name='python3',resources={'metadata':{'path':'.'}})
try:
    c.execute(); print('OK',round(time.time()-t,1),'s')
except Exception as e:
    print('FAILED:',str(e)[-2500:])
nbformat.write(nb,dst)
for i,cell in enumerate(nb.cells):
    if cell.cell_type=='code':
        for o in cell.get('outputs',[]):
            if o.output_type=='stream' and i>=20: print(f'[{i}]',o.text.strip()[:400])
