"""Engineering previews of computed real-data features, never risk maps."""
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd


def make_previews(edges, segments, population, weather, area, width, folder):
    folder.mkdir(parents=True, exist_ok=True)
    boundary = area.geometry()
    def map_figure(frame, column, title, legend, name, attribution, categorical=False, cmap="YlGn"):
        fig, ax = plt.subplots(figsize=(8, 7))
        linewidth = 1.8 if frame.geom_type.iloc[0] == "LineString" else 0.2
        if frame[column].notna().any():
            frame.plot(ax=ax, column=column, legend=True, categorical=categorical, cmap=cmap,
                missing_kwds={"color": "#999999", "label": "Unavailable"}, linewidth=linewidth)
        else:
            frame.plot(ax=ax, color="#999999", linewidth=linewidth)
            ax.text(.5, .97, "No valid observations available", transform=ax.transAxes, ha="center")
        if frame.geom_type.iloc[0] != "LineString":
            segments.plot(ax=ax, color="#42b9e0", linewidth=0.5)
        import geopandas as gpd
        gpd.GeoSeries([boundary], crs=area.metric_crs).boundary.plot(ax=ax, color="#b52f63", linestyle="--", linewidth=1)
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("Easting — EPSG:3067 (m)")
        ax.set_ylabel("Northing (m)")
        ax.xaxis.set_major_locator(MaxNLocator(5))
        ax.yaxis.set_major_locator(MaxNLocator(5))
        ax.set_aspect("equal")
        ax.text(.02, .02, "Dashed boundary: 1 km study area", transform=ax.transAxes,
                fontsize=7, bbox={"facecolor": "white", "alpha": .85, "edgecolor": "none"})
        fig.text(.08, .04, textwrap.fill(legend + " | " + attribution, 100), fontsize=7)
        fig.subplots_adjust(bottom=.19, left=.16, top=.9)
        fig.savefig(folder/name, dpi=150)
        plt.close(fig)
    map_figure(segments, "tree_mean", f"Road-buffer mean tree cover — {width} m buffer", "Mean %; gray = unavailable; not a hazard map",
        "road_tree_cover.png", "Contains modified Copernicus Land Monitoring Service information 2018 / EEA; FMI access; © OpenStreetMap contributors (2026 snapshot)")
    map_figure(segments, "height_mean", f"Available road-buffer mean stand height — {width} m buffer", "Mean metres; gray = no valid height samples",
        "road_forest_height.png", "©Natural Resources Institute Finland, 2023; The Multi-source National Forest Inventory Raster Maps of 2023; © OpenStreetMap contributors", cmap="viridis")
    map_figure(segments, "height_availability", "Forest-height availability along roads", "Native Luke exclusions remain missing; no height filling",
        "forest_height_availability.png", "©Natural Resources Institute Finland, 2023; The Multi-source National Forest Inventory Raster Maps of 2023; © OpenStreetMap contributors", categorical=True, cmap="Set2")
    included = population[population.included]
    map_figure(included, "population_estimate", "Native GHSL cells included by positive study-area overlap", "Estimated people per full native cell; complete cell polygons shown",
        "population_cells.png", "GHS-POP R2023A, epoch 2020, European Commission JRC (CC BY 4.0); © OpenStreetMap contributors", cmap="magma")
    frame = weather.copy()
    frame["time"] = pd.to_datetime(frame.timestamp, utc=True).dt.tz_convert("Europe/Helsinki")
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    for parameter, label, color in (("wg_10min", "Gust (m/s)", "#ba3450"), ("ws_10min", "Mean speed (m/s)", "#216aaa")):
        subset = frame[frame.parameter == parameter]
        axes[0].plot(subset.time, subset.value, label=label, color=color, linewidth=1)
    subset = frame[frame.parameter == "t2m"]
    axes[1].plot(subset.time, subset.value, color="#ca7534", linewidth=1)
    axes[1].set_ylabel("Temperature (°C)")
    snow = frame[frame.parameter == "snow_aws"]
    axes[2].plot(snow.time, snow.value, color="#587487")
    axes[2].set_ylabel("Snow depth (cm)")
    if not np.isfinite(snow.value).any():
        axes[2].set_yticks([])
        axes[2].set_facecolor("#f1f3f5")
        axes[2].text(.5, .5, "All snow-depth observations missing — no zero substitution", transform=axes[2].transAxes, ha="center")
    axes[0].legend(fontsize=8)
    axes[0].set_ylabel("Wind (m/s)")
    axes[0].set_title("Actual FMI station 101118 observations — historical replay, December 2025")
    axes[2].set_xlabel("Europe/Helsinki local time (UTC+02:00)")
    for ax in axes:
        ax.grid(alpha=.2)
    fig.autofmt_xdate()
    fig.text(.08, .025, "Finnish Meteorological Institute (CC BY 4.0). One station; ordinary wind direction is not gust direction.", fontsize=8)
    fig.subplots_adjust(bottom=.18, hspace=.15)
    fig.savefig(folder/"hannes_weather_timeseries.png", dpi=150)
    plt.close(fig)
