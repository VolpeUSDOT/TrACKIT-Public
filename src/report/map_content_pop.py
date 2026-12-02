import math
import textwrap
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import matplotlib.colors
import seaborn as sns
import matplotlib.image as mpimg
from pathlib import Path

import arcpy

import time

from . import MapContent


class PopulationDistributionMap(MapContent):
    """Origin Census Block / Custom Polygon population distribution map page."""
    title = "Origin Weight Distribution Map"
    key = "pop_map"


    def render(self, pdf: PdfPages, report) -> None:

        map_configs = []

        origin_type_fld_name = report.schema_info.get("field_name_origin_type", "origin_type")
        origin_type = report.scenario_metadata[origin_type_fld_name]

        if origin_type == "Census Blocks":
            map_configs = [(report.metrics_weight, f"Census Block Distribution Map")]
            desc_prefix = "Census block"
        else:
            map_configs = [(report.metrics_weight, f"Origin Distribution Map")]
            desc_prefix = "origin"
        
        # Creates Origin Distribution Map (Census Block Population default) map
        for fld, lbl in map_configs:
            success = False
            image_outpath = report.project_folder / report.scenario_name / report.metrics_folder / f"census_blocks_{fld}.png"
            success = self.map_population_household(report, image_outpath, field=fld, lbl=lbl)
            if success is True:
                img = mpimg.imread(image_outpath)
                ax, description_box = self.create_empty_figure(report.figsize_map)
                ax.imshow(img, aspect='auto')
                #desc_text = f"""{lbl} distribution by {desc_prefix} within the selected\nscenario area. Origins with a weight of 0 are excluded from the analysis."""
                #description_box.text(.02, .5, desc_text, ha='left',va='center')

                body = (
                        f"{report.metrics_weight_label.title()} distribution by {desc_prefix} within the selected scenario area. Origins with a weight of 0 are excluded from the analysis."
                    )

                report.render_desc_text(description_box, body, lbl)

                plt.tight_layout(rect=report.BOTTOM_RECT)
                pdf.savefig()
        


    def map_population_household(self, report, image_outpath:Path,
                                 map_project_path:Path=None,
                                 field:str="POP100",
                                 lbl:str=""):
        """
            This function creates a map and layout that shows the user specified origin weights (default total population of the census blocks) and saves to a png
            Args:
                image_outpath (Path): path to the png file for the output
                map_project_path (Path): path to the ArcGIS Pro project, if none the current project is used
                field (str): field name in the "fc_name_census_block_prj" feature class to be mapped
                lbl (str): name used in the layer name
            Returns:
                True if completed
        """
        scenario_gdb = report.scenario_gdb 
        scenario_table = report.scenario_table
        scen_name_fld = report.schema_info["field_name_scenario_name"]
        orig_type_fld = report.schema_info["field_name_origin_type"]
        
        # Default to points just in case
        origin_type_val = "Custom Points" 
        
        # Read the actual origin type used for this scenario
        with arcpy.da.SearchCursor(str(scenario_table), [scen_name_fld, orig_type_fld]) as cursor:
            for row in cursor:
                if row[0] == report.scenario_name:
                    if row[1]:
                        origin_type_val = str(row[1])
                    break

        fc_census = scenario_gdb / report.schema_info["fc_name_census_block_prj"]
        fc_poly = scenario_gdb / report.schema_info["fc_name_custom_origin_polygons"]
        fc_nodes = scenario_gdb / report.schema_info["fc_name_origin_nodes"]

        # Route to the correct feature class based on the origin type string
        if "Census Blocks" in origin_type_val:
            origins_fc_path = fc_census
        elif "Custom Polygons" in origin_type_val:
            origins_fc_path = fc_poly
        else:
            origins_fc_path = fc_nodes

        map_fc_path = str(origins_fc_path)
        desc = arcpy.Describe(map_fc_path)
        if desc.shapeType == "Point":
            buffered_fc = report.project_folder / report.scenario_name / f"{report.scenario_name}.gdb" / f"buffered_{origins_fc_path.name}"
            
            if not arcpy.Exists(str(buffered_fc)):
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
                    
                    # Ideal radius prevents overlap (45% of closest distance)
                    ideal_radius_ft = min_dist_ft * 0.45
                    
                    # Clamp the radius between our safety floor and ceiling
                    final_radius_ft = max(min_visible_radius, min(ideal_radius_ft, max_allowed_radius))
                else:
                    # Single point fallback
                    final_radius_ft = max_allowed_radius
                    
                buffer_string = f"{final_radius_ft} Feet"
                
                arcpy.analysis.Buffer(map_fc_path, str(buffered_fc), buffer_string)
                
            map_fc_path = str(buffered_fc)
        
        page_width = report.page_width_map
        page_height = report.page_height_map
        dpi = report.dpi
                
        if map_project_path is None or map_project_path.exists() is False:
            map_project_path = "CURRENT"

        aprx = arcpy.mp.ArcGISProject(str(map_project_path))
        m = self.create_map(aprx, "census", report.metrics_weight, "data")

        clean_name = lbl.split(': ')[-1]
        layer_name = f"Total {clean_name}"
        
        make_lyr = arcpy.management.MakeFeatureLayer(map_fc_path, layer_name).getOutput(0)


        layer = m.addLayer(make_lyr, "TOP")[0]
        layer.transparency = 20

        sym = layer.symbology
        # Only proceed if layer supports symbology as a graduated renderer (feature layers)
        #try:
        sym.updateRenderer('GraduatedColorsRenderer')
        sym.renderer.classificationField = field
        sym.renderer.classificationMethod = "Quantile"
        sym.renderer.breakCount = 5
        sym.renderer.colorRamp = aprx.listColorRamps('Yellow-Green-Blue (5 Classes)')[0]
        layer.symbology = sym
        l_cim = layer.getDefinition('V3')
        prev_bound = 0
        for i, brk in enumerate(l_cim.renderer.breaks):
            if prev_bound == 0:
                brk.label = f"<= {brk.upperBound:,}"
                
            else:
                brk.label = f"{prev_bound:,} - {brk.upperBound:,}"
            prev_bound = brk.upperBound
        layer.setDefinition(l_cim)

        # Hide NEW/UPDATE/REMOVED scenario symbology layer on all single network maps
        if report.is_single_network:
            changes_layer = None
        else:
            changes_layer = self.add_project_changes_layer(report, m)
            
        if changes_layer is not None:
            for cl in changes_layer:
                cl.transparency = 35
                
        title_text = f"Origin Weight Distribution Map: {report.metrics_weight_label.replace('_', ' ').title()}"
        layout, mf_ratio = self.create_layout(report,
                                              aprx, 
                                              layer,
                                              m,
                                              title_text,
                                              "census",
                                              report.metrics_weight,
                                              "data",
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
        arcpy.AddMessage(f"Active styles ({lbl}): {';'.join(aprx.styles)}")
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

        try:
            arcpy.RefreshActiveView()
            arcpy.RefreshTOC()
        except Exception:
            # Refresh may not be available in some contexts; ignore safely
            pass
        # small pause to let rendering complete; tune as needed (0.5-1.5s)
        
        arcpy.RefreshLayer(layer)
        if changes_layer is not None:
            for cl in changes_layer:
                arcpy.RefreshLayer(cl)
        
        time.sleep(0.75)

        layout.exportToPNG(str(image_outpath), resolution=dpi)

        report.aprx_cleanup.append({"aprx":aprx, "objects":[layout, m]})

        return True