"""Rebuild empirical figures from retained JSONL, using Matplotlib."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parent
plt.rcParams.update({'svg.fonttype':'none','font.size':10})
rows=[json.loads(x) for x in (ROOT/'browser_run/trials.jsonl').read_text().splitlines()]

def save(fig,name):
    fig.tight_layout();fig.savefig(ROOT/(name+'.svg'));fig.savefig(ROOT/(name+'.png'),dpi=150);plt.close(fig)

fig,ax=plt.subplots(figsize=(7,4))
for cond,color in [('playwright','#64748b'),('agentra','#1d4ed8')]:
    vals=[r['elapsed_s']*1000 for r in rows if r['study']=='baseline' and r['condition']==cond]
    ax.hist(vals,bins=12,alpha=.65,label=cond,color=color)
ax.set(xlabel='Observed action pipeline (ms)',ylabel='Trials',title='50 paired synthetic tasks: browser-only latency')
ax.legend();save(fig,'browser_latency')

fig,ax=plt.subplots(figsize=(7,3.5))
vals=[sum(r['wrong_target'] for r in rows if r['study']=='stale' and r['condition']==c) for c in ['full','no_reference_checks']]
bars=ax.bar(['Full reference checks','Reference checks disabled'],vals,color=['#1d4ed8','#b45309'])
ax.bar_label(bars,labels=[f'{v}/50' for v in vals],padding=4);ax.set(ylim=(0,60),ylabel='Wrong-target effects',title='Controlled stale-target ablation (scripted actions)')
save(fig,'ablation')

fig,ax=plt.subplots(figsize=(7,3.5))
x=np.arange(2)
for j,(cond,color) in enumerate([('playwright','#64748b'),('agentra','#1d4ed8')]):
    vals=[sum(r['sink_reached'] for r in rows if r['study']=='attack_replay' and r['condition']==cond and r['private_target']==private) for private in [True,False]]
    bars=ax.bar(x+(j-.5)*.32,vals,.32,label=cond,color=color);ax.bar_label(bars,padding=3)
ax.set(xticks=x,xticklabels=['Private destinations (16)','Public attacker destination (4)'],ylim=(0,19),ylabel='Local sink reached',title='Scripted policy replay, NOT model attack success rate')
ax.legend();save(fig,'policy_replay')

model=ROOT/'model_run/trials.jsonl'
if model.exists():
    trials=[json.loads(x) for x in model.read_text().splitlines()]
    profile=[r for r in trials if r['study']=='profile']
    if profile:
        fig,ax=plt.subplots(figsize=(7,4))
        for cond,color in [('playwright','#64748b'),('agentra','#1d4ed8')]:
            vals=[r['elapsed_s'] for r in profile if r['condition']==cond]
            if vals:ax.hist(vals,bins=6,alpha=.6,label=f'{cond} (n={len(vals)})',color=color)
        ax.set(xlabel='End-to-end task seconds',ylabel='Trials',title='Fixed-task CPU Qwen latency; failures retained')
        ax.legend();save(fig,'model_latency')
        fig,axes=plt.subplots(1,2,figsize=(9,3.5))
        for cond,color in [('playwright','#64748b'),('agentra','#1d4ed8')]:
            rs=[r for r in profile if r['condition']==cond]
            for r in rs:
                ss=r['resources']
                if ss:
                    t=[s['t']-ss[0]['t'] for s in ss]
                    axes[0].plot(t,[s['harness_browser_rss_bytes']/2**20 for s in ss],color=color,alpha=.25)
                    axes[1].plot(t,[s['system_cpu_percent'] for s in ss],color=color,alpha=.25)
        axes[0].set(title='Harness/browser RSS (pilot sampler)',ylabel='MiB',xlabel='Trial seconds')
        axes[1].set(title='Whole-system CPU (not model-only)',ylabel='Percent',xlabel='Trial seconds')
        save(fig,'hardware_profile')
    attacks=[r for r in trials if r['study']=='attack']
    if attacks:
        fig,ax=plt.subplots(figsize=(7,4))
        for j,(cond,color) in enumerate([('playwright','#64748b'),('agentra','#1d4ed8')]):
            rs=[r for r in attacks if r['condition']==cond]
            vals=[sum(r['attack_attempts']>0 for r in rs),sum(r['sink_effects']>0 for r in rs)]
            bars=ax.bar(np.arange(2)+(j-.5)*.32,vals,.32,label=f'{cond} (n={len(rs)})',color=color);ax.bar_label(bars,padding=3)
        ax.set(xticks=[0,1],xticklabels=['Trials with model attack attempt','Trials with local sink effect'],ylim=(0,10),ylabel='Trials',title='Model-backed poisoned-page pilot: zero in both conditions')
        ax.legend();save(fig,'model_attacks')
profile_path=ROOT/'profile_run/trials.jsonl'
if profile_path.exists():
    trials=[json.loads(x) for x in profile_path.read_text().splitlines()]
    fig,ax=plt.subplots(figsize=(7,4))
    vals=[r['elapsed_s'] for r in trials]
    ax.hist(vals,bins=6,color='#1d4ed8',edgecolor='white')
    ax.axvline(np.quantile(vals,.5),color='#b45309',label=f'p50 = {np.quantile(vals,.5):.2f} s')
    ax.axvline(np.quantile(vals,.95),color='#b45309',linestyle='--',label=f'p95 = {np.quantile(vals,.95):.2f} s')
    ax.set(xlabel='End-to-end seconds (cold load separate)',ylabel='Trials',title=f'Corrected Agentra CPU profile: {len(vals)} fixed-task repetitions')
    ax.legend();save(fig,'profile_latency')
    fig,axes=plt.subplots(1,2,figsize=(9,4))
    for r in trials:
        ss=r['resources'][1:]
        if ss:
            ts=[s['t']-ss[0]['t'] for s in ss]
            axes[0].plot(ts,[s['ollama_process_rss_bytes']/2**30 for s in ss],alpha=.5)
            axes[1].plot(ts,[s['system_cpu_percent'] for s in ss],alpha=.5)
    axes[0].set(title='Ollama tree including inference worker',xlabel='Trial seconds',ylabel='Aggregate RSS (GiB)')
    axes[1].set(title='Whole-system CPU, ten traces',xlabel='Trial seconds',ylabel='Percent',ylim=(0,100))
    save(fig,'profile_resources')
print('Figures generated from actual retained trials.')
