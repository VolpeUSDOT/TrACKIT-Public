import math

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.image as mpimg

from pathlib import Path

import arcpy

import time

from . import MapContent

try:
    from ..static_tools import helper_functions
except:
    import sys
    parent_dir = Path(__file__).resolve().parent.parent
    if str(parent_dir) not in sys.path:
        sys.path.insert(0, str(parent_dir))
    from static_tools import helper_functions


class AccessMaps(MapContent):
    """GIS spatial map layout page for mode & POI access ratios."""
    title = "Access Maps"
    key = "access_maps"

    def render(self, pdf: PdfPages, report) -> None:

        if report.REPORT_CREATE_MAPS is False:
            return
        self.clear_stale_feature_class(report)
        threshold_type = report.metrics_type

        if report.metrics_type == report.METRIC_CUMULATIVE:
            thresholds = [c[len("within_"):] for c in report.metrics_df.columns if isinstance(c, str) and c.startswith("within_")]
        elif report.metrics_type == report.METRIC_DUAL:
            nth_dict = dict(zip(report.metrics_df["poi_type"], report.metrics_df["nth_destination"]))
            thresholds = ["travel_time_sec"]

        layouts = []

        #TODO: Instead of writing ratio data in the update cursor within this for loop (at the end of each create_ratio_data call), save all ratio data together and then inject once at the end of these loops. Process all data together in a pandas dataframe and write to ArcGIS layer once.
        arcpy.AddMessage("Creating data for ratios.")
        access_stats = {}
        for mode in report.modes:
            for poi_type in report.poi_types:
                for threshold in thresholds:
                    if arcpy.env.isCancelled:
                        # Raising an exception will break the script 
                        # immediately from wherever it is currently executing.
                        raise Exception("User Cancelled via ArcGIS UI")
                    stats = self.create_ratio_data(report, mode, poi_type, threshold)
                    if stats is not None:
                        access_stats[(mode, poi_type, threshold)] = stats
                    
        arcpy.AddMessage("Creating map layouts.")
        for mode in report.modes:
            for poi_type in report.poi_types:
                for threshold in thresholds: 
                    if arcpy.env.isCancelled:
                        # Raising an exception will break the script 
                        # immediately from wherever it is currently executing.
                        raise Exception("User Cancelled via ArcGIS UI")       
                    # Create variable poi_type_clean from poi_type without unwanted character types
                    poi_type_clean = report.settings_info.get("poi_field_map", {})[poi_type]
                    image_outpath = report.project_folder/report.scenario_name/report.metrics_folder/f"{mode}_{poi_type_clean}_{threshold}_{threshold_type}.png"
                    #success = False
                    #try:
                    layout = self.map_ratio_for_mode_poi_pdf(
                        report=report,
                        mode = mode,
                        poi_type = poi_type,
                        threshold = threshold,
                        image_outpath = image_outpath,
                        access_stats=access_stats.get((mode, poi_type, threshold))
                        )
                    if report.metrics_type == report.METRIC_CUMULATIVE:
                        layout_metadata = {
                            "mode": report.mode_to_name[mode],
                            "poi_type": poi_type,
                            "threshold": str(threshold) + " minutes"
                        }
                    elif report.metrics_type == report.METRIC_DUAL:
                        layout_metadata = {
                            "mode": report.mode_to_name[mode],
                            "poi_type": poi_type,
                            "nth_destination": str(int(nth_dict[poi_type]))
                        }
                    if layout is not None:
                        layouts.append((image_outpath, layout, layout_metadata))
                    #except:
                    #    arcpy.AddWarning(f"There was an error creating the map output for {mode}, {poi_type}, {threshold}.")

        arcpy.AddMessage("Exporting layouts.")
        for image_outpath, layout, layout_metadata in layouts:
            arcpy.AddMessage(f"Exporting {image_outpath}")
            layout.exportToPNG(str(image_outpath), resolution=report.dpi)
            time.sleep(5)
            img = mpimg.imread(image_outpath)
            ax, description_box = self.create_empty_figure(report.figsize_map)
            
            ax.imshow(img, aspect='auto')

            #TODO: Fix wording for descriptions
            title = "Access Map"
            if report.metrics_type == report.METRIC_CUMULATIVE:
                if report.is_single_network:
                    title = "Relative Access Map (Cumulative)"
                    body = (
                        "The relative access to points of interest from each origin. Values are calculated as standard deviations from the average count of "
                        "POIs accessible across all origins in the network."
                    )
                else:
                    title = "Access Change Map (Cumulative)"
                    body = (
                        "The change in access to points of interest for the scenario network compared to the original network. Change is computed based on the "
                        "ratio of POIs accessible on the scenario network vs. the original network for the given POI category and time threshold."
                    )
                report.render_desc_text(description_box, body, title, mode_name=layout_metadata['mode'], threshold=layout_metadata['threshold'], poi_type_str=layout_metadata['poi_type'])
            elif report.metrics_type == report.METRIC_DUAL:
                if report.is_single_network:
                    title = "Relative Access Map (Dual)"
                    body = (
                        "The relative travel time to reach the Nth point of interest from each origin. Values are calculated as standard deviations from the average travel "
                        "time across all origins in the network."
                    )
                else:
                    title = "Access Change Map (Dual)"
                    body = (
                        "The change in access to points of interest for the scenario network compared to the original network. Change is computed based on the "
                        "ratio of travel time to the Nth POI on the scenario network vs. the original network for the given POI category."
                    )
                report.render_desc_text(description_box, body, title, mode_name=layout_metadata['mode'], nth_dest=layout_metadata['nth_destination'], poi_type_str=layout_metadata['poi_type'])


                

            plt.tight_layout(rect=report.BOTTOM_RECT)
            pdf.savefig()



    def clear_stale_feature_class(self, report):
        gdb_path = report.project_folder / report.scenario_name / f"{report.scenario_name}.gdb"
        for fc_base in [report.schema_info["fc_name_origin_nodes"], report.schema_info["fc_name_census_block_prj"]]:
            for prefix in ["metrics_", "buffered_"]:
                stale_fc = str(gdb_path / f"{prefix}{fc_base}")
                if arcpy.Exists(stale_fc):
                    arcpy.AddMessage(f"Clearing old origins layers: {prefix}{fc_base}")
                    try:
                        arcpy.management.Delete(stale_fc)
                    except Exception as e:
                        arcpy.AddWarning(f"Could not cleanly delete {stale_fc}. It may be open in ArcGIS Pro. Error details: {e}")

    def get_title_text(self, report, mode, poi_type, threshold):

        title_text = "Relative Access Map" if report.is_single_network else "Ratio Map"

        poi_clean = poi_type.replace('_', ' ').title()
        # 1. Handle "ies" (e.g., Cultural Facilities -> Cultural Facility, Bakeries -> Bakery)
        if poi_clean.endswith('ies'):
            poi_clean = poi_clean[:-3] + 'y'

        # 2. Handle "es" after ch, sh, x, or ss (e.g., Beaches -> Beach, Businesses -> Business)
        elif (poi_clean.endswith('ches') or 
            poi_clean.endswith('shes') or 
            poi_clean.endswith('xes') or 
            poi_clean.endswith('sses')):
            poi_clean = poi_clean[:-2]

        # 3. Handle standard "s", ignoring words that just end in "ss" (e.g., Restaurants -> Restaurant, Parks -> Park)
        elif poi_clean.endswith('s') and not poi_clean.endswith('ss'):
            poi_clean = poi_clean[:-1]
        mode_clean = report.mode_to_name.get(mode, mode.replace('_', ' ').title())

        if report.metrics_type == report.METRIC_CUMULATIVE:
            if report.is_single_network:
                title_text = f'Relative Access Map (Cumulative): Number of "{poi_clean}" Destinations in {threshold} Min, {mode_clean} Mode'
            else:
                title_text = f'Access Change Map (Cumulative): Number of "{poi_clean}" Destinations in {threshold} Min, {mode_clean} Mode'
        
        elif report.metrics_type == report.METRIC_DUAL:
            # Fetch the exact Nth destination value for this POI type
            nth_val = 1
            if "nth_destination" in report.metrics_df.columns:
                matches = report.metrics_df[report.metrics_df["poi_type"] == poi_type]["nth_destination"]
                if not matches.empty:
                    nth_val = int(matches.iloc[0])
            
            # Determine suffix (st, nd, rd, th)
            suffix = "th"
            if nth_val % 10 == 1 and nth_val % 100 != 11: suffix = "st"
            elif nth_val % 10 == 2 and nth_val % 100 != 12: suffix = "nd"
            elif nth_val % 10 == 3 and nth_val % 100 != 13: suffix = "rd"
            
            if report.is_single_network:
                title_text = f'Relative Access Map (Dual): Travel Time to {nth_val}{suffix} "{poi_clean}" Destination, {mode_clean} Mode'
            else:
                title_text = f'Access Change Map (Dual): Travel Time to {nth_val}{suffix} "{poi_clean}" Destination, {mode_clean} Mode'
                
        return title_text

    def create_ratio_data(self, report, mode,
                           poi_type,
                           threshold,
                           geoid_field: str = None,
                           out_field_name: str=None):
        scenario_gdb = report.project_folder / report.scenario_name / f"{report.scenario_name}.gdb"
        scenario_table = report.project_fgdb / report.schema_info["fc_scenario_table"]
        scen_name_fld = report.schema_info["field_name_scenario_name"]
        orig_type_fld = report.schema_info["field_name_origin_type"]
        
        origin_type_val = "Custom Points" 
        with arcpy.da.SearchCursor(str(scenario_table), [scen_name_fld, orig_type_fld]) as cursor:
            for row in cursor:
                if row[0] == report.scenario_name:
                    if row[1]: origin_type_val = str(row[1])
                    break

        fc_census = scenario_gdb / report.schema_info["fc_name_census_block_prj"]
        fc_poly = scenario_gdb / report.schema_info["fc_name_custom_origin_polygons"]
        fc_nodes = scenario_gdb / report.schema_info["fc_name_origin_nodes"]

        if "Census Blocks" in origin_type_val:
            origins_fc_path = fc_census
        elif "Custom Polygons" in origin_type_val:
            origins_fc_path = fc_poly
        else:
            origins_fc_path = fc_nodes
            
        if geoid_field is None:
            geoid_field = report.schema_info["field_name_origin_id"]
        
        report.schema_info["fc_name_scenario_pois_nodes"]
        if arcpy.Exists(str(origins_fc_path)) is False:
            raise Exception("Missing origin nodes for the given scenario")
        
        origins_fc_path_metrics = report.project_folder / report.scenario_name / f"{report.scenario_name}.gdb" / f'metrics_{origins_fc_path.name}'

        if arcpy.Exists(str(origins_fc_path_metrics)) is False:
            arcpy.AddMessage("Creating origin Feature Class for mapping.")
            desc = arcpy.Describe(str(origins_fc_path))
            if desc.shapeType == "Point":
                arcpy.AddMessage("Origins are points. Buffering to create polygons for the access map.")
                
                # 1. Grab the scenario radius to understand the overall map extent
                scenario_table = report.project_fgdb / report.schema_info["fc_scenario_table"]
                scen_name_fld = report.schema_info["field_name_scenario_name"]
                radius_fld = report.schema_info["field_name_scenario_buffer"] 
                
                scenario_radius_mi = 10.0 # Default fallback
                with arcpy.da.SearchCursor(str(scenario_table), [scen_name_fld, radius_fld]) as cursor:
                    for row in cursor:
                        if row[0] == report.scenario_name:
                            if row[1]: 
                                scenario_radius_mi = float(row[1])
                            break
                
                # Base calculations in feet (scenario radius * 5280)
                scenario_radius_ft = scenario_radius_mi * 5280
                
                # Set our Safety Boundaries based on the map extent (scenario radius)
                min_visible_radius = scenario_radius_ft * 0.005 # Floor: 0.5% of scenario radius
                max_allowed_radius = scenario_radius_ft * 0.03  # Ceiling: 3% of scenario radius (your old default)
                
                # 2. Calculate the distance between the closest points
                points = [row[0] for row in arcpy.da.SearchCursor(str(origins_fc_path), ["SHAPE@XY"])]
                
                if len(points) > 1:
                    min_dist_native = float('inf')
                    for i in range(len(points)):
                        for j in range(i + 1, len(points)):
                            dist = math.hypot(points[i][0] - points[j][0], points[i][1] - points[j][1])
                            # Ignore 0 distance in case of exact duplicate points
                            if 0 < dist < min_dist_native:
                                min_dist_native = dist
                    
                    if min_dist_native == float('inf'):
                        min_dist_native = 0
                        
                    # Convert native units (UTM meters) to feet for comparison
                    min_dist_ft = min_dist_native * 3.28084
                    
                    # Ideal radius prevents overlap (60% of closest distance)
                    ideal_radius_ft = min_dist_ft * 0.60
                    
                    # Clamp the radius between our safety floor and ceiling
                    final_radius_ft = max(min_visible_radius, min(ideal_radius_ft, max_allowed_radius))
                else:
                    # Single point fallback
                    final_radius_ft = max_allowed_radius
                    
                buffer_string = f"{final_radius_ft} Feet"
                
                arcpy.AddMessage(f"Using a buffer distance of {buffer_string} for point origins in the maps.")
                
                arcpy.analysis.Buffer(str(origins_fc_path), str(origins_fc_path_metrics), buffer_string)
                # -----------------------------------------
                
            else:
                arcpy.CopyFeatures_management(str(origins_fc_path), str(origins_fc_path_metrics))

        # 1) Filter rows for mode & poi_type
        df = report.metrics_df_wide.copy()
        df_filtered = df[(df['mode'] == mode) & (df['poi_type'] == poi_type)].copy()
        if df_filtered.empty:
            raise ValueError(f"No rows found for mode='{mode}' and poi_type='{poi_type}'")

        if 'origin_id' not in df_filtered.columns:
            raise KeyError("metrics_df_wide must have 'origin_id' column")

        # 2) Calculate Z-score or ratio on the FILTERED subset
        map_val_col = f"{threshold}_access_value"

        if report.is_single_network:
            # metrics_df_wide keeps network-specific values in _pre/_post columns. With the
            # outer merge in make_wide(), single-network runs keep their rows, so selecting
            # the suffix for report.network_type is equivalent to filtering metrics_df by network.
            network_type = report.network_type
            if isinstance(network_type, list):
                if len(network_type) != 1:
                    raise ValueError(f"Single-network access maps require exactly one network type, got: {network_type}")
                network_type = network_type[0]

            pre_network = report.schema_info["field_name_prenetwork"]
            post_network = report.schema_info["field_name_postnetwork"]

            if network_type == pre_network:
                suffix = "_pre"
            elif network_type == post_network:
                suffix = "_post"
            else:
                raise ValueError(f"Unknown single-network type for access maps: {network_type}")
            if report.metrics_type == report.METRIC_CUMULATIVE:
                val_col = f"within_{threshold}{suffix}"
                if val_col not in df_filtered.columns:
                    raise KeyError(f"Missing expected metric column: {val_col}")
            else:
                val_col = f"{threshold}{suffix}"
                if val_col not in df_filtered.columns:
                    raise KeyError(f"Missing expected metric column: {val_col}")

            #TODO: consider preserving origin_id relationship with vals using pd.apply to avoid corrupting order of results
            vals = pd.to_numeric(df_filtered[val_col], errors='coerce').astype(float)
            mean_val = vals.mean()
            std_val = vals.std()
            
            with np.errstate(divide='ignore', invalid='ignore'):
                if std_val == 0 or pd.isna(std_val):
                    zscore = np.zeros(len(vals))
                else:
                    zscore = (vals - mean_val) / std_val
                
            df_filtered[map_val_col] = zscore

        else:
            if report.metrics_type == "cumulative":
                pre_col = f"within_{threshold}_pre"
                post_col = f"within_{threshold}_post"
            elif report.metrics_type == "dual":
                pre_col = f"{threshold}_pre"
                post_col = f"{threshold}_post"
                
            if pre_col not in df_filtered.columns or post_col not in df_filtered.columns:
                raise KeyError(f"Missing required columns: {pre_col} and/or {post_col}")
                
            pre_vals_raw = pd.to_numeric(df_filtered[pre_col], errors='coerce').astype(float)
            post_vals_raw = pd.to_numeric(df_filtered[post_col], errors='coerce').astype(float)
            
            with np.errstate(divide='ignore', invalid='ignore'):
                if report.metrics_type == report.METRIC_CUMULATIVE:
                    pre_vals = pre_vals_raw.fillna(0)
                    post_vals = post_vals_raw.fillna(0)
                    ratio = post_vals / pre_vals
                    ratio = np.where(pre_vals == 0, np.where(post_vals == 0, 1.0, np.inf), ratio)
                elif report.metrics_type == report.METRIC_DUAL:
                    pre_vals = pre_vals_raw
                    post_vals = post_vals_raw
                    ratio = post_vals / pre_vals
                    ratio = np.where((pd.isnull(pre_vals) & pd.isnull(post_vals)) | ((pre_vals == 0) & (post_vals == 0)), 1.0, ratio)
                    ratio = np.where(pd.isnull(pre_vals) & pd.notnull(post_vals), 0.0, ratio)
                    ratio = np.where(pd.isnull(post_vals) & pd.notnull(pre_vals), np.inf, ratio)
                    
            df_filtered[map_val_col] = ratio

        # 3) Build mapping origin_id -> ratio
        ratio_map = dict(zip(df_filtered['origin_id'].astype(str), df_filtered[map_val_col].astype(float)))

        # 4) prepare field name with manual truncation
        if out_field_name is None:
            poi_clean = report.settings_info.get("poi_field_map", {})[poi_type]
            prefix = "zscore" if report.is_single_network else "ratio"
            raw_name = f"{prefix}_{mode}_{poi_clean}_{threshold}"
            out_field_name = raw_name.replace(" ", "_").replace("-", "_").replace(".", "_")[:31]
        
        helper_functions.drop_add_field(origins_fc_path_metrics, out_field_name, "DOUBLE")
            
        # 5) populate field with flexible GEOID matching
        count_updated = 0
        count_null = 0
        with arcpy.da.UpdateCursor(str(origins_fc_path_metrics), [geoid_field, out_field_name]) as ucur:
            for row in ucur:
                if row[0] is not None:
                    geoid_val = row[0]
                    if geoid_val in ratio_map:
                        val = ratio_map[geoid_val]    
                        if val is None or (isinstance(val, float) and np.isnan(val)):
                            row[1] = None
                            count_null += 1
                        elif np.isinf(val):
                            row[1] = 999.0
                            count_updated += 1
                        else:
                            row[1] = float(val)
                            count_updated += 1
                    else:
                        row[1] = None
                        count_null += 1
                else:
                    row[1] = None
                    count_null += 1
                ucur.updateRow(row)

        arcpy.AddMessage(f"Updated {count_updated} features; {count_null} left NULL")

        if report.is_single_network:
            return {
                "mean_val": mean_val,
                "std_val": std_val,
                "value_column": val_col,
            }

        return None

    def map_ratio_for_mode_poi_pdf(
        self,
        report,
        mode: str,
        poi_type: str,
        threshold: str,
        image_outpath: Path,
        geoid_field: str = None,
        out_field_name: str = None,
        map_project_path: Path = None,
        access_stats: dict = None
    ):
        """
        Create a map for mode & poi_type & threshold, symbolize the ratio field, and export to PDF.
        Args:
            mode, poi_type, threshold: filters and threshold to select and create ratio column (e.g., "within_30" for cumulative, "travel_time_sec" for dual)
            pdf_outpath: full path to output PDF file
            origins_fc_path: path to connectors_nodes feature class
            geoid_field: field name in connectors FC that matches origin_id in metrics_df_wide
            out_field_name: optional desired field name in connectors to store the ratio (auto if None)
            map_project_path: optional .aprx file to use; if None the CURRENT project is used (must be run inside Pro)
        Returns:
            path to exported PDF
        """
        scenario_gdb = report.project_folder / report.scenario_name / f"{report.scenario_name}.gdb"
        scenario_table = report.project_fgdb / report.schema_info["fc_scenario_table"]
        scen_name_fld = report.schema_info["field_name_scenario_name"]
        orig_type_fld = report.schema_info["field_name_origin_type"]
        
        origin_type_val = "Custom Points" 
        with arcpy.da.SearchCursor(str(scenario_table), [scen_name_fld, orig_type_fld]) as cursor:
            for row in cursor:
                if row[0] == report.scenario_name:
                    if row[1]: origin_type_val = str(row[1])
                    break

        fc_census = scenario_gdb / report.schema_info["fc_name_census_block_prj"]
        fc_poly = scenario_gdb / report.schema_info["fc_name_custom_origin_polygons"]
        fc_nodes = scenario_gdb / report.schema_info["fc_name_origin_nodes"]

        if "Census Blocks" in origin_type_val:
            origins_fc_path = fc_census
        elif "Custom Polygons" in origin_type_val:
            origins_fc_path = fc_poly
        else:
            origins_fc_path = fc_nodes
            
        if geoid_field is None:
            geoid_field = report.schema_info["field_name_origin_id"]

        # Point the map directly to the metrics layer (which already has the buffer and the data!)
        origins_fc_path_metrics = report.project_folder / report.scenario_name / f"{report.scenario_name}.gdb" / f'metrics_{origins_fc_path.name}'
        map_fc_path = str(origins_fc_path_metrics)

        pois_fc_path = report.project_folder / report.scenario_name / f"{report.scenario_name}.gdb" / report.schema_info["fc_name_scenario_pois_nodes"]
        page_width = report.page_width_map
        page_height = report.page_height_map
        field_names = [f.name for f in arcpy.ListFields(origins_fc_path_metrics)]

        if out_field_name is None:
                poi_clean = report.settings_info.get("poi_field_map", {})[poi_type]
                prefix = "zscore" if report.is_single_network else "ratio"
                raw_name = f"{prefix}_{mode}_{poi_clean}_{threshold}"
                out_field_name = raw_name.replace(" ", "_").replace("-", "_").replace(".", "_")[:31]
        
        if out_field_name not in field_names:
            arcpy.AddWarning(f"Data may not be available for this threshold {threshold} and mode {mode}")
            return None
        
        if map_project_path is None or map_project_path.exists() is False:
            map_project_path = "CURRENT"
        
        # 5) Open aprx and add layer and render (ArcGIS Pro)
        aprx = arcpy.mp.ArcGISProject(str(map_project_path))
        aprx.closeViews("LAYOUTS")
        m = self.create_map(aprx, mode, poi_type, threshold)

        mode_clean = report.mode_to_name.get(mode, mode.replace('_', ' ').title())
        
        layer_metric_word = "Relative Access" if report.is_single_network else "Access Ratio"

        if report.metrics_type == report.METRIC_CUMULATIVE:
            layer_name = f"{layer_metric_word} for {poi_type} by {mode_clean} ({threshold} min)"
        elif report.metrics_type == report.METRIC_DUAL:
            layer_name = f"{layer_metric_word} for {poi_type} by {mode_clean} ({threshold})"
            
        make_lyr = arcpy.management.MakeFeatureLayer(map_fc_path, layer_name).getOutput(0)
        layer = m.addLayer(make_lyr, "TOP")[0]
        layer.transparency = 25
        layer.name = f"{layer_metric_word} ({mode_clean}, {poi_type}, {threshold})"

        sym = layer.symbology
        # Only proceed if layer supports symbology as a graduated renderer (feature layers)
        sym.updateRenderer('GraduatedColorsRenderer')
        sym.renderer.classificationField = out_field_name
        sym.renderer.breakCount = 5
        layer.symbology = sym
        # set break values
        # 1. Always pull the same colors from the settings
        if report.metrics_type == report.METRIC_CUMULATIVE:
            setting_keys = list(report.report_settings["colors_for_access_groups_cumulative_rgba"].keys())
            colors = [report.report_settings["colors_for_access_groups_cumulative_rgba"][k] for k in setting_keys]
        elif report.metrics_type == report.METRIC_DUAL:
            setting_keys = list(report.report_settings["colors_for_access_groups_dual_rgba"].keys())
            colors = [report.report_settings["colors_for_access_groups_dual_rgba"][k] for k in setting_keys]

        # 2. Assign the breaks and labels based on the report type
        if report.is_single_network:
            if access_stats is None:
                raise ValueError(
                    f"Missing access stats for mode='{mode}', poi_type='{poi_type}', threshold='{threshold}'"
                )

            mean_val = access_stats["mean_val"]

            if report.metrics_type == report.METRIC_CUMULATIVE:
                mean_str = f"{mean_val:.1f} POIs"
            else:
                mean_str = f"{mean_val / 60.0:.1f} mins"

            break_values = [-1.5, -0.5, 0.5, 1.5, 1e12]

            #TODO: Move the mean value and s.d. of the metrics for the given mode/threshold/POI out of the table (maybe to top of the chart) instead of the legend
            labels = [
                "Well Below Avg (< -1.5 s.d.)",
                "Below Avg (-1.5 to -0.5 s.d.)",
                f"Average (-0.5 to 0.5 s.d. of mean: {mean_str})",
                "Above Avg (0.5 to 1.5 s.d.)",
                "Well Above Avg (> 1.5 s.d.)"
            ]
        else:
            break_values = [0.965, 0.99, 1.01, 1.035, 1e12]
            labels = setting_keys

        layerDefinition = layer.getDefinition('V3')
        
        # 3. Apply the dynamic breaks and labels using the lists we just built
        layerDefinition.renderer.breaks = [
            {
                "upperBound": break_values[0],
                "label": labels[0],
                "symbol": {"type": "CIMSymbolReference", "symbol": {"type": "CIMPolygonSymbol", "symbolLayers": [{"type":"CIMSolidFill","color":colors[0]}]}}
            },
            {
                "upperBound": break_values[1],
                "label": labels[1],
                "symbol": {"type": "CIMSymbolReference", "symbol": {"type": "CIMPolygonSymbol", "symbolLayers": [{"type":"CIMSolidFill","color":colors[1]}]}}
            },
            {
                "upperBound": break_values[2],
                "label": labels[2],
                "symbol": {"type": "CIMSymbolReference", "symbol": {"type": "CIMPolygonSymbol", "symbolLayers": [{"type":"CIMSolidFill","color":colors[2]}]}}
            },
            {
                "upperBound": break_values[3],
                "label": labels[3],
                "symbol": {"type": "CIMSymbolReference", "symbol": {"type": "CIMPolygonSymbol", "symbolLayers": [{"type":"CIMSolidFill","color":colors[3]}]}}
            },
            {
                "upperBound": break_values[4],  
                "label": labels[4],
                "symbol": {"type": "CIMSymbolReference", "symbol": {"type": "CIMPolygonSymbol", "symbolLayers": [{"type":"CIMSolidFill","color":colors[4]}]}}
            }
        ]

        layer.setDefinition(layerDefinition)

        fieldName = report.settings_info.get("poi_field_map", {})[poi_type]
        dq = f"{fieldName.lower()} = 1"
        make_lyr = arcpy.management.MakeFeatureLayer(str(pois_fc_path), f"{poi_type}", where_clause=dq).getOutput(0)
        pois_layer = m.addLayer(make_lyr, "TOP")[0]
        pois_layer.transparency = 1
        pois_layer.name = f"{poi_type} POIs"

        pois_symbology = pois_layer.symbology

        pois_symbology.renderer.symbol.applySymbolFromGallery("Circle 1")
        
        rgba = [150, 150, 150, 130] # medium gray, slightly transparent
        if hasattr(pois_symbology, 'renderer'):
            #symbology.updateRenderer("SimpleRenderer")
            renderer = pois_symbology.renderer
            renderer.symbol.color = {"RGB":rgba} 
            renderer.symbol.outlineColor = {"RGB": [100, 100, 100, 180]}
            renderer.symbol.size = 3
            renderer.symbol.angle = 0
            renderer.symbol.outlineWidth = 0.5
        pois_layer.symbology = pois_symbology
        title_text = self.get_title_text(report, mode, poi_type, threshold)
        
        if report.is_single_network:
            changes_layer = None
        else:
            changes_layer = self.add_project_changes_layer(report, m)

        layout, mf_ratio = self.create_layout(report,
                                              aprx,
                                              layer,
                                              m,
                                              title_text,
                                              mode, 
                                              poi_type, 
                                              threshold, 
                                              page_width, 
                                              page_height)
        
        # create Array of Points
        leg_coords = [[0.3, .3], [page_width * .3, 0.3], [page_width * .3, page_height * .3],
              [0.6, page_height * .3]]
        leg_pt_array = arcpy.Array([arcpy.Point(x, y) for x, y in leg_coords])

        if leg_coords[0] != leg_coords[-1]:
            leg_coords.append(leg_coords[0])

        # create polygon (geometry object)
        leg_polygon = arcpy.Polygon(leg_pt_array)

        # style item
        style_path = str(report.file_path / "TrACKIT_Legend.stylx")
        current_styles = aprx.styles
        if style_path not in current_styles:
            current_styles.append(style_path)
            aprx.updateStyles(current_styles)
        arcpy.AddMessage(f"Active styles ({mode} | {poi_type}): {';'.join(aprx.styles)}")
        legSi = aprx.listStyleItems(style_path, 'LEGEND', 'TrACKIT Legend')[0]

        # create legend surround using a Polygon geometry (not an Array)
        leg = layout.createMapSurroundElement(leg_polygon, 'LEGEND', mf_ratio, legSi, 'Legend')
        legDefinition = leg.getDefinition('V3')
        leg.fittingStrategy = 'ManualColumns'
        leg.columnCount = 1

        for item in legDefinition.items:
            item.showHeading = False
            lns = item.layerNameSymbol
            lns.symbol.height = 10
            
            if item.name in ["Updated", "Removed", "New"]:
                item.showLayerName = False
        
        leg.setDefinition(legDefinition)

        layout.openView()
        arcpy.RefreshLayer(layer)
        arcpy.RefreshLayer(pois_layer)
        if changes_layer is not None:
            for cl in changes_layer:
                arcpy.RefreshLayer(cl)
        time.sleep(10)
        try:
            arcpy.RefreshActiveView()
            arcpy.RefreshTOC()
        except Exception:
            # Refresh may not be available in some contexts; ignore safely
            pass
        # small pause to let rendering complete; tune as needed (0.5-1.5s)
        #time.sleep(2)

        #layout.exportToPNG(str(image_outpath), resolution=dpi)

        report.aprx_cleanup.append({"aprx":aprx, "objects":[layout, m]})

        return layout



    