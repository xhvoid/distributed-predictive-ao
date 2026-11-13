"""Render the checked-in pilot's acquisition geometry and paired optical-path errors."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / 'docs/figures'
TEAL = '#116c67'
INK = '#202b30'
GRAY = '#6a7379'
LABELS = {
    'main':'Main only','ground_null':'Exterior null · 65 m','in_pupil':'In-pupil · 18.5 m',
    'uniform':'Uniform ring · 20.2 m','narrow':'Narrow sector · 36°',
    'wide':'Wide sector · 110°','two_rings':'Two sectors · 4 + 4',
    'radius_shift':'Radius shift · 23.6 m','direction_error':'Heading offset · +60°'}


def layouts(data):
    fig, axes = plt.subplots(3,3,figsize=(8.4,8.9),sharex=True,sharey=True)
    for ax,(name,arm) in zip(axes.flat,data['arms'].items()):
        ax.add_patch(Circle((0,0),58.5,fc='#f2f1ed',ec='#9e9992',lw=.7))
        ax.add_patch(Circle((0,0),46.5,fill=False,ec='#a49e96',lw=.6,ls='--'))
        ax.add_patch(Circle((0,0),19.5,fc='white',ec=INK,lw=1.0))
        # In the t=0 screen frame the future pupil is shifted upwind by v*tau.
        ax.add_patch(Circle((0,-5),19.5,fill=False,ec=TEAL,lw=1.1,ls='--'))
        for x,y,_ in arm['station_centres_m'].values():
            ax.add_patch(Circle((x,y),.25,fc=TEAL,ec=TEAL,lw=.3))
            ax.plot(x,y,'o',mfc='none',mec=TEAL,ms=4.2,mew=1)
        ax.set(xlim=(-70,70),ylim=(-70,70),aspect='equal',xticks=[-50,0,50],yticks=[-50,0,50])
        ax.set_title(LABELS[name],loc='left',fontsize=10)
        ax.tick_params(labelsize=8,length=2.5,color=GRAY)
        for side in ('top','right'): ax.spines[side].set_visible(False)
        for side in ('left','bottom'): ax.spines[side].set_color('#c4c9cb')
    for ax in axes[:,0]: ax.set_ylabel('North (m)',fontsize=9)
    for ax in axes[-1,:]: ax.set_xlabel('East (m)',fontsize=9)
    ax=axes[0,0]
    ax.annotate('Wind to N',xy=(45,36),xytext=(45,-20),ha='center',fontsize=8,
                arrowprops={'arrowstyle':'->','color':INK,'lw':1},color=INK)
    fig.suptitle('Ground-layer sampling by the fixed layouts',fontsize=15,x=.07,y=.977,ha='left',fontweight='semibold')
    fig.text(.07,.94,'Zenith, 10 m/s north. Each circle uses the same scale and axes.',fontsize=10)
    handles=[Line2D([],[],color=INK,label='Main pupil at issue'),
             Line2D([],[],color=TEAL,ls='--',label='500 ms target traced back to issue'),
             Line2D([],[],marker='o',mfc='none',mec=TEAL,ls='none',label='Auxiliary footprint centre'),
             Patch(facecolor='#f2f1ed',edgecolor='#9e9992',label='ELT building exclusion, R = 58.5 m'),
             Line2D([],[],color='#a49e96',ls='--',label='Enclosure, R = 46.5 m')]
    fig.legend(handles=handles,loc='lower left',bbox_to_anchor=(.065,.026),ncols=2,frameon=False,fontsize=8.4)
    fig.text(.07,.018,'A helper samples a 0.5 m disk. Open markers enlarge its centre for visibility. Interior layouts are virtual controls.',fontsize=8.2)
    fig.subplots_adjust(left=.09,right=.97,bottom=.16,top=.886,hspace=.32,wspace=.18)
    fig.savefig(FIGURES/'fixed-sector-pilot.png',dpi=190,facecolor='white')
    plt.close(fig)


def errors(data):
    fig,axes=plt.subplots(1,2,figsize=(8.4,4.4))
    arms=data['arms']
    leads=data['profile']['leads_ms']
    styles={'main':(INK,'-','o'),'in_pupil':(GRAY,'--','x'),
            'uniform':('#708780',':','s'),'narrow':(TEAL,'-','D')}
    for ax,region,title in zip(axes,['whole','incoming'],['Whole main pupil','Newly entering region']):
        for name,(color,ls,marker) in styles.items():
            vals=[arms[name]['leads'][str(l)][region]['rmse_nm'] for l in leads]
            ax.plot(leads,vals,color=color,ls=ls,marker=marker,ms=4,lw=1.4,label=LABELS[name])
        ax.set_title(title,fontsize=11,loc='left')
        ax.set_xlabel('Look-ahead (ms)')
        ax.set_ylabel('Piston-removed OPD RMSE (nm)')
        ax.set_xticks([10,100,250,500])
        ax.set_ylim(0,85)
        ax.grid(axis='y',color='#e5e8e7',lw=.7)
        for s in ('top','right'): ax.spines[s].set_visible(False)
    fig.legend(*axes[0].get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.5,.095),
               ncols=4,fontsize=8.3,frameon=False)
    fig.text(.075,.95,'The sector advantage depends on lead and scored region',fontsize=14,weight='semibold')
    fig.text(.075,.046,'256 paired synthetic episodes; one population LMMSE estimator per geometry and lead target.',fontsize=8.7)
    fig.text(.075,.012,'Curves show pooled RMS. Pointwise 95% paired intervals on MSE gains and all nine arms are in the results JSON.',fontsize=8.7)
    fig.subplots_adjust(left=.085,right=.98,top=.84,bottom=.31,wspace=.32)
    fig.savefig(FIGURES/'fixed-sector-errors.png',dpi=190,facecolor='white')
    plt.close(fig)


if __name__=='__main__':
    data=json.loads(Path(__file__).with_name('fixed_sector_results.json').read_text())
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'text.color':INK,
                         'axes.labelcolor':INK,'axes.titlecolor':INK,'axes.edgecolor':'#b3bbbc'})
    layouts(data)
    errors(data)
