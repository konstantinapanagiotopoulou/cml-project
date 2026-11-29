"""Generate the paper's causal-network architecture schematic."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': 'DejaVu Sans Mono', 'mathtext.fontset': 'dejavusans', 'font.size': 11})
fig, ax = plt.subplots(figsize=(12, 9))
ax.set(xlim=(0, 12), ylim=(0, 10))
ax.axis('off')
ink, blue, blush, edge = '#273444', '#1455ff', '#fcf3f3', '#c99292'

def box(x, y, w, h, text, fill='white', border=ink, fs=12):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.03,rounding_size=0.12',facecolor=fill,edgecolor=border,linewidth=1.2,zorder=3))
    ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=fs,color=ink,zorder=4)

def arrow(points, dashed=False, color=ink):
    xs,ys=zip(*points)
    ax.plot(xs[:-1],ys[:-1],color=color,lw=1.2,ls='--' if dashed else '-',zorder=1)
    ax.annotate('',xy=points[-1],xytext=points[-2],arrowprops={'arrowstyle':'->','color':color,'lw':1.2,'linestyle':'--' if dashed else '-'},zorder=2)

def title(y, letter, text):
    ax.text(.15,y,letter,color=blue,fontsize=17,weight='bold',va='center')
    ax.text(.65,y,text,fontsize=13,weight='bold',color=ink,va='center')

def heads(base, start):
    for y,t in [(base+.7,0),(base-.7,1)]:
        box(5.25,y-.31,1.55,.62,f'Outcome head {t}',blush,edge,10)
        box(7.45,y-.31,1.1,.62,rf'$\hat{{\mu}}_{t}(X)$')
        arrow([(start,base),(4.85,base),(4.85,y),(5.22,y)])
        arrow([(6.83,y),(7.42,y)])
    box(9.6,base-.37,1.75,.74,r'$\hat{\tau}(X)$', '#edf2ff',blue,14)
    for y in [base+.7,base-.7]:
        arrow([(8.58,y),(9.05,y),(9.05,base),(9.57,base)],True)
    ax.text(10.48,base-.69,'Difference of outcomes',ha='center',fontsize=8.5,color=ink)

# A: independent outcome networks.
title(9.55,'A','Separate outcome networks (T-learner)')
base=8.35
box(.55,base-1.0,.7,2.0,r'$X$','#edf2ff',blue,16)
for y,t in [(base+.7,0),(base-.7,1)]:
    box(2.0,y-.31,4.8,.62,f'Independent outcome network {t}',blush,edge,11)
    arrow([(1.28,y),(1.97,y)])
    box(7.45,y-.31,1.1,.62,rf'$\hat{{\mu}}_{t}(X)$')
    arrow([(6.83,y),(7.42,y)])
box(9.6,base-.37,1.75,.74,r'$\hat{\tau}(X)$','#edf2ff',blue,14)
for y in [base+.7,base-.7]:
    arrow([(8.58,y),(9.05,y),(9.05,base),(9.57,base)],True)
ax.text(10.48,base-.69,'Difference of outcomes',ha='center',fontsize=8.5,color=ink)

# B: shared representation with treatment-specific outcome heads.
title(6.65,'B','Shared representation (TARNet)')
base=5.45
box(.55,base-1,.7,2,r'$X$','#edf2ff',blue,16)
box(2,base-1,2.1,2,'Shared\nrepresentation\n'+r'$\Phi(X)$',blush,edge,12)
arrow([(1.28,base),(1.97,base)])
heads(base,4.13)

# C: treatment prediction is trained jointly with outcome prediction.
title(3.7,'C','Shared representation with treatment prediction (Dragonnet)')
base=2.5
box(.55,base-1,.7,2,r'$X$','#edf2ff',blue,16)
box(2,base-1,2.1,2,'Shared\nrepresentation\n'+r'$\Phi(X)$',blush,edge,12)
arrow([(1.28,base),(1.97,base)])
heads(base,4.13)
box(5.25,.45,1.55,.62,'Treatment head',blush,edge,9.5)
box(7.45,.45,1.1,.62,r'$\hat{e}(X)$')
arrow([(4.13,base),(4.55,base),(4.55,.76),(5.22,.76)])
arrow([(6.83,.76),(7.42,.76)])
ax.text(9.1,.76,'Joint treatment-prediction loss',fontsize=9,va='center',color=ink)
for y in [6.95,4.0]:
    ax.plot([.15,11.7],[y,y],color='#e0e4eb',lw=.8)
fig.subplots_adjust(left=.015,right=.99,bottom=.02,top=.99)
for ext in ['svg','pdf','png']:
    fig.savefig(OUT/f'causal-network-architectures.{ext}',dpi=220,facecolor='white')