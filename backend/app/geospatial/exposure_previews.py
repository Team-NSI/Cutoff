"""Actual exposure diagnostics with fixed relative classes and explicit interpretation."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import geopandas as gpd
import numpy as np
import pandas as pd

COLORS={'valid_zero':'#bbbbbb','relative_lower':'#a6cee3','relative_middle':'#3986b6',
    'relative_upper':'#593b8f','relative_uniform_positive':'#3986b6',
    'positive_without_positive_reference':'#d3b176','unavailable':'#333333'}


def make_exposure_previews(scored,summaries,sensitivity,reference,study,config,folder):
    folder.mkdir(parents=True,exist_ok=True)
    peak=reference['reference_timestamp_utc']
    label=f'Wind–vegetation model {config.model_version} | peak observation {peak} | {config.road_buffer_metres} m buffer / {config.wind_reference_mps:g} m/s reference'
    attribution='© OpenStreetMap contributors; Copernicus TCD 2018 / EEA; FMI observations 2025; Luke MS-NFI 2023'
    def context(ax):
        scored.geometry.plot(ax=ax,color='#78848d',linewidth=.5)
        gpd.GeoSeries([study],crs=3067).boundary.plot(ax=ax,color='#ab4070',linestyle='--',linewidth=1)
        ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
        ax.set_xlabel(''); ax.set_ylabel(''); ax.set_title('Actual study context',fontsize=8)
    def finish(fig,name):
        fig.suptitle(label,fontsize=9,y=.98)
        fig.text(.07,.045,attribution+'\nRelative exposure only — NOT failure probability, tree-fall probability or observed damage.\nDashed pink outline: actual 1 km study boundary. One contextual station; gust direction unknown.',fontsize=8)
        fig.savefig(folder/name,dpi=150)
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(11,8)); fig.subplots_adjust(left=.16,right=.75,bottom=.2,top=.9)
    for name,group in scored.groupby('relative_exposure_class',sort=True):
        group.plot(ax=ax,color=COLORS[name],linewidth=2)
    gpd.GeoSeries([study],crs=3067).boundary.plot(ax=ax,color='#ab4070',linestyle='--')
    ax.set_title('Peak-event relative wind–vegetation exposure')
    ax.set_xlabel('Easting — EPSG:3067 (m)'); ax.set_ylabel('Northing (m)')
    ax.ticklabel_format(style='plain',useOffset=False)
    handles=[Line2D([],[],color=COLORS[c],linewidth=3,label=c.replace('_',' ')) for c in sorted(scored.relative_exposure_class.unique())]
    handles.append(Line2D([],[],color='#ab4070',linestyle='--',label='Study boundary'))
    ax.legend(handles=handles,loc='upper left',bbox_to_anchor=(1.01,1),fontsize=8,title='Relative study-network classes')
    finish(fig,'road_exposure_map.png')
    fig=plt.figure(figsize=(11,8)); ax=fig.add_axes([.09,.25,.61,.6]); inset=fig.add_axes([.76,.48,.2,.3]); context(inset)
    ax.hist(scored.exposure_index.dropna(),bins=25,color='#3986b6')
    for i,boundary in enumerate(reference['boundaries']): ax.axvline(boundary,color='#593b8f',linestyle=['--',':'][i],label=f'Fixed boundary {boundary:.3f}')
    ax.set_xlabel('Relative exposure index (0–100 scale)'); ax.set_ylabel('Physical segments'); ax.set_title('Actual peak-event score distribution'); ax.legend(fontsize=8)
    finish(fig,'exposure_distribution.png')
    fig=plt.figure(figsize=(11,8)); ax=fig.add_axes([.09,.25,.61,.6]); inset=fig.add_axes([.76,.48,.2,.3]); context(inset)
    times=pd.to_datetime([s['weather']['timestamp_utc'] for s in summaries],utc=True).tz_convert('Europe/Helsinki')
    ax.plot(times,[s['mean_exposure_index'] for s in summaries],label='Mean physical-segment index')
    ax.plot(times,[s['score_distribution'].get('maximum') for s in summaries],label='Maximum segment index',alpha=.8)
    ax.set_ylabel('Relative exposure index'); ax.set_xlabel('Actual observations — Europe/Helsinki'); ax.set_title('Historical event time series; fixed peak reference')
    ax.legend(fontsize=8); ax.tick_params(axis='x',rotation=25)
    finish(fig,'exposure_timeseries.png')
    fig=plt.figure(figsize=(11,8)); ax=fig.add_axes([.09,.25,.61,.6]); inset=fig.add_axes([.76,.48,.2,.3]); context(inset)
    widths=sorted({s['buffer_metres'] for s in sensitivity}); refs=sorted({s['wind_reference_mps'] for s in sensitivity})
    matrix=np.array([[next(s['mean_exposure_index'] for s in sensitivity if s['buffer_metres']==w and s['wind_reference_mps']==r) for r in refs] for w in widths],dtype=float)
    im=ax.imshow(matrix,cmap='Blues',aspect='auto',vmin=0)
    ax.set_xticks(range(len(refs)),[f'{r:g}' for r in refs]); ax.set_yticks(range(len(widths)),widths)
    ax.set_xlabel('Engineering wind normalization reference (m/s)'); ax.set_ylabel('Engineering buffer width (m)'); ax.set_title('Actual peak mean-index sensitivity')
    for i in range(len(widths)):
        for j in range(len(refs)): ax.text(j,i,f'{matrix[i,j]:.3f}',ha='center',va='center',color='black',bbox={'facecolor':'white','alpha':.7,'edgecolor':'none'})
    fig.colorbar(im,ax=ax,label='Mean relative exposure index',fraction=.05,pad=.04)
    finish(fig,'exposure_sensitivity.png')
