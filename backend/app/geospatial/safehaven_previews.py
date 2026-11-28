"""Engineering plot of actual public source locations, never fictional shelter markers."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import geopandas as gpd
from backend.app.geospatial.study_area import load_scenario


def facility_preview(service,catalog,associations,path):
 source=service.get('road_features')
 roads=gpd.read_file(service.resolve_path(source.local_path),layer='physical_segments')
 features=[{'type':'Feature','geometry':{'type':'Point','coordinates':[f.longitude,f.latitude]},
  'properties':{'association_valid':associations[f.facility_id]['association_valid']}} for f in catalog.facilities]
 points=gpd.GeoDataFrame.from_features(features,crs=4326).to_crs(3067)
 fig,ax=plt.subplots(figsize=(10,8))
 roads.plot(ax=ax,color='#6d8190',linewidth=.8)
 gpd.GeoSeries([load_scenario(service.resolve_path('data/scenarios/hannes_2025.json')).study_area.geometry()],crs=3067).boundary.plot(ax=ax,color='#ad3974',linestyle='--')
 for valid,color in [(True,'#287895'),(False,'#b67d39')]:
  group=points[points.association_valid==valid]
  if not group.empty: group.plot(ax=ax,color=color,markersize=45,edgecolor='white',linewidth=.7)
 ax.legend(handles=[Line2D([],[],color='#287895',marker='o',linestyle='',label='Within association policy; physical entrance unverified'),
  Line2D([],[],color='#b67d39',marker='o',linestyle='',label='Unassociated; retained actual public source point'),
  Line2D([],[],color='#ad3974',linestyle='--',label='Actual 1 km study boundary')],fontsize=8,loc='lower left')
 ax.set_title('Published public indoor facilities — no verified emergency destinations\nLIPAS current listing; proximity is not access or shelter readiness',fontsize=10)
 ax.set_xlabel('Easting — EPSG:3067 (m)'); ax.set_ylabel('Northing (m)'); ax.ticklabel_format(style='plain',useOffset=False)
 fig.text(.1,.03,'LIPAS / University of Jyväskylä (CC BY 4.0); © OpenStreetMap contributors\nSource IDs at coincident points remain distinct. No entrances or connecting roads are invented.',fontsize=8)
 fig.subplots_adjust(left=.16,right=.97,top=.9,bottom=.15)
 fig.savefig(path,dpi=150); plt.close(fig)
