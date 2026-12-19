"""Generate the original geometric cover series used by both front ends."""
from math import cos, sin, pi
from pathlib import Path

palettes = [
    ('#ffab62','#ffedd2','#ff4926','#6f1432'),
    ('#15112d','#c4fbfc','#7753fc','#311585'),
    ('#dae2ff','#f8fcff','#517df2','#072774'),
    ('#cce885','#fcffdf','#307a5b','#071f21'),
    ('#ffcbdf','#fff8ba','#ef4691','#9f1947'),
    ('#212629','#ffffff','#e4fb97','#6c9172'),
    ('#ffeea5','#fffcdf','#fe8a17','#c51b08'),
    ('#c7f5e7','#fffdfa','#1891ab','#193e73'),
]
def cover(n):
 bg,hi,mid,lo=palettes[n]
 parts=[f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 300">
 <defs><radialGradient id="a" cx=".3" cy=".15" r=".85"><stop stop-color="{hi}"/><stop offset=".48" stop-color="{mid}"/><stop offset="1" stop-color="{lo}"/></radialGradient>
 <linearGradient id="b" x2="1" y2="1"><stop stop-color="{hi}"/><stop offset=".42" stop-color="{mid}"/><stop offset=".8" stop-color="{lo}"/><stop offset="1" stop-color="{mid}"/></linearGradient></defs>
 <rect width="480" height="300" fill="{bg}"/>''']
 if n in (0,5):
  for i in range(52):
   angle=i*360/52
   parts.append(f'<ellipse cx="310" cy="150" rx="95" ry="{30 if not n else 67}" fill="url(#b)" stroke="{hi}" stroke-width=".6" transform="rotate({angle:.2f} 240 150) rotate({i*3.46:.2f} 310 150)"/>')
 elif n in (1,6):
  for i in range(96):
   x=45+4.1*i
   y=150+55*sin((i/95*2-.1)*pi)
   parts.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="51" ry="99" transform="rotate({i*2.6+20:.1f} {x:.1f} {y:.1f})" stroke="url(#b)" stroke-width="2" fill="none"/>')
 elif n in (2,4):
  for i in range(64):
   a=i*2.4
   r=16*i**.5
   x=240+r*cos(a)*1.18
   y=150+r*sin(a)
   parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{11+i*.28:.1f}" fill="url(#a)"/>')
 else:
  for i in range(9):
   for j in range(9):
    h=57+47*cos(((i-4)**2+(j-4)**2)**.5*1.14)
    x,y=240+(i-j)*20,122+(i+j)*10-h
    parts.append(f'<g transform="translate({x} {y:.1f})"><path fill="{lo}" d="M-19 0v{h:.1f}l19 9 19-9V0Z"/><path fill="url(#b)" d="M-19 0v{h:.1f}l19 9V9Z"/><path fill="{hi}" stroke="{mid}" d="M-19 0 0-9 19 0 0 9Z"/></g>')
 if n in (4,5,6,7):parts.insert(1,'<g transform="translate(480 0) scale(-1 1)">');parts.append('</g>')
 return ''.join(parts)+'</svg>'
if __name__=='__main__':
 for root in ['docs/art','web/public/art']:
  Path(root).mkdir(parents=True,exist_ok=True)
  for n in range(8):Path(root,f'{n}.svg').write_text(cover(n))
