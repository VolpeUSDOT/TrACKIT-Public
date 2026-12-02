# Reporting Classes Architecture & Developer Guide

This technical guide documents the object-oriented architecture, class inheritance hierarchy, extension workflows, and execution lifecycle of the classes in the report library.

<small>*Gemini Generated.*</small>
---

## 1. High-Level System Architecture

The reporting system employs a **decoupled pipeline architecture** where report coordination is separated from visual page rendering:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Report Layer (Orchestration)                             │
│  BaseReport / SingleNetworkReport / ChangeCumulativeReport                  │
│  • Loads metric dataframes (pickle files & feather files)                   │
│  • Creates merged wide dataframes (pre vs. post network)                    │
│  • Manages PDF lifecycle (PdfPages) & writes Cover Page                     │
│  • Iterates through instantiated content sections                           │
└──────────────────────────────┬──────────────────────────────────────────────┘
                               │ passes (pdf, report)
                               ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Content Section Layer                                    │
│           BaseSection (ABC) ──> render(pdf, report)                         │
│                              │                                              │
│       ┌──────────────────────┴──────────────────────┐                       │
│       ▼                                             ▼                       │
│  ChartContent (Matplotlib/Seaborn)        MapContent (ArcPy)                │
│  • create_figure / panels                 • create_map                      │
│  • get_unique_poi_nodes_from_scenario     • create_layout                   │
│  • load_distance_matrix_from_scenario     • project_changes                 │
│       │                                             │                       │
│       ├─► ParallelPoiChart                          ├─► PopMap              │
│       ├─► LollipopChart                             └─► AccessMaps          │
│       ├─► StackedBarChart                                                   │
│       └─► NodesChart / HistogramChart                                       │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Core Design Principles
* **Plug-and-Play Content Modularity**: Each report maintains a list of uninstantiated content class references (`report_content = [Class1, Class2, ...]`). When `BaseReport.__init__` runs, it instantiates each class automatically (`self.content = [cls() for cls in self.report_content]`).
* **Uniform Section Contract**: Every visual page extends `BaseSection` and implements the abstract method `render(self, pdf: PdfPages, report: BaseReport) -> None`. The report passes a reference to itself (`report`), supplying loaded metric datasets, spatial extents, styling schemes, and dimensions.
* **Separation of Visualization Domains**:
  1. `ChartContent`: Implements charting using Matplotlib, Seaborn, Pandas, and NumPy.
  2. `MapContent`: Implements mapping using Esri ArcGIS Pro (`arcpy`), APRX projects, CIM symbology, and PNG image exports.

---

## 2. UClass Diagram & Inheritance Hierarchy

Interactive diagram:

```mermaid
classDiagram
    direction TB

    class settingsManager {
        <<external>>
        +project_folder: Path
        +scenario_name: str
        +settings_info: dict
        +schema_info: dict
        +report_settings: dict
    }

    class BaseReport {
        +str ORIENTATION_PORTRAIT
        +str ORIENTATION_LANDSCAPE
        +str METRIC_CUMULATIVE
        +str METRIC_DUAL
        +bool REMOVE_MAP_OBJECTS
        +str report_title
        +list report_content
        +DataFrame metrics_df
        +DataFrame metrics_df_wide
        +list modes
        +list poi_types
        +tuple figsize
        +tuple figsize_map
        +__init__(projectFolder, scenarioName, metricsFolder, metrics, ...)
        +detect_map_orientation()
        +load_metrics_outputs() DataFrame
        +make_wide() DataFrame
        +create_cover_page(pdf)
        +create_report() Path
    }

    class ChangeCumulativeReport {
        +str report_title
        +list report_content
    }

    class ChangeDualReport {
        +str report_title
        +list report_content
    }

    class SingleNetworkReport {
        +str report_title
        +list report_content
        +__init__(projectFolder, scenarioName, metricsFolder, metrics, ...)
    }

    settingsManager <|-- BaseReport
    BaseReport <|-- ChangeCumulativeReport
    BaseReport <|-- ChangeDualReport
    BaseReport <|-- SingleNetworkReport

    class BaseSection {
        <<abstract>>
        +str title
        +str title_single
        +str key
        +render(pdf, report)*
    }

    class ChartContent {
        +create_figure(figsize, include_legend)
        +create_figure_with_panels(figsize, rows, columns, panels)
        +categorize_ratio(s)
        +get_unique_poi_nodes_from_scenario(report)
        +load_distance_matrix_from_scenario(project_folder, scenario_name, mode, network)
    }

    class MapContent {
        +create_empty_figure(figsize)
        +create_map(proj, base_name_or_mode, weight_or_poi_type, map_type_or_threshold)
        +create_layout(report, proj, layer, m, title_text, ...)
        +add_project_changes_layer(report, m)
    }

    BaseSection <|-- ChartContent
    BaseSection <|-- MapContent

    class HistogramChart {
        +str title
        +str key
        +render(pdf, report)
        +histogram_single_network(report, axesDict, pdfWriter, descText)
    }

    class LollipopChart {
        +str title
        +str key
        +render(pdf, report)
        +summary_pre_post_change(pdf, report)
    }

    class NodesChart {
        +str title
        +str key
        +render(pdf, report)
        +create_overview_plot(report, axesDict, pdfWriter, total_minutes, descText)
    }

    class ParallelPoiChart {
        +str title
        +str title_single
        +str key
        +render(pdf, report)
        +summary_total_pois_by_threshold(pdf, report)
    }

    class ReachableByOrigin {
        +str title
        +str key
        +render(pdf, report)
        +create_cumulative_plot(report, axesDict, pdfWriter, total_minutes, descText)
        +create_intervals_plot(report, axesDict, pdfWriter, total_minutes, descText)
    }

    class StackedBarChart {
        +str title
        +str key
        +render(pdf, report)
        +plot_summary_info_counts(pdf, report)
        +summary_info_counts_cumulative(report)
        +summary_info_counts_dual(report)
    }

    ChartContent <|-- HistogramChart
    ChartContent <|-- LollipopChart
    ChartContent <|-- NodesChart
    ChartContent <|-- ParallelPoiChart
    ChartContent <|-- ReachableByOrigin
    ChartContent <|-- StackedBarChart

    class PopulationDistributionMap {
        +str title
        +str key
        +render(pdf, report)
        +map_population_household(report, image_outpath, map_project_path, field, lbl)
    }

    class AccessMaps {
        +str title
        +str key
        +render(pdf, report)
        +clear_stale_feature_class(report)
        +get_title_text(report, mode, poi_type, threshold)
        +create_ratio_data(report, mode, poi_type, threshold, geoid_field, out_field_name)
        +map_ratio_for_mode_poi_pdf(report, mode, poi_type, threshold, image_outpath, ...)
    }

    MapContent <|-- PopulationDistributionMap
    MapContent <|-- AccessMaps

    BaseReport *-- BaseSection : instantiates and renders
```

Static Diagram: ![Reporting Classes](images/class_diagram.png)
---

## 3. Class Responsibilities & Shared Base Functions

### 3.1 Report Orchestration: Classes that inherit from `BaseReport`
Classes that inherit from `BaseReport` handle data ingestion, cover page generation, and PDF document export:
* **`load_metrics_outputs()`**: opens metric DataFrames from the scenario directory and combines them.
* **`make_wide()`**: Merges pre-network (`_pre`) and post-network (`_post`) tables along key dimensions (`origin_id`, `poi_type`, `mode`, `metrics_weight`, and optionally `nth_destination`).
* **`detect_map_orientation()`**: Reads origin node geometries from the scenario geodatabase (`origin_nodes`); switches `self.orientation` to `"Landscape"` if bounding box width exceeds height.
* **`create_cover_page(pdf)`**: Generates page 1 of the report containing the project logo, title, execution date, metrics configuration, included sections list, and OpenStreetMap copyright attribution.
* **`create_report()`**: Handles output PDF file locks, loops through all instantiated sections to execute `section.render(pdf, self)`, verifies user cancellation status in ArcGIS Pro (`arcpy.env.isCancelled`), and cleans up intermediate APRX layouts if `REMOVE_MAP_OBJECTS = True`.

---

### 3.2 Shared Base Content Functions

The intermediary classes `ChartContent` and `MapContent` inherit from `BaseSection` and provide shared methods to standardize figure layout, data filtering, and ArcGIS Pro mapping operations.

#### `ChartContent` Shared Methods
| Method | Signature | Responsibility |
| :--- | :--- | :--- |
| `create_figure` | `(figsize, include_legend=True)` | Builds a Matplotlib figure using `GridSpec` partitioned into a main plot area (`ax_plot`), an optional legend column (`ax_plot_legend`), and a bottom description axis (`ax_desc`). |
| `create_figure_with_panels` | `(figsize, rows=1, columns=2, panels=None)` | Generates a multi-panel subplot grid with rows and columns, a dedicated bottom legend panel (`axLeg`), and a bottom description box (`axDesc`). |
| `categorize_ratio` | `(s)` | Classifies ratio values into `'below_1'`, `'equal_1'`, `'above_1'`, or `NaN` (using `np.isclose` for floating point comparisons). |
| `get_unique_poi_nodes_from_scenario` | `(report)` | Queries `fc_matched_poi_table` via `arcpy.da.SearchCursor` to extract unique network node IDs matching the report's active `poi_types`. |
| `load_distance_matrix_from_scenario` | `(project_folder, scenario_name, mode, network)` | Loads binary feather files (`.dist`) containing wide travel-time distance matrices from origin nodes to destination nodes. |

#### `MapContent` Shared Methods
| Method | Signature | Responsibility |
| :--- | :--- | :--- |
| `create_empty_figure` | `(figsize)` | Constructs a Matplotlib figure with an image display axis (`ax_plot`) and a lower text description axis (`ax_desc`) for hosting exported map graphics. |
| `create_map` | `(proj, base_name_or_mode, weight_or_poi_type, map_type_or_threshold)` | Creates a new ArcGIS Pro map object (`Map_ratio_...`) within the APRX project and applies a standardized `'Light Gray Canvas'` basemap. |
| `create_layout` | `(report, proj, layer, m, title_text, ..., page_width, page_height)` | Builds an ArcGIS Pro layout, inserts a map frame, adds a styled title text banner, and calculates buffered bounding extents based on layer boundaries and scenario buffer radius. |
| `add_project_changes_layer` | `(report, m)` | Inspects `scenario_project_changes` feature class, creates feature layers for project actions (`removed`, `updated`, `new`), applies line symbology from `action_colors`, and adds them to the map. |

---

### 3.3 Concrete Content Section Classes

* **`HistogramChart` (`ChartContent`)**: Visualizes travel time distributions in minutes from origin nodes to destination POIs using Seaborn `histplot` with Kernel Density Estimation (KDE).
* **`LollipopChart` (`ChartContent`)**: Creates Cleveland dot plots showing pre- versus post-network differences in reachable POIs (cumulative) or travel times to the Nth destination (dual) across time thresholds.
* **`NodesChart` (`ChartContent`)**: Plots ratio curves of accessible network nodes over travel times up to 60 minutes, comparing post-scenario accessibility to the baseline (1.0 reference line).
* **`ParallelPoiChart` (`ChartContent`)**: Renders parallel coordinate plots displaying population-weighted accessible POI counts across time intervals for Original vs. Scenario networks.
* **`ReachableByOrigin` (`ChartContent`)**: Plots single-network accessibility curves, displaying cumulative reachable nodes and 30-second interval node counts with standard deviation error bands.
* **`StackedBarChart` (`ChartContent`)**: Generates 100% horizontal stacked bar charts illustrating the proportion and raw count of residents experiencing increased, unchanged, or decreased access.
* **`PopulationDistributionMap` (`MapContent`)**: Generates demographic choropleth maps displaying origin population weights across Census blocks, custom polygons, or dynamically buffered origin points using Quantile classification.
* **`AccessMaps` (`MapContent`)**: Generates cartographic map layouts comparing scenario access against baseline conditions for every combination of mode, POI category, and threshold. Writes ratio fields to geodatabase layers, applies graduated color classification via Cartographic Information Model (CIM) definitions, displays POI location points, overlays project modifications, and exports images to PDF.

---

## 4. Developer Guide: Creating New Content Classes

To create a new report page, subclass `ChartContent` or `MapContent`.

### Steps to Create a Content Class for a Report

1. **Inherit from the appropriate domain class**:
   * Subclass `ChartContent` for statistical plots (Matplotlib/Seaborn).
   * Subclass `MapContent` for GIS spatial layouts (ArcGIS Pro).
2. **Define Class Attributes**:
   * `title: str`: Section title displayed on the report cover page.
   * `title_single: str` *(Optional)*: Alternative title used when a cumulative report has only one threshold.
3. **Override `render(self, pdf: PdfPages, report: BaseReport) -> None`**:
   * Must accept `pdf` (the target `PdfPages` instance) and `report` (the parent `BaseReport` instance).
   * Access scenario data through `report.metrics_df` or `report.metrics_df_wide`.
   * Access page dimensions via `report.figsize` (or `report.figsize_map` for maps).
   * Save figures directly into the PDF via `pdf.savefig()` and close them with `plt.close()`.
4. **Register in `__init__.py`**:
   * Add an import statement in `__init__.py` under `#Content Classes` to expose the class at the package level.

### Example: Custom Chart Section

```python
# report/chart_content_custom.py
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import seaborn as sns
from .report_base_content_classes import ChartContent

class CustomChart(ChartContent):
    """Custom chart showing accessibility distribution."""
    title = "Transit Accessibility Summary"
    title_single = "Transit Accessibility Summary"


    def render(self, pdf: PdfPages, report) -> None:
        # 1. Setup figure layout using ChartContent helper
        rows = len(report.modes)
        axes = self.create_figure_with_panels(report.figsize, rows=rows, columns=1)
        
        # 2. Access scenario data directly from the report object
        df = report.metrics_df.copy()
        
        # 3. Draw visualizations across panel axes
        for idx, mode in enumerate(report.modes):
            ax_key = f"ax{idx + 1}"
            mode_data = df[df["mode"] == mode]
            
            sns.boxplot(
                data=mode_data,
                x="poi_type",
                y="within_30",
                ax=axes[ax_key]
            )
            axes[ax_key].set_title(report.mode_to_name.get(mode, mode))
            axes[ax_key].set_ylabel("POIs Within 30 Min")
        
        # 4. Populate legend and description panels
        axes["axLeg"].set_axis_off()
        desc_text = "Custom evaluation of points of interest."
        axes["axDesc"].text(0.02, 0.5, desc_text, ha="left", va="center")
        
        # 5. Save to the PDF
        plt.tight_layout()
        pdf.savefig()
        plt.close()
```

### Exposing in `__init__.py`
Update `__init__.py` under the `#Content Classes` heading:
```python
# __init__.py
...
from .chart_content_histogram import HistogramChart
from .map_content_pop import PopulationDistributionMap
from .map_content_access import AccessMaps

# Register new custom class
from .chart_content_custom import CustomTransitAccessibilityChart
```

---

## 5. Developer Guide: Creating New Report Classes

Report classes coordinate the sequence of pages, title formatting, and scenario input parameters.

### Implementation Steps

1. **Subclass `BaseReport`**:
   * Inherit from `BaseReport`.
2. **Define Class Attributes**:
   * `report_title: str`: Header displayed on the report cover page.
   * `report_content: list[Type[BaseSection]]`: An ordered sequence of **uninstantiated** content classes that will execute sequentially.
3. **Override Lifecycle Methods as Needed**:
   * `__init__(...)`: Override to customize title logic or validate parameters. Always invoke `super().__init__(...)` to initialize data loading and orientation detection.
   * `create_cover_page(pdf)`: Override if custom cover layouts, client branding, or metadata fields are necessary.
   * `create_report()`: Override to customize output file paths, batch processing, or post-export workflows.
4. **Register in `__init__.py`**:
   * Expose the class in `__init__.py` under `#Full Report classes`.

### Example: Custom Specialized Report

```python
# report/report_transit_equity.py
from .report_base_class import BaseReport
from . import (
    PopulationDistributionMap,
    CustomTransitAccessibilityChart,
    StackedBarChart,
    AccessMaps,
)

class NewReport(BaseReport):
    """Specialized report evaluating data."""
    report_title = "Access Analysis"

    # Define uninstantiated content classes to execute in sequential order
    report_content = [
        PopulationDistributionMap,
        CustomTransitAccessibilityChart,
        StackedBarChart,
        AccessMaps,
    ]

    def __init__(self, projectFolder, scenarioName, metricsFolder, metrics, **kwargs):
        super().__init__(
            projectFolder=projectFolder,
            scenarioName=scenarioName,
            metricsFolder=metricsFolder,
            metrics=metrics,
            **kwargs
        )
        # Dynamically refine report title based on metric weighting
        if self.metrics_weight_label:
            self.report_title = f"Custom title based on weight label ({self.metrics_weight_label.title()})"
```

---

