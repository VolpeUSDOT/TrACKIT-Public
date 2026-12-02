"""
Parent base report class using uninstantiated section class references.
Reports inherit this class
"""

import textwrap
from datetime import datetime
from pathlib import Path
import pickle

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import gridspec
import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages
from typing import Literal, Type

try:
    import arcpy
except ImportError:
    arcpy = None




try:
    from ..managers import settingsManager
except:
    import sys
    parent_dir = Path(__file__).resolve().parent.parent
    if str(parent_dir) not in sys.path:
        sys.path.insert(0, str(parent_dir))
    from managers import settingsManager




class BaseReport(settingsManager):
    """
    - BaseReport is the parent class that all reports should inherit from.
    - Children classes should at a minimum provide the report_title property and the section_classes
    as uninstantiated classes from the parent ReportSection class (usually a ChartSection or MapSection)
    - BaseReport includes the cover page function that uses the title or title_single property as needed.
    - BaseReport includes all the important properties and functions to read in the metric dataframes
    - BaseReport create_report generates the report by iterating over the different sections.
    - A child class can override the create_report function if needed. This is the universal call to create the report for any child classes.
    """

    # fixed values to check which orientation
    ORIENTATION_PORTRAIT = "Portrait"
    ORIENTATION_LANDSCAPE = "Landscape"

    # fixed values for metric types
    METRIC_CUMULATIVE = "cumulative"
    METRIC_DUAL = "dual"

    # Set at object level to delete the maps
    REMOVE_MAP_OBJECTS = True # Delete map objects after creation; adds to runtime
    REPORT_CREATE_MAPS = True
    # Each child class will set their title. This is used on the cover page.
    report_title= "report_title"

    # Each report will have a subset of sections that are automatically added to the report
    # The refer to the uninstantiated name of the class. The object is created when the report is generated.
    # section_classes is used by default if there is no distinguishing between dual and cumulative sections
    report_content: list = []

    WRAP_WIDTH = 130
    DESC_TEXT_SIZE = 8
    BOTTOM_RECT = [0.0, 0.05, 1.0, 1.0]

    def __init__(
        self,
        projectFolder: Path,
        scenarioName: str,
        metricsFolder: Path,
        metrics: list,
        report_content: list = None,
        scratchFolder: Path = None,
        metrics_type: Literal["cumulative", "dual"] = "cumulative",
        metrics_weight: str = None,
        metrics_weight_label: str = None,
        metrics_run_name:str = None,
        network_type:list = None
    ):
        super().__init__(projectFolder, scenario_name=scenarioName)

        self.is_single_network = False
        
        #More plug and play approach, passing a list of the report sections set up as different classes inherited from the ReportSection class
        if report_content is not None:
            self.report_content = report_content

        #The list of sections are named so this line will instantiate each class so render function can be used
        self.content = [cls() for cls in self.report_content]


        #Setting up the folder structure
        self.metrics_folder = metricsFolder
        self.metrics = metrics
        self.metrics_type = metrics_type
        self.scratchFolder = scratchFolder or (self.project_folder / self.scenario_name / self.metrics_folder)
        self.scenario_gdb = self.project_folder / self.scenario_name / f"{self.scenario_name}.gdb"
        self.scenario_metadata = {}
        self.load_scenario_metadata()

        if metrics_weight is not None:
            self.metrics_weight = metrics_weight
        else:
            self.metrics_weight = self.schema_info["field_name_population"]

        if metrics_weight_label is not None:
            self.metrics_weight_label = metrics_weight_label
        else:
            self.metrics_weight_label = self.metrics_weight

        self.metrics_run_name = metrics_run_name

        if network_type is None:
            self.network_type = list(self.settings_info["net_type_name_matching"].values())
        elif isinstance(network_type, list):
            self.network_type = network_type
        else:
            self.network_type = [network_type]
        
        #Change the orientation for maps if the width is wider than the height
        self.orientation = self.ORIENTATION_PORTRAIT
        self.detect_map_orientation()


        #load the dataframes
        self.metrics_df = self.load_metrics_outputs()
        self.metrics_df_wide = self.make_wide()

        self.modes = self.metrics_df["mode"].unique().tolist()
        self.poi_field_map = self.settings_info.get("poi_field_map", {})
        self.poi_types = self.metrics_df["poi_type"].unique().tolist()
        for poi_type in self.poi_types:
            if poi_type not in self.poi_field_map:
                self.poi_types.remove(poi_type)
                arcpy.AddWarning(f"POI type {poi_type} in metrics DataFrame not found in POI field map. Dropping from report.")

        self.mode_to_name = {v:k for k,v in self.settings_info["mode_name_matching"].items()}

        self.process_date = datetime.now().strftime("%y%m%d%H%M")

        #setting up the default figure sizes, page width and height
        self.page_width = self.report_settings["report_settings"].get("width_in", 8)
        self.page_height = self.report_settings["report_settings"].get("height_in", 10)
        
        self.dpi = self.report_settings["report_settings"]["dpi"]

        
        self.page_width_map = self.page_width
        self.page_height_map = self.page_height


        if self.orientation == self.ORIENTATION_LANDSCAPE:
            self.page_width_map = self.page_height
            self.page_height_map = self.page_width

        self.figsize =  (self.page_width, self.page_height)
        self.figsize_map =  (self.page_width_map, self.page_height_map)
        arcpy.AddMessage(f"Metric type: {self.metrics_type}.")

        self.aprx_cleanup = []

    def detect_map_orientation(self):
        """
            Reads the envelope of the scenario origin nodes to detect orientation
            Args:
                None
            Returns:
                Sets the self.orientation
        """
        if arcpy and self.scenario_gdb and arcpy.Exists(str(self.scenario_gdb / self.schema_info.get("fc_name_origin_nodes", "origin_nodes"))):
            desc = arcpy.Describe(str(self.scenario_gdb / self.schema_info["fc_name_origin_nodes"]))
            if desc.extent.width > desc.extent.height:
                self.orientation = self.ORIENTATION_LANDSCAPE

    def load_scenario_metadata(self):
        scenario_name_field =self.schema_info.get("field_name_scenario_name", "scenario_name")
        flds = [fld.name for fld in arcpy.ListFields(self.scenario_table)]
        index_name = flds.index(scenario_name_field)
        
        with arcpy.da.SearchCursor(str(self.scenario_table), flds) as sc:
            for row in sc:
                if row[index_name] == self.scenario_name:
                    self.scenario_metadata = {flds[i]:row[i] for i in range(len(flds))}
                    return True

        return False


    def load_metrics_outputs(self):
            """
                Reads the metrics from the pickle file
                Args:
                    None
                Returns:
                    Concatenated outputs dataframe
            """
            arcpy.AddMessage(Path(f"{self.project_folder}/{self.scenario_name}/{self.metrics_folder}"))
            arcpy.AddMessage(f"{self.metrics_folder}")
            arcpy.AddMessage(f"{self.metrics}")
            output_dfs = []
            for output_file in self.metrics:
                metrics_path = f"{self.project_folder}/{self.scenario_name}/{self.metrics_folder}/{output_file}"
                with open(metrics_path, "rb") as f:
                    output_df = pickle.load(f)
                    output_dfs.append(output_df[output_df['network'].isin(self.network_type)])
            return pd.concat(output_dfs, ignore_index=True)
    
    def make_wide(self):
        """
            Creates merged dataframe (prenetwork and postnetwork) for origin_id, poi_type, mode, metrics_weight
            Args:
                None
            Returns:
                Merged dataframe
        """     
        # Creates two dataframes (prenetwork and postnetwork) from the "metrics_df" "network" column
        
        pre_val = self.schema_info["field_name_prenetwork"]
        post_val = self.schema_info["field_name_postnetwork"]

        prenetwork = self.metrics_df.query(f"network == '{pre_val}'").drop(columns=['network'])
        postnetwork = self.metrics_df.query(f"network == '{post_val}'").drop(columns=['network'])

        
        # Creates "base_keys" List variable with key column names
        if self.metrics_type == 'cumulative':
            base_keys = ['origin_id', 'poi_type', 'mode', self.metrics_weight]
        elif self.metrics_type == 'dual':
            base_keys = ['origin_id', 'poi_type', 'nth_destination', 'mode', self.metrics_weight]

        return pd.merge(
            prenetwork,
            postnetwork,
            on=base_keys,
            suffixes=('_pre', '_post'),
            how='outer'
        )

    def create_cover_page(self, pdf: PdfPages):
        """
            Creates a cover page with the local TrACKIT logo, report summary info, and OSM attribution.
        """
        arcpy.AddMessage("Creating cover page...")

        
        # Create a blank figure
        fig, ax = plt.subplots(figsize=self.figsize)
        ax.axis('off')
        
        # 1. Add Logo
        logo_path = self.file_path.parent / "TrACKIT_Logo_v1.png" 
        
        if logo_path.exists():
            try:
                img = mpimg.imread(logo_path)
                # Position the logo near the top center [left, bottom, width, height]
                ax_logo = fig.add_axes([0.35, 0.8, 0.3, 0.15]) 
                ax_logo.imshow(img)
                ax_logo.axis('off')
            except Exception as e:
                arcpy.AddWarning(f"Error loading local logo: {e}")
        else:
            arcpy.AddWarning(f"Could not find logo at {logo_path}. Skipping logo on cover page.")

        # 2. Add Title
        title_text = f"{self.report_title}"
        ax.text(0.5, 0.82, title_text, fontsize=30, fontweight='bold', ha='center', va='top', transform=ax.transAxes)


        
        
        
        # 3. Gather Summary Information
        run_time = datetime.now().strftime('%A, %B %d, %Y at %I:%M %p')
        if self.metrics_type == self.METRIC_CUMULATIVE:
            threshold_cols = [c for c in self.metrics_df.columns if isinstance(c, str) and c.startswith("within_")]
            thresholds_text = ", ".join([c.replace("within_", "") for c in threshold_cols])
        
        def wrap_bullet(text):
            return textwrap.fill(text, width=60, subsequent_indent="      ")
        
        included_reports = []
        for sec in self.content:
            use_title = sec.title

            if self.REPORT_CREATE_MAPS is False and sec.key == "access_maps":
                continue

            if self.metrics_type == self.METRIC_CUMULATIVE and len(threshold_cols) == 1:
                if sec.title_single is not None:
                    use_title = sec.title_single
            included_reports.append(wrap_bullet(use_title))

        reports_str = "\n\n    • ".join([""] + included_reports)

        # Apply hanging indents to POI Types (11 spaces to clear "POI Types: ")
        if self.metrics_type == self.METRIC_CUMULATIVE:
            poi_types_string = ", ".join(self.poi_types)
        elif self.metrics_type == self.METRIC_DUAL:
            concat_poi = self.metrics_df["poi_type"] + ' (n=' + self.metrics_df["nth_destination"].astype(int).astype(str) + ')'
            poi_types_string = ", ".join(concat_poi.unique().tolist())
        poi_text = textwrap.fill(poi_types_string, width=70, subsequent_indent="           ")
        
        # Apply hanging indents to Modes (7 spaces to clear "Modes: ")
        mode_mapping = {v: k for k, v in self.settings_info.get("mode_name_matching", {}).items()}
        modes_concat = ", ".join([mode_mapping.get(m, m) for m in self.metrics_df["mode"].unique()])
        modes_text = textwrap.fill(modes_concat, width=70, subsequent_indent="       ")

        if self.metrics_type == "cumulative":
            summary_text = (
                f"Run Date/Time: {run_time}\n\n"
                f"Metric Run: {self.metrics_run_name}\n\n"
                f"Metric Type: {self.metrics_type.capitalize()}\n\n"
                f"Modes: {modes_text}\n\n"
                f"POI Types: {poi_text}\n\n"
                f"Thresholds (Minutes): {thresholds_text}\n\n"
                f"Included Charts:{reports_str}"
            )
        elif self.metrics_type == "dual":
            summary_text = (
                f"Run Date/Time: {run_time}\n\n"
                f"Metric Run: {self.metrics_run_name}\n\n"
                f"Metric Type: {self.metrics_type.capitalize()}\n\n"
                f"Modes: {modes_text}\n\n"
                f"POI Types: {poi_text}\n\n"
                f"Included Charts:{reports_str}"
            )
        
        # Add summary text to the middle of the page
        ax.text(0.02, 0.65, summary_text, fontsize=11, linespacing=1, ha='left', va='top', transform=ax.transAxes)

        # 4. Add OSM Attribution
        # Removed internal \n so textwrap can correctly reflow the paragraph
        osm_raw = (
            "OpenStreetMap® is open data, licensed under the Open Data Commons Open Database License (ODbL) by the OpenStreetMap Foundation (OSMF). "
            "You are free to copy, distribute, transmit and adapt our data, as long as you credit OpenStreetMap and its contributors. "
            "If you alter or build upon our data, you may distribute the result only under the same licence. "
            "The full legal code explains your rights and responsibilities."
        )
        
        osm_wrapped = textwrap.fill(osm_raw, width=100)
        osm_text = f"{osm_wrapped}\nhttps://www.openstreetmap.org/copyright"
        
        ax.text(0.5, 0.01, osm_text, fontsize=7, style='italic', color='dimgray', ha='center', va='bottom', transform=ax.transAxes)
        
        # Save the page to the PDF. Because this is the first thing added to the pdf object, it will be page 1.
        pdf.savefig(fig)
        plt.close(fig)



    def create_report(self):
        """
        Generates the report pages by calling each section's render function
        """

        if getattr(self, "is_single_network", False):
            if "prenetwork" in self.network_type:
                network_str = "original_conditions"
            elif "postnetwork" in self.network_type:
                network_str = "scenario_conditions"
            else:
                network_str = "single_network"
        else:
            network_str = "comparison"
        
        # Generates a standardized pdfName in the format metrics_summary_yyyy_mm_dd_metrictype_mode1_mode2.pdf
        pdfName = f"report_{self.process_date}_{network_str}_{self.metrics_type[:4]}_{'_'.join(self.modes)}.pdf"
        # Generates the path where the metrics pdf is saved 
        pdfPath = self.project_folder/self.scenario_name/self.metrics_folder/ pdfName

        # Confirm the file is not open, if it is add a number for every iteration
        if pdfPath.exists() is True:
            index = 1
            while True:
                try:
                    # This will fail if another process has an exclusive lock
                    with open(pdfPath, 'r+') as f:
                        pass
                    break
                except PermissionError:
                    arcpy.AddMessage(f"Existing file {pdfName} in use.")
                    pdfName = f"report_{self.process_date}_{network_str}_{self.metrics_type[:4]}_{'_'.join(self.modes)}_{index}.pdf"
                    arcpy.AddMessage(f"New name: {pdfName}.")
                    pdfPath = self.project_folder/self.scenario_name/self.metrics_folder/ pdfName
                    if pdfPath.exists() is False:
                        break
                    index +=1
                except FileExistsError:
                    arcpy.AddError(f"FileExistsError file {pdfName}")
                    break
                except FileNotFoundError:
                    break

        with PdfPages(pdfPath) as pdf:
            # 1. Render cover page uses sections title for this
            self.create_cover_page(pdf)

            # 2. Each section has a render function inherited from ReportSection (chartsection or mapsection)
            for section in self.content:
                if arcpy.env.isCancelled:
                    # Raising an exception will break the script 
                    # immediately from wherever it is currently executing.
                    raise Exception("User Cancelled via ArcGIS UI")
                section.render(pdf, self)

        if self.REMOVE_MAP_OBJECTS:
            arcpy.AddMessage("Cleaning up maps and layouts.")
            for r in self.aprx_cleanup:
                for obj in r["objects"]:
                    r["aprx"].deleteItem(obj)

        return pdfPath


    def render_desc_text(self, axes, base_text:str, title, mode_name=None, threshold=None, nth_dest=None, poi_type_str=None):

        wrapped_body = "\n".join(textwrap.wrap(base_text, width=self.WRAP_WIDTH))
        safe_title = title.replace(" ", r"\ ")

        desc_text = (
                        rf"$\mathbf{{{safe_title}}}$"
                        + f"\n"
                        + wrapped_body
                    )
        if mode_name is not None and threshold is None and nth_dest is None:
            desc_text += "\n" + rf"$\mathbf{{Mode:}}$ {mode_name}"
        if mode_name is not None and threshold is not None:
            desc_text += "\n" + rf"$\mathbf{{Mode:}}$ {mode_name}" + rf" $\mathbf{{Threshold:}}$ {threshold}"
        if mode_name is not None and nth_dest is not None:
            desc_text += "\n" + rf"$\mathbf{{Mode:}}$ {mode_name}" + rf" $\mathbf{{Nth\ destination:}}$ {nth_dest}"
        if poi_type_str is not None:
            poi_type_str_wrapped = "\n".join(textwrap.wrap(poi_type_str, width=self.WRAP_WIDTH))
            desc_text += "\n" + rf"$\mathbf{{POI\ categories:}}$ {poi_type_str_wrapped}"
        axes.text(
                        0.02, 
                        0.90, 
                        desc_text, 
                        ha='left', 
                        va='top', 
                        fontsize=self.DESC_TEXT_SIZE, 
                        linespacing=1.3, 
                        transform=axes.transAxes
                    )
        axes.set_axis_off()

        return wrapped_body