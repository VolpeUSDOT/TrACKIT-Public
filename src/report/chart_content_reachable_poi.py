

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from matplotlib.ticker import StrMethodFormatter
import matplotlib.gridspec as gridspec
import seaborn as sns
import textwrap
import arcpy


from . import ChartContent
from pathlib import Path

try:
    from ..static_tools import helper_functions
except:
    import sys
    parent_dir = Path(__file__).resolve().parent.parent
    if str(parent_dir) not in sys.path:
        sys.path.insert(0, str(parent_dir))
    from static_tools import helper_functions




class ReachablePOICountByOrigin(ChartContent):
    title = "New POI Access Opportunities by Travel Time"
    key = "poicount_timeranges"
    BOXPLOT_VERSION = "boxplot" #each time block is a boxplot
    BOXPLOT_DENSITY_VERSION = "boxplot_density" #box plot with density
    DENSITY_VERSION = "density" #shows average with 1 standard deviation band
    LINE_VERSION = "line" #Each origin is a transparent line

    PLOT_VERSION = DENSITY_VERSION

    def render(self, pdf: PdfPages, report) -> None:
        sns.set_theme(style="white",
              palette="Set2",
              rc={"font.size": 10,
              "axes.labelsize": 10,
              "axes.titlesize": 10,
              "xtick.labelsize": 10,
              "ytick.labelsize": 10})
        self.palette = sns.color_palette("Set2")
        self.cut_off_min = 30
        self.time_interval = 5
        arcpy.AddMessage("Creating reachable POI plot.")
        self.create_plots(report, pdf)

    def create_plots(self, report,  pdfWriter: PdfPages):
        raw_colors = report.report_settings.get("colors_for_categories", [])
        base_colors = list(raw_colors.values()) if isinstance(raw_colors, dict) else list(raw_colors)
        base_poi_labels = report.settings_info.get("abbrevs_for_categories", {})
        pal = {pt: base_colors[i] if i < len(base_colors) else "#808080" for i, pt in enumerate(report.poi_types)}
        arcpy.AddMessage(f"Current Palette: {pal}")
        poi_relevant_nodes, poi_df = self.get_unique_poi_nodes_from_scenario(report, returnBoth=True)
        
        time_bins = list(range(0, self.cut_off_min+1, self.time_interval))
        time_bin_labels = [f"{time_bins[i-1]}-{time_bins[i]}" for i in range(1,len(time_bins))]
        time_bin_edges = time_bins.copy()
        time_bin_edges[-1] = np.nextafter(time_bin_edges[-1], np.inf)
        all_modes = []
        mode_order = []
        origins_by_mode = {}
        for mode in report.modes:
            mode_name = report.mode_to_name.get(mode, mode)
            mode_order.append(mode_name)
            _dm = self.load_distance_matrix_from_scenario(report.project_folder, report.scenario_name, mode, report.network_type)
            _dm["from"] = _dm["from"].astype(str)
            origins_by_mode[mode_name] = _dm["from"].dropna().unique().tolist()
            dest_cols_to_melt = ["from"] + list(set(_dm.columns).intersection(poi_relevant_nodes))
            _dm = _dm[dest_cols_to_melt]
            _dm.set_index("from", inplace=True)
            _dm = _dm / 60
            _dm_melt = _dm[np.isfinite(_dm)].melt(ignore_index=False).reset_index()
            _dm_melt.rename(columns={"variable":"matched_network_node_id", "value":"travel_time_min"}, inplace=True)
            _dm_melt["mode"] = mode_name
            all_modes.append(_dm_melt)
        _dm_melt = pd.concat(all_modes)

        
        
        poi_df["matched_network_node_id"] = poi_df["matched_network_node_id"].astype(str)
        _dm_melt["matched_network_node_id"] = _dm_melt["matched_network_node_id"].astype(str)
        result = poi_df.merge(_dm_melt[pd.notnull(_dm_melt["travel_time_min"])], on="matched_network_node_id", how="left")
        result = result[pd.notnull(result["from"])]
        result["travel_time_to_node_min"] = result["fft_walk"] / 60
        result["total_time_min"] =  result["travel_time_to_node_min"]+ result["travel_time_min"]
        poi_subset = result[result["total_time_min"] <= self.cut_off_min].groupby(["poi_id", "from", "poi_type", "mode"])["total_time_min"].min().reset_index()
        poi_subset["time_bin"] = pd.cut(poi_subset["total_time_min"], bins=time_bin_edges, labels=time_bin_labels, right=False)

        observed_counts = poi_subset.groupby(["from", "poi_type", "time_bin", "mode"], observed=True)["poi_id"].nunique().reset_index().rename(columns={"poi_id":"count"})
        count_index_frames = []

        # Generates a scaffold dataframe with one row per origin, poi_type, time bin, and mode in the order of modes in report.modes (mode_order)
        for mode in mode_order:
            if origins_by_mode.get(mode):
                count_index = pd.MultiIndex.from_product(
                    [origins_by_mode[mode], report.poi_types, time_bin_labels, [mode]],
                    names=["from", "poi_type", "time_bin", "mode"]
                )
                count_index_frames.append(pd.DataFrame(index=count_index).reset_index())

        #Joins observed counts data on to the scaffold (count_index_frames) substituting 0 where no data is available
        origin_poi_count_time_bin = pd.concat(count_index_frames, ignore_index=True).merge(
            observed_counts,
            on=["from", "poi_type", "time_bin", "mode"],
            how="left"
        )
        
        #substitutes out nan for 0
        origin_poi_count_time_bin["count"] = origin_poi_count_time_bin["count"].fillna(0)
        origin_poi_count_time_bin["time_bin"] = pd.Categorical(origin_poi_count_time_bin["time_bin"], categories=time_bin_labels, ordered=True)

        pages_poi_types = []
        alpha_poi_types = sorted(report.poi_types)
        if len(alpha_poi_types) <=5:
            pages_poi_types.append(alpha_poi_types)
        else:
            groups = 0
            while groups<len(report.poi_types):
                pages_poi_types.append(alpha_poi_types[groups:groups+5])
                groups += 5

        for page_pois in pages_poi_types:
            g = sns.FacetGrid(origin_poi_count_time_bin[origin_poi_count_time_bin["poi_type"].isin(page_pois)],
                              col="mode",
                              col_order=mode_order,
                              row="poi_type",
                              row_order=page_pois,
                              hue="poi_type",
                              palette=pal,
                              sharey=False,
                              gridspec_kws={"bottom": 0.20})

            ax_desc = g.figure.add_axes([0.10, 0.02, 0.80, 0.12])
            ax_desc.axis("off")
            if self.PLOT_VERSION == self.BOXPLOT_VERSION or self.PLOT_VERSION == self.BOXPLOT_DENSITY_VERSION:
                g.map_dataframe(sns.boxplot, x="time_bin", y="count", order=time_bin_labels)
            if self.PLOT_VERSION == self.DENSITY_VERSION or self.PLOT_VERSION == self.BOXPLOT_DENSITY_VERSION:
                g.map_dataframe(sns.lineplot, x="time_bin", y="count", estimator=np.median, errorbar=("pi",50))
            if self.PLOT_VERSION == self.LINE_VERSION:
                g.map_dataframe(sns.lineplot, x="time_bin", y="count", units="from", estimator=None, errorbar=None, alpha=.02)

    
            
            #ax_desc.text(.02, .90, self.title, ha='left', va='top', fontweight='bold')
            
            
            body = (
                "How many additional POIs become accessible within each travel time threshold? "
                "Each line represents the median count of additional POIs that become available within each travel time across all origins in the scenario. "
                "Peaks in the line can represent critical travel time windows at which additional POIs tend to become available to residents. "
                "Shading represents the 25th and 75th percentiles across origins. A narrow spread represents a similar access experience across origins; "
                "a wider spread represents a more disparate access experience across origins."
            )
            # wrapped_body = "\n".join(textwrap.wrap(body, width=105))
            
            # # 2. Assemble with MathText bold markers
            # desc_text = (
            #     + rf"$\mathbf{{{self.title}}}$"
            #     + f"\n"
            #     + wrapped_body
            # )
            # ax_desc.text(
            #                 0.02, 
            #                 0.90, 
            #                 desc_text, 
            #                 ha='left', 
            #                 va='top', 
            #                 fontsize=8, 
            #                 linespacing=1.3, 
            #                 transform=ax_desc.transAxes
            #             )
            report.render_desc_text(ax_desc, body, self.title)
            
            g.set_titles(
                col_template="{col_name}", row_template="{row_name}"
            ) 

            for row_idx, row_axes in enumerate(g.axes):
                for col_idx,ax in enumerate(row_axes):
                # Get the existing title (which combines row and col strings)
                    current_title = ax.get_title()
                    mode = current_title.split("|")[1].strip()
                    poi = current_title.split("|")[0].strip()
                    if row_idx == 0: 
                        ax.set_title(f"{mode}\n{poi}")
                    else:
                        ax.set_title(f"{poi}")
                    if col_idx == 0:
                        ax.set_ylabel("Newly accessible\nPOI count")
                    if row_idx == len(g.axes)-1:
                        ax.tick_params(axis='x', labelrotation=45)
                        ax.set_xlabel("Minute Ranges")
            g.figure.set_size_inches(report.page_width, report.page_height)
            plt.tight_layout(rect=report.BOTTOM_RECT)
            pdfWriter.savefig()
