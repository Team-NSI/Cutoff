"""Actual-data engineering diagnostics with source attribution."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import geopandas as gpd
from shapely.geometry import Point, box


def make_network_previews(graph,cells,area,boundary,folder):
    folder.mkdir(parents=True,exist_ok=True)
    roads = gpd.GeoSeries([d['geometry'] for *_,d in graph.edges(keys=True,data=True)],crs=3067)
    points = gpd.GeoSeries([Point(d['x'],d['y']) for n,d in graph.nodes(data=True)],crs=3067)
    for name in ('network_topology','population_associations','network_boundary','association_distances'):
        fig,ax = plt.subplots(figsize=(9,8))
        if name == 'association_distances':
            ax.hist(cells.association_distance_m.dropna(),bins=25,color='#386ea8')
            ax.axvline(float(cells.maximum_distance_m.iloc[0]),color='#aa2943',label='Selected engineering threshold')
            ax.set_xlabel('Nearest-node distance (m)'); ax.set_ylabel('Included native cells'); ax.legend()
        else:
            roads.plot(ax=ax,color='#557584',linewidth=0.8)
            gpd.GeoSeries([area],crs=3067).boundary.plot(ax=ax,color='#a82d54',linestyle='--')
            if name == 'population_associations':
                display = cells.copy()
                threshold = float(cells.maximum_distance_m.iloc[0])
                display['Association'] = [f'Within {threshold:g} m; access unverified' if value else
                    f'Beyond {threshold:g} m; unassociated' for value in cells.associated_node_id.notna()]
                display.plot(ax=ax,column='Association',categorical=True,legend=True,alpha=.55,
                    legend_kwds={'fontsize':8,'loc':'upper right'})
                points.plot(ax=ax,color='#153959',markersize=4)
            elif name == 'network_boundary':
                gpd.GeoSeries([box(*boundary['graph_geometry_bounds'])],crs=3067).boundary.plot(ax=ax,color='#666666',linestyle=':')
                selected = {n['node_id'] for n in boundary['potential_boundary_adjacent_nodes']}
                gpd.GeoSeries([Point(d['x'],d['y']) for n,d in graph.nodes(data=True) if str(n) in selected],crs=3067).plot(ax=ax,color='#e38027',markersize=12)
                ax.legend(handles=[Line2D([],[],color='#a82d54',linestyle='--',label='Study boundary'),
                    Line2D([],[],color='#666666',linestyle=':',label='Road geometry envelope (proxy)'),
                    Line2D([],[],color='#e38027',marker='o',linestyle='',label='Potential boundary nodes; unverified')],fontsize=8)
            else:
                points.plot(ax=ax,color='#192f48',markersize=8)
            ax.set_xlabel('Easting — EPSG:3067 (m)'); ax.set_ylabel('Northing (m)'); ax.set_aspect('equal')
            ax.ticklabel_format(style='plain',useOffset=False)
        ax.set_title(name.replace('_',' ').capitalize()+' — baseline only')
        fig.text(.12,.025,'© OpenStreetMap contributors; GHSL 2020 / European Commission JRC (CC BY 4.0)\nEngineering diagnostics: proximity is not verified access; extract limits external alternatives.',fontsize=8)
        fig.subplots_adjust(bottom=.14,left=.17)
        fig.savefig(folder/(name+'.png'),dpi=150)
        plt.close(fig)
