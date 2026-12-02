from abc import ABC, abstractmethod
from pathlib import Path

import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import seaborn as sns

import pandas as pd
import numpy as np

import arcpy


class BaseSection(ABC):
    """
    Abstract base class for all report page sections.
    Child classes define section metadata (title, key) and page rendering logic.
    """
    title: str = "Untitled Section" # title applied in the cover page
    title_single: str = None # if there is one threshold use this instead
    key: str = "base_section" # not currently used

    @abstractmethod
    def render(self, pdf: PdfPages, report) -> None:
        """
        - Renders section content directly into the PDF document. All children should override this method.
        - pdf is where the figures are written to
        - report is the report object from BaseReport. It has the properties and data the different sections need.
        """
        pass


# ---------------------------------------------------------------------------
# INTERMEDIATE DOMAIN BASE CLASSES
# ---------------------------------------------------------------------------

class ChartContent(BaseSection):
    """
    - This is the base class for matplotlib or seaborn based charts
    - There are base functions like create_figure to create a common figure to plot with
    - Children should override the render function
    """
    def create_figure(self, figsize, include_legend=True):
        """
            Creates a formatted figure (figure height/width, column/row height/width), legend, and ticks)
            Args:
                figsize
                include_legend(bool)
            Returns:
                ax_plot, ax_plot_legend, ax_desc
        """
        sns.set_theme(style="white",
              palette="Set2",
              rc={"font.size": 10,
              "axes.labelsize": 10,
              "axes.titlesize": 10,
              "xtick.labelsize": 10,
              "ytick.labelsize": 10})
        
        fig = plt.figure(figsize=figsize)
        row_heights = [.9, .1]
        column_widths = [.9, .1]
        gs = gridspec.GridSpec(nrows=len(row_heights), ncols=len(column_widths), figure=fig, height_ratios=row_heights, width_ratios=column_widths)
        if include_legend:
            ax_plot = fig.add_subplot(gs[0,0])
            ax_plot_legend = fig.add_subplot(gs[0,1])
        else:
            ax_plot = fig.add_subplot(gs[0,0:2])
            ax_plot_legend = None

        ax_desc = fig.add_subplot(gs[1,0:2])
        ax_desc.tick_params(labelbottom=0, labelleft=0, bottom=0, top=0, left=0, right=0)
        ax_desc.ticklabel_format(useOffset=False, style="plain")
        ax_desc.set_frame_on(False)
        return ax_plot, ax_plot_legend, ax_desc

    def create_figure_with_panels(self, figsize, rows=1, columns=2, panels=None, columns_gs=None, legend_gs_height=.2, add_legend=True):
        """
            Creates a grid of figures with specified number of rows and columns and (optionally) panels
            Args:
                figsize
                rows
                columns
                panels
            Returns:
                axes
        """
        sns.set_theme(style="white",
              palette="Set2",
              rc={"font.size": 10,
              "axes.labelsize": 10,
              "axes.titlesize": 10,
              "xtick.labelsize": 10,
              "ytick.labelsize": 10})
        fig = plt.figure(figsize=figsize)
        row_area = (1 - legend_gs_height - .1) / rows
        column_area = 1 / columns
        if add_legend is True:
            row_heights = [row_area for i in range(0, rows)] + [legend_gs_height, .1]
        else:
            row_heights = [row_area for i in range(0, rows)] + [.1]
        column_widths = columns_gs if columns_gs else [column_area for i in range(0, columns)]
        if panels is None:
            panels = rows * columns

        gs = gridspec.GridSpec(nrows=len(row_heights), ncols=len(column_widths), figure=fig, height_ratios=row_heights, width_ratios=column_widths)
        axes = {"axLeg":None, "axDesc":None}
        panels_made = 0
        for r in range(0, rows):
            for c in range(0, columns):
                if panels_made < panels:
                    axes[f"ax{r*columns+c+1}"] = fig.add_subplot(gs[r,c])
                    panels_made += 1
        if add_legend is True:
            axes["axLeg"] = fig.add_subplot(gs[-2, 0:3])
        else:
            axes["axLeg"] = None
        axes["axDesc"] = fig.add_subplot(gs[-1, 0:3])
        axes["axDesc"].tick_params(labelbottom=0, labelleft=0, bottom=0, top=0, left=0, right=0)
        axes["axDesc"].ticklabel_format(useOffset=False, style="plain")
        axes["axDesc"].set_frame_on(False)
        return axes

    def categorize_ratio(self, s):
        """
            Categorizes a ratio based on input "s"
            Args:
                s
            Returns:
                NaN, "below_1", "equal_1", or "above_1" 
        """     
        if pd.isna(s):
            return np.nan
        elif s < 1:
            return 'below_1'
        elif np.isclose(s, 1):
            return 'equal_1'
        else:
            return 'above_1'

    
    def get_unique_poi_nodes_from_scenario(self, report, returnBoth:bool=False):
        """
            Gets an array of node ids for the POI types used in the report.
            Args:
                report (BaseReport): the report with properties and data
            Returns:
                np.array: unique set of node ids for the selected report
        """
        poi_table_path = report.scenario_gdb / report.schema_info["fc_matched_poi_table"]
        poi_node_field = report.schema_info["field_name_poi_nodeid"] # network node associated with the POI
        poi_type_field = report.schema_info["field_name_poi_type"]
        poi_fft_field = report.schema_info["field_name_poi_fftwalk"]
        poi_id_field = report.schema_info["field_name_poi_finalid"]  # unique identifier for the POI
        poi_rows = []
        with arcpy.da.SearchCursor(
            str(poi_table_path),
            [poi_node_field, poi_type_field, poi_fft_field, poi_id_field], 
        ) as cursor:
            for row in cursor:
                if row[1] in report.poi_types: #filter by POI type
                    poi_rows.append(
                        {
                            poi_node_field: row[0],
                            poi_type_field: row[1],
                            poi_fft_field: row[2],
                            poi_id_field: row[3],
                        }
                    )
        poi_df = pd.DataFrame(poi_rows)
        if returnBoth is True:
            return (poi_df[poi_node_field].unique(), poi_df)
        return poi_df[poi_node_field].unique()
        
    def load_distance_matrix_from_scenario(self, project_folder: Path,
                                    scenario_name: str,
                                    mode: str, 
                                    network: str):
        """
            Loads the wide form distance matrix
            Args:
                project_folder (Path): folder for the parent project of the scenario
                scenario_name (str): name of the scenario
                mode (str): mode type
                network (str): network type
        """
        if isinstance(network, list):
            if len(network) != 1:
                raise ValueError(f"Expected one network type, got: {network}")
            network = network[0]

        if network == "prenetwork":
            lbl = "pre"
        elif network == "postnetwork":
            lbl = "post"
        else:
            raise ValueError(f"Unknown network type: {network}")
        file_path = (
            project_folder / scenario_name 
            / f"{scenario_name}_{mode}_{lbl}_dist_matrix.dist"
        )

        wide = pd.read_feather(file_path)

        return wide

    def get_weight_lookup(self, report, returnDataFrame:bool=False):
        """
        gets the weight values for each origin by origin id
        Args:
            report (BaseReport): parent report class
            returnDataFrame (bool): if True returns as a dataframe, if false returns as a dictionary
        Returns:
            DataFrame: pandas.DataFrame with two columns origin id and weight
            Dictionary: key is origin id and value is weight
        """
        if report.scenario_gdb and arcpy.Exists(str(report.scenario_gdb / report.schema_info.get("fc_name_origin_nodes", "origin_nodes"))):
            origin_path = report.scenario_gdb / report.schema_info["fc_name_origin_nodes"]
            fields = [report.schema_info.get('field_name_origin_id'), report.metrics_weight]
            if returnDataFrame is True:
                df = pd.DataFrame(arcpy.da.FeatureClassToNumPyArray(str(origin_path), fields))
                return df
            else:
                ret_dict = {row[0]:row[1] for row in arcpy.da.SearchCursor(str(origin_path), fields)}
                return ret_dict

        return None
            

class MapContent(BaseSection):
    """
        - This is the base class for ArcGIS pro based maps
        - There are base functions like create_empty_figure to create a common figure to place the map image in
        - create_layout and create_map create the base maps used for the population and access maps
        - Children should override the render function
    """


    def create_empty_figure(self, figsize):
        """
            Creates a formatted figure (figure height/width, column/row height/width), legend, and ticks)
            Args:
                figsize
                
            Returns:
                ax_plot, ax_desc
        """
        fig = plt.figure(figsize=figsize)
        row_heights = [.9, .1]
        column_widths = [.9, .1]
        gs = gridspec.GridSpec(nrows=len(row_heights), ncols=len(column_widths), figure=fig, height_ratios=row_heights, width_ratios=column_widths)
        ax_plot = fig.add_subplot(gs[0,0:2])
        ax_desc = fig.add_subplot(gs[1,0:2])
        ax_desc.tick_params(labelbottom=0, labelleft=0, bottom=0, top=0, left=0, right=0)
        ax_desc.ticklabel_format(useOffset=False, style="plain")
        ax_desc.set_frame_on(False)
        ax_plot.tick_params(labelbottom=0, labelleft=0, bottom=0, top=0, left=0, right=0)
        ax_plot.ticklabel_format(useOffset=False, style="plain")
        for d,s in ax_plot.spines.items():
            s.set_visible(False)
        return ax_plot, ax_desc

    def create_map(self, proj,
                        base_name_or_mode,
                        weight_or_poi_type,
                        map_type_or_threshold):
        """
        Basic function to create a map with the given args and selected basemap
        Args:
            proj, mode, poi_type, threshold
        Returns:
            map "m"
        """
        m = proj.createMap(f"Map_ratio_{base_name_or_mode}_{weight_or_poi_type}_{map_type_or_threshold}")
        try:
            # Common basemap names: 'Topographic', 'Streets', 'Streets (Vector)',
            # 'Imagery', 'Imagery (Clarity)', 'Light Gray Canvas', 'Dark Gray Canvas',
            # 'Oceans', 'National Geographic', 'OpenStreetMap'
            m.addBasemap('Light Gray Canvas')   # choose one
            arcpy.AddMessage(f"Set basemap to: Light Gray Canvas")
        except Exception as e:
            arcpy.AddWarning(f"Could not set basemap via m.basemap: {e}")
        return m

            
    def create_layout(self,
                      report,
                      proj,
                      layer,
                      m,
                      title_text,
                      base_name_or_mode,
                      weight_or_poi_type,
                      map_type_or_threshold,
                      page_width,
                      page_height):
        """
        Basic function to create an ArcGIS layout with the given args 
        Args:
            proj: APRX
            layer: arcpy.mp.layer - Top level layer, main layer for zooming
            m (arcpy.mp.map),
            title_text (str) - text for the title,
            base_name_or_mode (str),
            weight_or_poi_type (str) - name of weight or poit_type,
            map_type_or_threshold (str) - type of map used or threshold
            page_width (float) - width in inches
            page_height (float) - height in inches

        Returns:
            Layout and MapFrame
        """
        layout = None
        layout_name = f"layout_ratio_{base_name_or_mode}_{weight_or_poi_type}_{map_type_or_threshold}"
        layout = proj.createLayout(page_width, page_height, "INCH", layout_name)
        
        mf_coords = [[0.2, 0.2], [page_width - 0.2, 0.2], [page_width - 0.2, page_height - 0.8], [0.2, page_height - 0.8], [0.2, 0.2]]
        mf_rect = arcpy.Array([arcpy.Point(*coords) for coords in mf_coords])
        mf_obj = layout.createMapFrame(arcpy.Polygon(mf_rect), m, f'mapframe_{base_name_or_mode}_{weight_or_poi_type}_{map_type_or_threshold}')

        # Define and add the dynamic title banner
        title_coords = [[0.2, page_height - 0.7], [page_width - 0.2, page_height - 0.7], [page_width - 0.2, page_height - 0.2], [0.2, page_height - 0.2], [0.2, page_height - 0.7]]
        title_poly = arcpy.Polygon(arcpy.Array([arcpy.Point(*coords) for coords in title_coords]))
        
        title_elem = proj.createTextElement(
            container=layout, 
            geometry=title_poly, 
            text_type="POLYGON", 
            text=title_text, 
            text_size=14, 
            font_style_name="Bold", 
            name="DescriptiveMapTitle"
        )
        
        # Apply Center alignment using the CIM definition
        title_cim = title_elem.getDefinition('V3')
        if hasattr(title_cim, 'graphic'):
            title_cim.graphic.symbol.symbol.horizontalAlignment = "Center"
            title_elem.setDefinition(title_cim)

        # 1. Get the bounding box of your data layer
        ext = mf_obj.getLayerExtent(layer)
        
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
        
        # Check map units to handle both Metric (UTM) and Imperial (State Plane) projections
        units_per_mile = 1609.34 if "Meter" in ext.spatialReference.linearUnitName else 5280.0
        
        # Set the minimum width to 1x the scenario radius (adjust the multiplier if you want it wider/tighter)
        min_width = scenario_radius_mi * units_per_mile * 0.15
        
        ext_width = ext.XMax - ext.XMin
        ext_height = ext.YMax - ext.YMin
        
        # If the extent is smaller than our minimum, artificially expand it from the center
        if ext_width < min_width or ext_height < min_width:
            center_x = (ext.XMax + ext.XMin) / 2
            center_y = (ext.YMax + ext.YMin) / 2
            
            # Create a square extent based on our minimum width
            half_width = min_width / 2
            ext.XMin = center_x - half_width
            ext.XMax = center_x + half_width
            ext.YMin = center_y - half_width
            ext.YMax = center_y + half_width
            
            # Recalculate height for the shift logic below
            ext_height = ext.YMax - ext.YMin
    
        
        x_padding = ext_width * 0.10          # 10% padding on the left and right
        y_padding_top = ext_height * 0.10     # 10% padding on the top so it doesn't get cut off
        y_padding_bottom = ext_height * 0.25  # 25% padding on the bottom to make room for the legend

        #Create the new, larger bounding box
        new_ext = arcpy.Extent(
            ext.XMin - x_padding,
            ext.YMin - y_padding_bottom,
            ext.XMax + x_padding,
            ext.YMax + y_padding_top,
            spatial_reference=ext.spatialReference
        )
                                
        # 5. Tell the camera to fit this new expanded box perfectly into the frame
        mf_obj.camera.setExtent(new_ext)
        
        # (We no longer need to manually mess with mf_ratio.camera.scale because 
        # setExtent on our padded box automatically handles the zooming!)
        
        return layout, mf_obj

    def add_project_changes_layer(self, report, m):
            changes_fc_path = report.project_folder / report.scenario_name / f"{report.scenario_name}.gdb" / "scenario_project_changes"
            
            if not arcpy.Exists(str(changes_fc_path)):
                return None
    
            action_field = report.schema_info.get("field_name_action", "action")
            action_colors = report.report_settings.get("action_colors", {})
            created_layers = []
            
            schema_actions = [a.lower() for a in report.schema_info.get("action_options", [])]
            draw_order = [a for a in ["removed", "updated", "new"] if a in schema_actions]
    
            for i, action_lower in enumerate(draw_order):
                action = next((a for a in report.schema_info["action_options"] if a.lower() == action_lower), action_lower.title())
                
                layer_name = action.title()
                    
                # Create a unique internal name so ArcPy doesn't silently add " 1", " 2", etc.
                mem_name = f"mem_{layer_name}_{m.name}"
                
                make_lyr = arcpy.management.MakeFeatureLayer(str(changes_fc_path), mem_name, f"{action_field} = '{action}'").getOutput(0)
                
                if int(arcpy.management.GetCount(make_lyr).getOutput(0)) == 0:
                    arcpy.management.Delete(make_lyr)
                    continue
    
                # 20% Transparency applied here
                layer = m.addLayer(make_lyr, "TOP")[0]
                layer.transparency = 20
                layer.name = layer_name 
                
                rgb = action_colors.get(action, [0, 0, 0, 255])
                color_vals = rgb if len(rgb) == 4 else rgb + [255]
                
                cim_lyr = layer.getDefinition('V3')
                cim_lyr.renderer = {
                    "type": "CIMSimpleRenderer",
                    "label": action.title(),
                    "symbol": {
                        "type": "CIMSymbolReference",
                        "symbol": {
                            "type": "CIMLineSymbol",
                            "symbolLayers": [{
                                "type": "CIMSolidStroke",
                                "width": 3.25,
                                "color": {"type": "CIMRGBColor", "values": color_vals}
                            }]
                        }
                    }
                }
                layer.setDefinition(cim_lyr)
                created_layers.append(layer)
                
            if created_layers:
                created_layers[-1].name = "Scenario Changes"
                
            return created_layers if created_layers else None
    