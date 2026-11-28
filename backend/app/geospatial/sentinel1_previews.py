"""Labeled scientific previews from acquired arrays; no map/damage classification."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def make_previews(directory,before,after,delta,overlap):
    names=[];display={}
    def draw(name,data,cmap,low,high,title,unit):
        fig,ax=plt.subplots(figsize=(7,6));palette=plt.get_cmap(cmap).with_extremes(bad='#ff00ff')
        im=ax.imshow(np.ma.masked_invalid(data),cmap=palette,vmin=low,vmax=high)
        fig.colorbar(im,ax=ax,label=unit)
        exclusion='black = excluded; white = valid' if name=='valid_overlap.png' else 'magenta = excluded'
        ax.set_title('Pirkkala • Sentinel-1A\n'+title+'\nExploratory observation • '+exclusion)
        ax.set_xlabel('EPSG:3067 grid column (10 m spacing)');ax.set_ylabel('Grid row')
        fig.tight_layout();fig.savefig(directory/name,dpi=125);plt.close(fig);names.append(name)
    for index,pol in enumerate(['VV','VH']):
        values=np.concatenate([before[index].ravel(),after[index].ravel()]);values=values[np.isfinite(values)]
        low,high=np.percentile(values,[2,98]);high=max(float(high),float(low)+1e-6)
        display[pol]={'before_after_db_range':[float(low),high]}
        draw(f'before_{pol.lower()}.png',before[index],'gray',low,high,f'{pol} • 17 Dec 2025 04:41:58 UTC','Gamma0 terrain backscatter (dB)')
        draw(f'after_{pol.lower()}.png',after[index],'gray',low,high,f'{pol} • 29 Dec 2025 04:41:56 UTC','Gamma0 terrain backscatter (dB)')
        limit=max(float(np.nanpercentile(np.abs(delta[index]),98)),1e-6);display[pol]['delta_db_range']=[-limit,limit]
        draw(f'delta_{pol.lower()}.png',delta[index],'RdBu_r',-limit,limit,f'{pol} • 17 → 29 Dec 2025 • not confirmed damage','After − before backscatter (dB)')
    draw('valid_overlap.png',overlap.astype(float),'gray',0,1,'VV/VH • 17 → 29 Dec 2025 validity','Joint VV/VH overlap: 1 = valid, 0 = excluded')
    return names,display
