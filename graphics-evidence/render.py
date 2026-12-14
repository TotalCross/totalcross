# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only
from pathlib import Path
def chart(name,title,labels,rows):
    h=115+len(rows)*70
    s=f'''<svg xmlns="http://www.w3.org/2000/svg" width="850" height="{h}" viewBox="0 0 850 {h}">
    <defs><pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="16" height="16" fill="#fff"/><path fill="#d5dae1" d="M0 0h8v8H0zM8 8h8v8H8z"/></pattern></defs>
    <rect width="850" height="{h}" fill="#101f33"/><g font-family="sans-serif" fill="white">
    <text x="22" y="33" font-size="21" font-weight="bold">{title}</text>'''
    for i,label in enumerate(labels):
        s+=f'<text x="{307+i*183}" y="66" font-size="15" fill="#9ad6ff">{label}</text>'
    for j,(label,vals) in enumerate(rows):
        y=80+j*70
        s+=f'<text x="22" y="{y+30}" font-size="16">{label}</text>'
        for i,a in enumerate(vals):
            x=307+i*183
            color='#e34226'
            if type(a)==tuple: a,color=a
            s+=f'<rect x="{x}" y="{y}" width="93" height="48" fill="url(#grid)"/><rect x="{x}" y="{y}" width="93" height="48" fill="{color}" opacity="{a/255}"/><text x="{x+102}" y="{y+30}" font-size="17">{a}</text>'
    s+=f'<text x="22" y="{h-13}" font-size="13" fill="#bacadd">Pixel illustration • 0–255 alpha • checkerboard indicates transparency • not a screenshot</text></g></svg>'
    Path(name+'.svg').write_text(s+'\n')
chart('gradient','Gradient fill on a transparent image',['Requested','Java 7.3.0','TCVM 7.3.0'],[('Left pie, opaque',[255,0,255]),('Right pie, opaque',[255,0,0]),('Polygon, half opacity',[128,0,255])])
chart('state','Next draw after a shading helper • Java',['Previous alpha','Requested','Observed'],[('fillShadedRect → fillRect',[255,128,255]),('Cylindric shade → drawRect',[64,128,192]),('fillShadedRect → fillRect',[64,0,64])])
chart('bands','Two-pixel bands advancing by one pixel',['First row','Second row','Third row'],[('Input alpha',[128]*3),('Source-over • overlap model',[128,192,192]),('Single coverage',[128]*3)])
chart('solid','Solid fill on a transparent image',['Requested','Java 7.3.0','TCVM 7.3.0'],[('fillRect',[0,0,255]),('fillCircle',[64,64,255]),('fillShadedRect',[128,128,255])])
chart('strokes','Opaque strokes • three neighboring pixels',['x = 31','x = 32','x = 33'],[('One rectangle • TCVM',[127,128,0]),('Adjacent rectangles • TCVM',[127,191,128]),('Adjacent rectangles • Java',[0,255,255])])
chart('blend','Red over opaque blue • reference model',['Blue before','SRC','SRC_OVER'],[(f'Red alpha {a}',[(255,'#0000ff'),(a,'#ff0000'),(255,f'#{a:02x}00{255-a:02x}')]) for a in [0,128,255]])
