"""Actual road geometry with explicitly labelled rehearsal availability."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import geopandas as gpd
from shapely.geometry import shape
from threading import RLock

_PLOT_LOCK=RLock()


def make_simulation_preview(layers,study_geometry,request,weather,output_path):
    # Matplotlib has shared process state; serialize rendering across API threads.
    with _PLOT_LOCK:
        _draw_preview(layers,study_geometry,request,weather,output_path)


def _draw_preview(layers,study_geometry,request,weather,output_path):
    fig,axes=plt.subplots(1,2,figsize=(13,7))
    for context,ax in zip(('baseline','scenario'),axes):
        features=layers[context+'_roads']['features']
        frame=gpd.GeoDataFrame.from_features(features,crs=4326).to_crs(3067)
        available=frame[frame.available_in_model]; unavailable=frame[~frame.available_in_model]
        if not available.empty: available.plot(ax=ax,color='#547c9d',linewidth=1.1)
        if not unavailable.empty: unavailable.plot(ax=ax,color='#db8c34',linewidth=2.5,linestyle='--')
        gpd.GeoSeries([study_geometry],crs=3067).boundary.plot(ax=ax,color='#a94477',linestyle=':',linewidth=1)
        route=layers[context+'_route']['features']
        if route and route[0]['geometry']:
            gpd.GeoSeries([shape(route[0]['geometry'])],crs=4326).to_crs(3067).plot(ax=ax,color='#35412f',linewidth=2)
        ax.set_title('Baseline model' if context=='baseline' else 'Scenario model — explicit exercise assumptions',fontsize=10)
        ax.set_xlabel('Easting — EPSG:3067 (m)'); ax.set_ylabel('Northing (m)')
        ax.ticklabel_format(style='plain',useOffset=False); ax.set_aspect('equal')
    axes[1].legend(handles=[Line2D([],[],color='#547c9d',label='Available within model; passability unverified'),
        Line2D([],[],color='#db8c34',linestyle='--',label='Hypothetically unavailable, if specified'),
        Line2D([],[],color='#a94477',linestyle=':',label='Actual 1 km study boundary')],fontsize=7,loc='lower left')
    fig.suptitle(f"Defensive rehearsal 1.0.0 | {request.scenario_type} | observed gust {weather['wind_gust_mps']} m/s at {weather['timestamp_utc']}",fontsize=10)
    fig.text(.06,.035,'© OpenStreetMap contributors; FMI contextual observations; Copernicus TCD 2018 / EEA; Luke MS-NFI 2023\nHypothetical availability is not historical damage. Routes are not guaranteed safe. External connectivity unverified.',fontsize=8)
    fig.subplots_adjust(left=.08,right=.98,bottom=.16,top=.89,wspace=.25)
    fig.savefig(output_path,dpi=150); plt.close(fig)
