"""Real GHSL cells and saved road assumptions, never invented impact regions."""
from threading import RLock
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import geopandas as gpd
from backend.app.geospatial.study_area import StudyArea

_LOCK=RLock()
COLORS={'modelled_accessibility_retained':'#74b3b0','modelled_accessibility_lost':'#bc6a44',
    'boundary_uncertain_impact':'#bea4d4','baseline_accessibility_unavailable':'#b8b4a6',
    'population_unassociated':'#dddddd','other_unavailable':'#555555'}


def make_impact_preview(layer,layers,simulation,path):
    with _LOCK:
        cells=gpd.GeoDataFrame.from_features(layer['features'],crs=4326).to_crs(3067)
        roads=gpd.GeoDataFrame.from_features(layers['scenario_roads']['features'],crs=4326).to_crs(3067)
        fig,ax=plt.subplots(figsize=(12,8))
        for category,group in cells.groupby('primary_impact_category'):
            group.plot(ax=ax,color=COLORS[category],edgecolor='white',linewidth=.2,alpha=.8)
        roads[roads.available_in_model].plot(ax=ax,color='#416480',linewidth=.6)
        unavailable=roads[~roads.available_in_model]
        if not unavailable.empty: unavailable.plot(ax=ax,color='#bd7030',linewidth=2,linestyle='--')
        # Reuse the actual saved study scenario, not generated community polygons.
        from backend.app.geospatial.study_area import load_scenario
        area=load_scenario().study_area.geometry()
        gpd.GeoSeries([area],crs=3067).boundary.plot(ax=ax,color='#a7376b',linestyle='--')
        nodes=gpd.GeoDataFrame.from_features(layers['component_nodes']['features'],crs=4326).to_crs(3067)
        boundary=set(simulation['boundary_uncertainty']['potential_boundary_node_ids'])
        selected=nodes[nodes.node_id.isin(boundary)]
        if not selected.empty: selected.plot(ax=ax,color='#6c4180',markersize=8)
        handles=[Patch(facecolor=COLORS[c],label=c.replace('_',' ')) for c in sorted(cells.primary_impact_category.unique())]
        handles+=[Line2D([],[],color='#416480',label='Roads available within model'),Line2D([],[],color='#bd7030',linestyle='--',label='Hypothetically unavailable roads, if supplied'),
            Line2D([],[],color='#6c4180',marker='o',linestyle='',label='Potential boundary nodes; external access unverified')]
        ax.legend(handles=handles,loc='upper left',bbox_to_anchor=(1.01,1),fontsize=7)
        ax.set_title(f"Hypothetical scenario population accessibility — {simulation['request']['scenario_id']}\nGHSL 2020 estimates | {simulation['request']['scenario_type']} | no observed isolation",fontsize=10)
        ax.set_xlabel('Easting — EPSG:3067 (m)'); ax.set_ylabel('Northing (m)'); ax.ticklabel_format(style='plain',useOffset=False)
        fig.text(.08,.03,'GHSL / European Commission JRC (CC BY 4.0); © OpenStreetMap contributors\nFull native-cell counts; association is proximity only. Scenario assumptions are hypothetical; no verified isolation or facility access.',fontsize=8)
        fig.subplots_adjust(left=.14,right=.67,bottom=.15,top=.9)
        fig.savefig(path,dpi=150); plt.close(fig)
